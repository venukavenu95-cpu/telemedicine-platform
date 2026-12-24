import hashlib
import re
import secrets
from decimal import Decimal

from django.utils import timezone

from .models import Appointment, DemoPaymentDetail, Payment
from .utils import get_user_profiles

METHOD_REF_PREFIX = {
    "gpay": "GPAY",
    "phonepe": "PHONEPE",
    "paytm": "PAYTM",
    "upi_qr": "UPIQR",
    "card": "CARD",
    "netbanking": "NETBANK",
}

METHOD_LABEL_MAP = dict(DemoPaymentDetail.METHOD_CHOICES)

# Demo / Simulation Mode banks: internal keys retain "Demo" audit prefix while UI labels stay clean.
DEMO_NETBANKING_BANKS = [
    ("Demo State Bank", "State Bank"),
    ("Demo HDFC Bank", "HDFC Bank"),
    ("Demo ICICI Bank", "ICICI Bank"),
    ("Demo Axis Bank", "Axis Bank"),
    ("Demo Canara Bank", "Canara Bank"),
]

DEMO_NETBANKING_BANK_KEYS = {key for key, _ in DEMO_NETBANKING_BANKS}

_LONG_DIGITS_RE = re.compile(r"\d{12,}")


def format_dd_mm_yyyy(value):
    """Format a date or datetime as DD-MM-YYYY."""
    if value is None:
        return ""
    if hasattr(value, "hour"):
        dt = timezone.localtime(value) if timezone.is_aware(value) else value
        return dt.strftime("%d-%m-%Y")
    return value.strftime("%d-%m-%Y")


def format_dd_mm_yyyy_time(value):
    """Format a datetime as DD-MM-YYYY HH:MM."""
    if value is None:
        return ""
    dt = timezone.localtime(value) if timezone.is_aware(value) else value
    return dt.strftime("%d-%m-%Y %H:%M")


def generate_demo_reference_id(method_code, appointment_id):
    """Generate a unique-format demo reference ID such as DEMO-GPAY-20261224-A3-7F9C12."""
    code = METHOD_REF_PREFIX.get(method_code, "DEMO")
    date_part = timezone.localtime(timezone.now()).strftime("%Y%m%d")
    token = secrets.token_hex(3).upper()
    return f"DEMO-{code}-{date_part}-A{int(appointment_id)}-{token}"


def mask_demo_upi_handle(raw_handle):
    """Mask optional UPI demo handle so no sensitive raw identifier or card number is stored."""
    cleaned = (raw_handle or "").strip()
    if not cleaned:
        return ""
    # Strip any control characters and reject anything resembling a card number.
    cleaned = re.sub(r"[\r\n\t\x00-\x1f\x7f]", "", cleaned)
    compact_digits = re.sub(r"[\s-]", "", cleaned)
    if _LONG_DIGITS_RE.search(compact_digits):
        return ""
    if "@" in cleaned:
        local, domain = cleaned.split("@", 1)
        domain = re.sub(r"[^A-Za-z0-9.-]", "", domain)[:32]
        local = re.sub(r"[^A-Za-z0-9._-]", "", local)
        if not local or not domain:
            return "demo@upi"
        prefix = local[:2] if len(local) >= 2 else local[:1]
        return f"{prefix}***@{domain}"[:120]
    return ""


def sanitize_demo_paid_detail(method_code, demo_upi_handle="", demo_bank=""):
    """Build a strictly non-sensitive display hint for the demo payment record."""
    if method_code == "card":
        return "Demo Card (•••• 4242)"
    if method_code == "netbanking":
        if demo_bank in DEMO_NETBANKING_BANK_KEYS:
            return demo_bank
        return "Demo NetBanking"
    if method_code in ("gpay", "phonepe", "paytm", "upi_qr"):
        masked = mask_demo_upi_handle(demo_upi_handle)
        if masked:
            return masked
        if method_code == "upi_qr":
            return "Demo UPI QR"
        return ""
    return ""


def authorize_patient_profile_access(user, patient):
    """
    Authorize viewing or updating a Patient profile.

    Returns (allowed, can_edit, role, reason).
    - Patient: read/write on own profile only; 403 on other patients.
    - Doctor: read-only only for patients linked to their assigned appointments; 403 otherwise.
    - Admin: read-only oversight access; 403 on write.
    - Others/guests: denied.
    """
    if not user or not user.is_authenticated or not user.is_active:
        return False, False, "guest", "Authentication required."

    doctor_profile, patient_profile, role = get_user_profiles(user)

    if role == "patient":
        if patient_profile is not None and patient_profile.pk == patient.pk:
            return True, True, role, ""
        return False, False, role, "You are not authorized to access another patient's profile."

    if role == "doctor":
        if (
            doctor_profile is not None
            and Appointment.objects.filter(doctor=doctor_profile, patient=patient).exists()
        ):
            return True, False, role, ""
        return (
            False,
            False,
            role,
            "You can only view profiles for patients linked to your assigned appointments.",
        )

    if role == "admin":
        return True, False, role, ""

    return False, False, role, "You are not authorized to access this patient profile."


def authorize_appointment_billing_access(user, appointment):
    """
    Authorize viewing billing receipts for an appointment.

    Returns (allowed, role, is_owner_patient).
    """
    if not user or not user.is_authenticated or not user.is_active:
        return False, "guest", False

    doctor_profile, patient_profile, role = get_user_profiles(user)

    if role == "patient" and patient_profile is not None:
        if appointment.patient_id == patient_profile.pk:
            return True, role, True
        return False, role, False

    if role == "doctor" and doctor_profile is not None:
        if appointment.doctor_id == doctor_profile.pk:
            return True, role, False
        return False, role, False

    if role == "admin":
        return True, role, False

    return False, role, False


def _infer_legacy_method_label(payment_id):
    raw = (payment_id or "").upper()
    if raw.startswith("DEMO-"):
        parts = raw.split("-")
        if len(parts) >= 2:
            for code, prefix in METHOD_REF_PREFIX.items():
                if parts[1] == prefix:
                    return METHOD_LABEL_MAP[code]
        return "Demo Payment"
    return "Recorded Payment"


def get_payment_summary_for_payment(payment):
    """Return a normalized billing summary dict for a Payment instance."""
    if payment is None:
        return None
    demo_detail = getattr(payment, "demo_detail", None)
    if demo_detail is not None:
        method_code = demo_detail.method
        method_label = demo_detail.get_method_display()
        is_demo = bool(demo_detail.is_demo)
        paid_detail = demo_detail.paid_detail or ""
        payment_dt = demo_detail.verified_at or payment.payment_date or payment.created_at
    else:
        method_code = "recorded"
        method_label = _infer_legacy_method_label(payment.payment_id)
        is_demo = str(payment.payment_id or "").upper().startswith("DEMO-")
        paid_detail = ""
        payment_dt = payment.payment_date or payment.created_at

    is_paid = payment.status == "completed"
    return {
        "payment": payment,
        "payment_id": payment.payment_id,
        "amount": payment.amount,
        "status": payment.status,
        "is_paid": is_paid,
        "status_label": "Paid / Received" if is_paid else payment.get_status_display(),
        "method_code": method_code,
        "method_label": method_label,
        "is_demo": is_demo,
        "paid_detail": paid_detail,
        "payment_datetime": payment_dt,
        "payment_date_display": format_dd_mm_yyyy(payment_dt),
        "payment_datetime_display": format_dd_mm_yyyy_time(payment_dt),
    }


def get_completed_payment_for_appointment(appointment):
    """Return the most recent completed Payment (with demo_detail preloaded) or None."""
    if appointment is None:
        return None
    return (
        Payment.objects.filter(appointment=appointment, status="completed")
        .select_related("demo_detail")
        .order_by("-payment_date", "-id")
        .first()
    )


def get_payment_summary_for_appointment(appointment):
    """Return the normalized billing summary dict for an appointment's latest completed payment."""
    payment = get_completed_payment_for_appointment(appointment)
    return get_payment_summary_for_payment(payment)


def get_payment_summary_map(appointments):
    """Batch-load completed payment summaries keyed by appointment_id in a single query."""
    appointment_ids = []
    for item in appointments:
        pk = getattr(item, "pk", item)
        if pk is not None:
            appointment_ids.append(pk)

    if not appointment_ids:
        return {}

    summary_map = {}
    payments = (
        Payment.objects.filter(appointment_id__in=appointment_ids, status="completed")
        .select_related("demo_detail")
        .order_by("-payment_date", "-id")
    )
    for payment in payments:
        if payment.appointment_id not in summary_map:
            summary_map[payment.appointment_id] = get_payment_summary_for_payment(payment)
    return summary_map


def get_appointment_fee(appointment):
    """Return the consultation fee for an appointment as a quantized Decimal."""
    fee = getattr(appointment.doctor, "consultation_fee", None)
    if fee is None:
        return Decimal("0.00")
    return Decimal(fee).quantize(Decimal("0.01"))


def build_receipt_text(appointment, summary):
    """Render a clean plain-text payment receipt with DD-MM-YYYY formatting and zero secrets."""
    lines = [
        "============================================================",
        "         TELEMEDICINE PLATFORM - PAYMENT RECEIPT",
        "============================================================",
    ]
    if summary["is_demo"]:
        lines.append("MODE: Demo / Simulation Mode - No Real Charge")
        lines.append("------------------------------------------------------------")

    lines.extend(
        [
            f"Status           : {summary['status_label']}",
            f"Reference ID     : {summary['payment_id']}",
            f"Payment Method   : {summary['method_label']}",
        ]
    )
    if summary["paid_detail"]:
        lines.append(f"Method Detail    : {summary['paid_detail']}")

    lines.extend(
        [
            f"Payment Date     : {summary['payment_datetime_display']}",
            "------------------------------------------------------------",
            f"Appointment ID   : #{appointment.pk}",
            f"Appointment Date : {format_dd_mm_yyyy(appointment.appointment_date)} {appointment.appointment_time.strftime('%H:%M')}",
            f"Consultation Mode: {appointment.get_mode_display()}",
            f"Doctor           : {appointment.doctor}",
            f"Specialization   : {appointment.doctor.specialization}",
            f"Patient          : {appointment.patient}",
            "------------------------------------------------------------",
            f"Amount Paid      : INR {Decimal(summary['amount']):.2f}",
            "============================================================",
        ]
    )
    if summary["is_demo"]:
        lines.append("Note: This receipt is generated by Demo / Simulation Mode.")
        lines.append("No real payment gateway, bank account, or card was charged.")
    lines.append("Generated by Telemedicine Platform (PY-HC-005)")
    return "\n".join(lines) + "\n"


def build_demo_upi_qr_svg(seed_text):
    """
    Generate a local, deterministic inline SVG demo QR placeholder (no external API).

    Clearly non-scannable / simulated for project demonstrations only.
    """
    digest = hashlib.sha256(str(seed_text).encode("utf-8")).digest()
    size = 21
    cell = 6
    quiet = 12
    total = size * cell + quiet * 2
    rects = []

    def add_finder(ox, oy):
        for r in range(7):
            for c in range(7):
                border = r in (0, 6) or c in (0, 6)
                center = 2 <= r <= 4 and 2 <= c <= 4
                if border or center:
                    x = quiet + (ox + c) * cell
                    y = quiet + (oy + r) * cell
                    rects.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="#1f2937"/>')

    def in_finder(r, c):
        return (
            (r < 8 and c < 8)
            or (r < 8 and c >= size - 8)
            or (r >= size - 8 and c < 8)
        )

    add_finder(0, 0)
    add_finder(size - 7, 0)
    add_finder(0, size - 7)

    bit_index = 0
    for r in range(size):
        for c in range(size):
            if in_finder(r, c):
                continue
            byte_val = digest[(bit_index // 8) % len(digest)]
            bit_val = (byte_val >> (bit_index % 8)) & 1
            bit_index += 1
            # Keep a subtle center gap so it is visibly a demo placeholder.
            if 8 <= r <= 12 and 8 <= c <= 12:
                continue
            if bit_val:
                x = quiet + c * cell
                y = quiet + r * cell
                rects.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="#374151"/>')

    center_y = total // 2 + 3
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total}" height="{total}" '
        f'viewBox="0 0 {total} {total}" role="img" '
        f'aria-label="Simulated Demo QR Placeholder - Do Not Scan">'
        f'<rect width="{total}" height="{total}" rx="8" fill="#ffffff" stroke="#d1d5db" stroke-width="2"/>'
        f'{"".join(rects)}'
        f'<rect x="{total // 2 - 22}" y="{total // 2 - 10}" width="44" height="20" rx="4" fill="#fff3cd" stroke="#ffc107"/>'
        f'<text x="{total // 2}" y="{center_y}" text-anchor="middle" '
        f'font-family="Arial, sans-serif" font-size="9" font-weight="bold" fill="#664d03">QR</text>'
        f"</svg>"
    )
