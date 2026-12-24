import hashlib
import hmac
import json
import re
import secrets
from urllib.parse import quote, urlparse

from asgiref.sync import async_to_sync
from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from .models import Appointment, Doctor, Patient

MAX_CHAT_MESSAGE_LENGTH = 2000
_SAFE_DOMAIN_RE = re.compile(r"^[A-Za-z0-9.-]+(?::\d{1,5})?$")
_SAFE_PREFIX_RE = re.compile(r"[^A-Za-z0-9-]+")
_SAFE_ROOM_TOKEN_RE = re.compile(r"^[A-Za-z0-9]{6,24}$")


def get_user_profiles(user):
    """Return (doctor_profile, patient_profile, role) for an authenticated or anonymous user."""
    if not user or not user.is_authenticated:
        return None, None, "guest"

    doctor_profile = Doctor.objects.filter(user=user).select_related("user").first()
    patient_profile = Patient.objects.filter(user=user).select_related("user").first()

    if user.is_superuser or (user.is_staff and not doctor_profile):
        role = "admin"
    elif doctor_profile:
        role = "doctor"
    elif patient_profile:
        role = "patient"
    else:
        role = "user"

    return doctor_profile, patient_profile, role


def format_user_display(user):
    """Return a friendly display name for a User based on linked Doctor/Patient profile."""
    if user is None:
        return ""
    doctor_profile = getattr(user, "doctor_profile", None)
    if doctor_profile is not None:
        return str(doctor_profile)
    patient_profile = getattr(user, "patient_profile", None)
    if patient_profile is not None:
        name = str(patient_profile)
        if name.lower() != user.username.lower():
            return f"{name} ({user.username})"
        return name
    full_name = user.get_full_name().strip()
    return full_name or user.username


def authorize_appointment_participant(user, appointment):
    """
    Strictly authorize a user for an appointment's video room and in-call chat.

    Returns (allowed, role, receiver_user, is_assigned_doctor, is_assigned_patient).
    """
    if not user or not user.is_authenticated or not user.is_active:
        return False, "guest", None, False, False

    doctor_profile, patient_profile, role = get_user_profiles(user)
    is_assigned_doctor = doctor_profile is not None and appointment.doctor_id == doctor_profile.pk
    is_assigned_patient = patient_profile is not None and appointment.patient_id == patient_profile.pk

    if is_assigned_doctor:
        return True, role, appointment.patient.user, True, False
    if is_assigned_patient:
        return True, role, appointment.doctor.user, False, True
    if role == "admin":
        return True, role, appointment.doctor.user, False, False
    return False, role, None, False, False


def get_appointment_chat_group_name(appointment_id):
    return f"appointment_chat_{int(appointment_id)}"


def serialize_chat_message(msg):
    """Serialize a persisted Message row into the shared JSON schema for WS and HTTP."""
    return {
        "id": msg.pk,
        "appointment_id": msg.appointment_id,
        "sender_id": msg.sender_id,
        "sender": format_user_display(msg.sender),
        "receiver_id": msg.receiver_id,
        "receiver": format_user_display(msg.receiver),
        "content": msg.content,
        "created_at": timezone.localtime(msg.created_at).strftime("%H:%M"),
        "created_at_iso": msg.created_at.isoformat(),
    }


def broadcast_chat_message(appointment_id, payload):
    """Best-effort broadcast of a persisted chat message to connected WebSocket clients."""
    try:
        from channels.layers import get_channel_layer

        channel_layer = get_channel_layer()
        if channel_layer is None:
            return
        async_to_sync(channel_layer.group_send)(
            get_appointment_chat_group_name(appointment_id),
            {
                "type": "chat_message",
                "message": payload,
            },
        )
    except Exception:
        # HTTP persistence remains functional even if Channels/layer is unavailable.
        return


def sanitize_http_url(raw_url):
    """Return raw_url only if it is a valid http:// or https:// URL."""
    url = (raw_url or "").strip()
    if not url:
        return ""
    parsed = urlparse(url)
    if parsed.scheme in ("http", "https") and parsed.netloc:
        return url
    return ""


def normalize_jitsi_domain(raw_domain, default="meet.jit.si"):
    """Normalize a Jitsi domain string to a bare, validated host[:port]."""
    candidate = (raw_domain or "").strip()
    if not candidate:
        return default
    if "://" in candidate:
        parsed = urlparse(candidate)
        if parsed.scheme not in ("http", "https"):
            return default
        candidate = parsed.netloc
    candidate = candidate.split("/", 1)[0].strip()
    if _SAFE_DOMAIN_RE.match(candidate):
        return candidate
    return default


def _build_jitsi_embed_url(domain, room_name, display_name):
    hash_params = ["config.disableDeepLinking=true"]
    if display_name:
        encoded_name = quote(json.dumps(display_name), safe="")
        hash_params.append(f"userInfo.displayName={encoded_name}")
    return f"https://{domain}/{room_name}#{'&'.join(hash_params)}"


def build_jitsi_room_info(appointment, user, room_override=None):
    """
    Build deterministic-per-appointment unique Jitsi room metadata without DB schema changes.

    Both doctor and patient visiting /appointments/<id>/video/ land in the same unguessable
    room name (<prefix>-<appointment_id>-<hmac_suffix>). An optional ?room=<token> query
    param allows switching to a freshly generated room link shared between participants.
    """
    domain = normalize_jitsi_domain(getattr(settings, "JITSI_DOMAIN", "meet.jit.si"))
    raw_prefix = getattr(settings, "JITSI_ROOM_PREFIX", "TelemedConsult")
    prefix = _SAFE_PREFIX_RE.sub("-", str(raw_prefix)).strip("-") or "TelemedConsult"

    created_part = appointment.created_at.isoformat() if appointment.created_at else ""
    date_part = appointment.appointment_date.isoformat() if appointment.appointment_date else ""
    time_part = appointment.appointment_time.isoformat() if appointment.appointment_time else ""
    seed = f"appointment:{appointment.pk}:{created_part}:{date_part}:{time_part}"
    default_suffix = hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        seed.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:10]

    is_custom_room = False
    clean_override = (room_override or "").strip()
    if clean_override and _SAFE_ROOM_TOKEN_RE.match(clean_override):
        room_suffix = clean_override
        is_custom_room = True
    else:
        room_suffix = default_suffix

    room_name = f"{prefix}-{appointment.pk}-{room_suffix}"
    display_name = format_user_display(user)
    embed_url = _build_jitsi_embed_url(domain, room_name, display_name)
    direct_url = f"https://{domain}/{room_name}"

    external_meeting_url = sanitize_http_url(appointment.meeting_link)

    fallback_domain_raw = getattr(settings, "JITSI_FALLBACK_DOMAIN", "")
    fallback_domain = (
        normalize_jitsi_domain(fallback_domain_raw, default="")
        if (fallback_domain_raw or "").strip()
        else ""
    )
    configured_fallback_url = sanitize_http_url(getattr(settings, "JITSI_FALLBACK_URL", ""))

    fallback_url = ""
    fallback_embed_url = ""
    fallback_label = ""
    if fallback_domain:
        fallback_url = f"https://{fallback_domain}/{room_name}"
        fallback_embed_url = _build_jitsi_embed_url(fallback_domain, room_name, display_name)
        fallback_label = f"Fallback Jitsi ({fallback_domain})"
    elif configured_fallback_url:
        fallback_url = configured_fallback_url
        fallback_label = "Configured Fallback Meeting"

    return {
        "domain": domain,
        "room_name": room_name,
        "embed_url": embed_url,
        "direct_url": direct_url,
        "fresh_room_token": secrets.token_hex(5),
        "external_meeting_url": external_meeting_url,
        "fallback_domain": fallback_domain,
        "fallback_url": fallback_url,
        "fallback_embed_url": fallback_embed_url,
        "fallback_label": fallback_label,
        "is_custom_room": is_custom_room,
    }


def is_appointment_reviewable(appointment):
    """Return True only when the appointment is Completed or has a completed payment."""
    if appointment is None:
        return False
    return (
        appointment.status == "completed"
        or appointment.payments.filter(status="completed").exists()
    )


def get_reviewable_appointments_for_patient(patient_profile):
    """Return unreviewed appointments for patient_profile that are Completed or Paid."""
    if patient_profile is None:
        return Appointment.objects.none()
    return (
        Appointment.objects.filter(
            Q(status="completed") | Q(payments__status="completed"),
            patient=patient_profile,
            review__isnull=True,
        )
        .select_related("doctor__user")
        .distinct()
    )
