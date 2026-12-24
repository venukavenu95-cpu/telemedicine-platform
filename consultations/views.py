import json

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, Sum
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.generic import (
    CreateView,
    DetailView,
    FormView,
    ListView,
    TemplateView,
    UpdateView,
    View,
)

from .forms import (
    AppointmentMeetingLinkForm,
    MessageCreateForm,
    PatientRegistrationForm,
    PatientReviewForm,
    PrescriptionForm,
    PrescriptionItemFormSet,
    StyledAuthenticationForm,
)
from .models import (
    Appointment,
    Availability,
    Doctor,
    HealthMetric,
    Message,
    Patient,
    Payment,
    Prescription,
    Review,
)
from .utils import (
    MAX_CHAT_MESSAGE_LENGTH,
    authorize_appointment_participant,
    broadcast_chat_message,
    format_user_display,
    get_reviewable_appointments_for_patient,
    get_user_profiles,
    is_appointment_reviewable,
    sanitize_http_url,
    serialize_chat_message,
)


class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        _, _, role = get_user_profiles(self.request.user)
        return role == "admin"

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return super().handle_no_permission()
        messages.error(self.request, "Only administrators can access that page.")
        return redirect("consultations:dashboard")


class PatientRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        _, patient_profile, role = get_user_profiles(self.request.user)
        return role == "patient" and patient_profile is not None

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return super().handle_no_permission()
        messages.error(self.request, "This action is available to patient accounts only.")
        return redirect("consultations:dashboard")


class DoctorOrAdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        doctor_profile, _, role = get_user_profiles(self.request.user)
        return role == "admin" or (role == "doctor" and doctor_profile is not None)

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return super().handle_no_permission()
        return HttpResponseForbidden("Only doctors and admins can manage prescriptions.")


class UserLoginView(LoginView):
    template_name = "consultations/login.html"
    authentication_form = StyledAuthenticationForm
    redirect_authenticated_user = True

    def get_success_url(self):
        return self.get_redirect_url() or str(reverse_lazy("consultations:dashboard"))


class PatientRegisterView(FormView):
    template_name = "consultations/register.html"
    form_class = PatientRegistrationForm
    success_url = reverse_lazy("consultations:dashboard")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("consultations:dashboard")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(
            self.request,
            "Registration complete. Welcome to your patient dashboard!",
        )
        return super().form_valid(form)


class HomeView(TemplateView):
    template_name = "consultations/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["doctors"] = Doctor.objects.filter(is_available=True).select_related("user")[:6]
        context["doctor_count"] = Doctor.objects.count()
        context["patient_count"] = Patient.objects.count()
        context["appointment_count"] = Appointment.objects.count()
        return context


class DoctorListView(ListView):
    model = Doctor
    template_name = "consultations/doctors.html"
    context_object_name = "doctors"

    def get_queryset(self):
        queryset = Doctor.objects.select_related("user").annotate(
            avg_rating=Avg("reviews__rating"),
            review_count=Count("reviews"),
        )
        specialization = self.request.GET.get("specialization")
        if specialization:
            queryset = queryset.filter(specialization__icontains=specialization)
        return queryset


class DoctorDetailView(DetailView):
    model = Doctor
    template_name = "consultations/doctor_detail.html"
    context_object_name = "doctor"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["availabilities"] = self.object.availabilities.filter(is_active=True)
        context["reviews"] = self.object.reviews.select_related("patient__user")
        return context


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "consultations/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        doctor_profile, patient_profile, role = get_user_profiles(user)
        # Dual-role doctor-admin accounts render doctor-first on /dashboard/; full cross-doctor view lives in /admin/.
        display_role = "doctor" if (role == "admin" and doctor_profile is not None) else role

        context["user_role"] = display_role
        context["doctor_profile"] = doctor_profile
        context["patient_profile"] = patient_profile
        context["appointments"] = Appointment.objects.none()
        context["prescriptions"] = Prescription.objects.none()
        context["health_metrics"] = HealthMetric.objects.none()
        context["payments"] = Payment.objects.none()

        if display_role == "doctor" and doctor_profile:
            context["appointments"] = (
                Appointment.objects.filter(doctor=doctor_profile)
                .select_related("patient__user", "doctor__user")
            )
            context["prescriptions"] = (
                Prescription.objects.filter(doctor=doctor_profile)
                .select_related("patient__user", "doctor__user", "appointment")
                .order_by("-prescribed_date", "-created_at")
            )
        elif display_role == "patient" and patient_profile:
            context["appointments"] = (
                Appointment.objects.filter(patient=patient_profile)
                .select_related("doctor__user", "patient__user")
            )
            context["prescriptions"] = (
                Prescription.objects.filter(patient=patient_profile)
                .select_related("doctor__user", "patient__user", "appointment")
                .order_by("-prescribed_date", "-created_at")
            )
            context["health_metrics"] = HealthMetric.objects.filter(
                patient=patient_profile
            )[:10]
            context["payments"] = (
                Payment.objects.filter(patient=patient_profile)
                .select_related("appointment__doctor__user")
                .order_by("-created_at")
            )
        elif display_role == "admin":
            context["doctor_count"] = Doctor.objects.count()
            context["patient_count"] = Patient.objects.count()
            context["appointment_count"] = Appointment.objects.count()
            context["total_revenue"] = (
                Payment.objects.filter(status="completed").aggregate(total=Sum("amount"))["total"]
                or 0
            )
            context["appointments"] = Appointment.objects.select_related(
                "doctor__user", "patient__user"
            )[:15]
            context["prescriptions"] = Prescription.objects.select_related(
                "doctor__user", "patient__user", "appointment"
            ).order_by("-prescribed_date", "-created_at")[:10]

        context["recent_messages"] = (
            Message.objects.filter(receiver=user)
            .select_related(
                "sender__doctor_profile",
                "sender__patient_profile",
                "appointment__doctor__user",
                "appointment__patient__user",
            )
            .order_by("-created_at")[:5]
        )
        context["unread_messages"] = Message.objects.filter(
            receiver=user, is_read=False
        ).count()
        return context


class AppointmentCreateView(PatientRequiredMixin, CreateView):
    model = Appointment
    template_name = "consultations/book_appointment.html"
    fields = [
        "doctor",
        "appointment_date",
        "appointment_time",
        "mode",
        "symptoms",
        "meeting_link",
    ]
    success_url = reverse_lazy("consultations:dashboard")

    def get_initial(self):
        initial = super().get_initial()
        doctor_id = self.request.GET.get("doctor")
        if doctor_id:
            initial["doctor"] = doctor_id
        return initial

    def form_valid(self, form):
        _, patient_profile, _ = get_user_profiles(self.request.user)
        if not patient_profile:
            messages.error(
                self.request,
                "A Patient profile is required before booking an appointment.",
            )
            return redirect("consultations:dashboard")
        form.instance.patient = patient_profile
        messages.success(self.request, "Appointment scheduled successfully.")
        return super().form_valid(form)


class AppointmentUpdateView(LoginRequiredMixin, UpdateView):
    model = Appointment
    template_name = "consultations/appointment_update.html"
    fields = ["status", "diagnosis", "notes", "meeting_link"]
    success_url = reverse_lazy("consultations:dashboard")

    def get_queryset(self):
        doctor_profile, _, role = get_user_profiles(self.request.user)
        if role == "admin":
            return Appointment.objects.select_related("doctor__user", "patient__user")
        if role == "doctor" and doctor_profile:
            return Appointment.objects.filter(doctor=doctor_profile).select_related(
                "doctor__user", "patient__user"
            )
        return Appointment.objects.none()

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        doctor_profile, _, role = get_user_profiles(request.user)
        if role not in ("doctor", "admin") or (role == "doctor" and not doctor_profile):
            messages.error(request, "Only the assigned doctor or an admin can update appointments.")
            return redirect("consultations:dashboard")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        messages.success(self.request, "Appointment updated successfully.")
        return super().form_valid(form)


class VideoCallView(LoginRequiredMixin, DetailView):
    model = Appointment
    template_name = "consultations/video_call.html"
    context_object_name = "appointment"

    def get_queryset(self):
        doctor_profile, patient_profile, role = get_user_profiles(self.request.user)
        qs = Appointment.objects.select_related("doctor__user", "patient__user")
        if role == "admin":
            return qs
        if role == "doctor" and doctor_profile:
            return qs.filter(doctor=doctor_profile)
        if role == "patient" and patient_profile:
            return qs.filter(patient=patient_profile)
        return Appointment.objects.none()

    def _can_edit_meeting_link(self, appointment):
        allowed, role, _, is_assigned_doctor, _ = authorize_appointment_participant(
            self.request.user, appointment
        )
        return allowed and (is_assigned_doctor or role == "admin")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        chat_messages = list(
            Message.objects.filter(appointment=self.object)
            .select_related(
                "sender__doctor_profile",
                "sender__patient_profile",
                "receiver__doctor_profile",
                "receiver__patient_profile",
            )
            .order_by("created_at", "id")
        )
        meeting_url = sanitize_http_url(self.object.meeting_link)
        can_edit_meeting_link = self._can_edit_meeting_link(self.object)
        meeting_link_form = kwargs.get("meeting_link_form") or AppointmentMeetingLinkForm(
            instance=self.object
        )

        context["chat_messages"] = chat_messages
        context["meeting_url"] = meeting_url
        context["can_edit_meeting_link"] = can_edit_meeting_link
        context["meeting_link_form"] = meeting_link_form
        context["video_chat_config"] = {
            "appointmentId": self.object.pk,
            "currentUserId": self.request.user.pk,
            "wsPath": f"/ws/appointments/{self.object.pk}/chat/",
            "chatApiUrl": reverse("consultations:video_call_chat", args=[self.object.pk]),
            "maxLength": MAX_CHAT_MESSAGE_LENGTH,
            "meetingUrl": meeting_url,
        }
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not self._can_edit_meeting_link(self.object):
            messages.error(
                request,
                "Only the assigned doctor or an admin can update the meeting link.",
            )
            return redirect("consultations:video_call", pk=self.object.pk)

        if request.POST.get("clear_link") == "1":
            self.object.meeting_link = None
            self.object.save(update_fields=["meeting_link", "updated_at"])
            messages.success(request, "Meeting link cleared.")
            return redirect("consultations:video_call", pk=self.object.pk)

        form = AppointmentMeetingLinkForm(request.POST, instance=self.object)
        if form.is_valid():
            updated = form.save()
            if updated.meeting_link:
                messages.success(request, "Meeting link updated successfully.")
            else:
                messages.success(request, "Meeting link cleared.")
            return redirect("consultations:video_call", pk=self.object.pk)

        context = self.get_context_data(meeting_link_form=form)
        return self.render_to_response(context, status=400)


class VideoCallChatView(View):
    http_method_names = ["get", "post"]

    def _get_authorized_context(self, request, pk):
        if not request.user.is_authenticated:
            return None, None, JsonResponse({"error": "Authentication required."}, status=401)
        appointment = (
            Appointment.objects.select_related("doctor__user", "patient__user")
            .filter(pk=pk)
            .first()
        )
        if not appointment:
            return None, None, JsonResponse({"error": "Appointment not found."}, status=404)
        allowed, _, receiver, _, _ = authorize_appointment_participant(request.user, appointment)
        if not allowed or receiver is None:
            return None, None, JsonResponse(
                {"error": "You are not authorized to access messages in this consultation."},
                status=403,
            )
        return appointment, receiver, None

    def get(self, request, pk):
        appointment, _, error_response = self._get_authorized_context(request, pk)
        if error_response:
            return error_response

        qs = (
            Message.objects.filter(appointment=appointment)
            .select_related(
                "sender__doctor_profile",
                "sender__patient_profile",
                "receiver__doctor_profile",
                "receiver__patient_profile",
            )
            .order_by("id")
        )
        after_id_raw = request.GET.get("after_id")
        if after_id_raw not in (None, ""):
            try:
                after_id = int(after_id_raw)
                if after_id < 0:
                    raise ValueError("after_id must be non-negative")
            except (TypeError, ValueError):
                return JsonResponse({"error": "Invalid after_id parameter."}, status=400)
            qs = qs.filter(pk__gt=after_id)

        messages_payload = [serialize_chat_message(msg) for msg in qs[:100]]
        return JsonResponse(
            {
                "appointment_id": appointment.pk,
                "messages": messages_payload,
            }
        )

    def post(self, request, pk):
        appointment, receiver, error_response = self._get_authorized_context(request, pk)
        if error_response:
            return error_response

        try:
            data = json.loads(request.body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return JsonResponse({"error": "Invalid JSON payload."}, status=400)

        if not isinstance(data, dict) or not isinstance(data.get("content"), str):
            return JsonResponse({"error": "Message cannot be empty"}, status=400)

        content = data["content"].strip()
        if not content:
            return JsonResponse({"error": "Message cannot be empty"}, status=400)
        if len(content) > MAX_CHAT_MESSAGE_LENGTH:
            return JsonResponse(
                {"error": f"Message is too long (maximum {MAX_CHAT_MESSAGE_LENGTH} characters)."},
                status=400,
            )

        msg = Message.objects.create(
            sender=request.user,
            receiver=receiver,
            appointment=appointment,
            content=content,
        )
        msg = Message.objects.select_related(
            "sender__doctor_profile",
            "sender__patient_profile",
            "receiver__doctor_profile",
            "receiver__patient_profile",
        ).get(pk=msg.pk)
        payload = serialize_chat_message(msg)
        broadcast_chat_message(appointment.pk, payload)
        return JsonResponse(payload)


class PrescriptionListView(DoctorOrAdminRequiredMixin, ListView):
    model = Prescription
    template_name = "consultations/prescriptions_list.html"
    context_object_name = "prescriptions"

    def get_queryset(self):
        doctor_profile, _, role = get_user_profiles(self.request.user)
        qs = (
            Prescription.objects.select_related(
                "doctor__user", "patient__user", "appointment"
            )
            .prefetch_related("items")
            .order_by("-prescribed_date", "-created_at", "-id")
        )
        # Dual-role doctor-admin accounts scope inline views to their own records (full cross-doctor view via /admin/).
        if doctor_profile is not None and role in ("doctor", "admin"):
            return qs.filter(doctor=doctor_profile)
        if role == "admin":
            return qs
        return Prescription.objects.none()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        doctor_profile, _, role = get_user_profiles(self.request.user)
        effective_admin = role == "admin" and doctor_profile is None
        context["is_admin"] = effective_admin
        appt_qs = Appointment.objects.select_related(
            "doctor__user", "patient__user"
        ).prefetch_related("prescriptions").order_by(
            "-appointment_date", "-appointment_time", "-id"
        )
        if effective_admin:
            context["appointments"] = appt_qs[:30]
        elif doctor_profile is not None and role in ("doctor", "admin"):
            context["appointments"] = appt_qs.filter(doctor=doctor_profile)
        else:
            context["appointments"] = Appointment.objects.none()
        return context


class PrescriptionCreateView(DoctorOrAdminRequiredMixin, View):
    template_name = "consultations/prescription_form.html"

    def get(self, request):
        form = PrescriptionForm(
            user=request.user,
            preferred_appointment_id=request.GET.get("appointment"),
        )
        formset = PrescriptionItemFormSet(prefix="items")
        return render(
            request,
            self.template_name,
            {
                "form": form,
                "formset": formset,
                "is_edit": False,
            },
        )

    def post(self, request):
        form = PrescriptionForm(request.POST, user=request.user)
        formset = PrescriptionItemFormSet(request.POST, prefix="items")
        if form.is_valid() and formset.is_valid():
            appointment = form.cleaned_data["appointment"]
            doctor_profile, _, role = get_user_profiles(request.user)
            if role != "admin" and (
                not doctor_profile or appointment.doctor_id != doctor_profile.pk
            ):
                return HttpResponseForbidden(
                    "You can only create prescriptions for your assigned appointments."
                )
            with transaction.atomic():
                prescription = form.save(commit=False)
                prescription.appointment = appointment
                prescription.doctor = appointment.doctor
                prescription.patient = appointment.patient
                prescription.save()
                formset.instance = prescription
                formset.save()
            messages.success(request, f"Prescription #{prescription.pk} created successfully.")
            return redirect("consultations:prescriptions")

        return render(
            request,
            self.template_name,
            {
                "form": form,
                "formset": formset,
                "is_edit": False,
            },
            status=400,
        )


class PrescriptionUpdateView(DoctorOrAdminRequiredMixin, View):
    template_name = "consultations/prescription_form.html"

    def _get_prescription(self, request, pk):
        doctor_profile, _, role = get_user_profiles(request.user)
        qs = Prescription.objects.select_related(
            "doctor__user", "patient__user", "appointment"
        ).prefetch_related("items")
        if role == "admin":
            return get_object_or_404(qs, pk=pk)
        if role == "doctor" and doctor_profile:
            return get_object_or_404(qs, pk=pk, doctor=doctor_profile)
        return get_object_or_404(Prescription.objects.none(), pk=pk)

    def get(self, request, pk):
        prescription = self._get_prescription(request, pk)
        form = PrescriptionForm(instance=prescription, user=request.user)
        formset = PrescriptionItemFormSet(instance=prescription, prefix="items")
        return render(
            request,
            self.template_name,
            {
                "form": form,
                "formset": formset,
                "prescription": prescription,
                "is_edit": True,
            },
        )

    def post(self, request, pk):
        prescription = self._get_prescription(request, pk)
        form = PrescriptionForm(request.POST, instance=prescription, user=request.user)
        formset = PrescriptionItemFormSet(
            request.POST, instance=prescription, prefix="items"
        )
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                updated = form.save(commit=False)
                updated.appointment = prescription.appointment
                updated.doctor = prescription.doctor
                updated.patient = prescription.patient
                updated.save()
                formset.save()
            messages.success(request, f"Prescription #{prescription.pk} updated successfully.")
            return redirect("consultations:prescriptions")

        return render(
            request,
            self.template_name,
            {
                "form": form,
                "formset": formset,
                "prescription": prescription,
                "is_edit": True,
            },
            status=400,
        )


class PrescriptionDetailView(LoginRequiredMixin, DetailView):
    model = Prescription
    template_name = "consultations/prescription_detail.html"
    context_object_name = "prescription"

    def get_queryset(self):
        doctor_profile, patient_profile, role = get_user_profiles(self.request.user)
        qs = Prescription.objects.select_related(
            "doctor__user", "patient__user", "appointment"
        ).prefetch_related("items")
        if role == "admin":
            return qs
        if role == "doctor" and doctor_profile:
            return qs.filter(doctor=doctor_profile)
        if role == "patient" and patient_profile:
            return qs.filter(patient=patient_profile)
        return Prescription.objects.none()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        doctor_profile, patient_profile, role = get_user_profiles(self.request.user)
        prescription = self.object
        appointment = prescription.appointment

        can_edit_prescription = role == "admin" or (
            role == "doctor"
            and doctor_profile is not None
            and prescription.doctor_id == doctor_profile.pk
        )
        is_assigned_patient = (
            role == "patient"
            and patient_profile is not None
            and appointment.patient_id == patient_profile.pk
        )
        existing_review = Review.objects.filter(appointment=appointment).first()
        can_review = (
            is_assigned_patient
            and existing_review is None
            and is_appointment_reviewable(appointment)
        )

        context["can_edit_prescription"] = can_edit_prescription
        context["is_assigned_patient"] = is_assigned_patient
        context["existing_review"] = existing_review
        context["can_review"] = can_review
        if can_review:
            context["review_form"] = PatientReviewForm()
        return context


@method_decorator(require_POST, name="dispatch")
class AppointmentReviewSubmitView(PatientRequiredMixin, View):
    def post(self, request, pk):
        _, patient_profile, _ = get_user_profiles(request.user)
        appointment = get_object_or_404(
            Appointment.objects.select_related("doctor__user", "patient__user"),
            pk=pk,
        )
        if appointment.patient_id != patient_profile.pk:
            return HttpResponseForbidden("You can only review your own appointments.")

        fallback_url = reverse("consultations:doctors")
        raw_next = request.POST.get("next", "")
        redirect_url = (
            raw_next
            if raw_next
            and url_has_allowed_host_and_scheme(
                raw_next, allowed_hosts={request.get_host()}, require_https=request.is_secure()
            )
            else fallback_url
        )

        if not is_appointment_reviewable(appointment):
            messages.error(
                request,
                "You can only review an appointment after it is completed or paid.",
            )
            return redirect(redirect_url)

        if Review.objects.filter(appointment=appointment).exists():
            messages.error(request, "You have already reviewed this appointment.")
            return redirect(redirect_url)

        form = PatientReviewForm(request.POST)
        if not form.is_valid():
            messages.error(request, "Please select a rating between 1 and 5.")
            return redirect(redirect_url)

        try:
            Review.objects.create(
                appointment=appointment,
                patient=patient_profile,
                doctor=appointment.doctor,
                rating=form.cleaned_data["rating"],
                comment=(form.cleaned_data.get("comment") or "").strip(),
            )
        except IntegrityError:
            messages.error(request, "You have already reviewed this appointment.")
            return redirect(redirect_url)

        messages.success(request, "Thank you! Your review has been submitted.")
        return redirect(redirect_url)


class HealthMetricCreateView(PatientRequiredMixin, CreateView):
    model = HealthMetric
    template_name = "consultations/health_metric_form.html"
    fields = [
        "blood_pressure_systolic",
        "blood_pressure_diastolic",
        "heart_rate",
        "temperature",
        "weight",
        "blood_sugar",
        "oxygen_level",
        "recorded_date",
        "notes",
    ]
    success_url = reverse_lazy("consultations:dashboard")

    def form_valid(self, form):
        _, patient_profile, _ = get_user_profiles(self.request.user)
        if not patient_profile:
            messages.error(
                self.request,
                "Please complete your Patient profile before logging health metrics.",
            )
            return redirect("consultations:dashboard")
        form.instance.patient = patient_profile
        messages.success(self.request, "Health metric recorded.")
        return super().form_valid(form)


class MessageInboxView(LoginRequiredMixin, TemplateView):
    template_name = "consultations/messages.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        base_qs = Message.objects.select_related(
            "sender__doctor_profile",
            "sender__patient_profile",
            "receiver__doctor_profile",
            "receiver__patient_profile",
            "appointment__doctor__user",
            "appointment__patient__user",
        )
        received_messages = base_qs.filter(receiver=user).order_by("-created_at")
        sent_messages = base_qs.filter(sender=user).order_by("-created_at")
        active_tab = self.request.GET.get("tab", "received")
        if active_tab not in ("received", "sent"):
            active_tab = "received"

        context["received_messages"] = received_messages
        context["sent_messages"] = sent_messages
        context["messages_list"] = received_messages
        context["unread_count"] = received_messages.filter(is_read=False).count()
        context["active_tab"] = active_tab
        return context


class MessageCreateView(LoginRequiredMixin, CreateView):
    model = Message
    form_class = MessageCreateForm
    template_name = "consultations/message_form.html"
    success_url = reverse_lazy("consultations:messages")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        kwargs["preferred_receiver_id"] = self.request.GET.get("to") or self.request.GET.get("receiver")
        kwargs["preferred_appointment_id"] = self.request.GET.get("appointment")
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["appointment_receiver_map"] = getattr(
            context["form"], "appointment_receiver_map", {}
        )
        return context

    def form_valid(self, form):
        form.instance.sender = self.request.user
        receiver_name = format_user_display(form.cleaned_data["receiver"])
        messages.success(self.request, f"Message sent to {receiver_name}.")
        return super().form_valid(form)


@method_decorator(require_POST, name="dispatch")
class MarkMessageReadView(LoginRequiredMixin, View):
    def post(self, request, pk):
        msg = get_object_or_404(Message, pk=pk, receiver=request.user)
        if not msg.is_read:
            msg.is_read = True
            msg.read_at = timezone.now()
            msg.save(update_fields=["is_read", "read_at"])
        messages.success(request, "Message marked as read.")
        return redirect("consultations:messages")


class PaymentCreateView(PatientRequiredMixin, CreateView):
    model = Payment
    template_name = "consultations/payment_form.html"
    fields = ["appointment", "amount", "payment_id"]

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        _, patient_profile, _ = get_user_profiles(self.request.user)
        if patient_profile:
            form.fields["appointment"].queryset = Appointment.objects.filter(
                patient=patient_profile
            ).select_related("doctor__user")
        else:
            form.fields["appointment"].queryset = Appointment.objects.none()
        return form

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        _, patient_profile, _ = get_user_profiles(self.request.user)
        paid_appointment = None
        paid_raw = self.request.GET.get("paid")
        if paid_raw and patient_profile:
            try:
                paid_id = int(paid_raw)
                paid_appointment = (
                    Appointment.objects.filter(
                        pk=paid_id,
                        patient=patient_profile,
                        payments__status="completed",
                        review__isnull=True,
                    )
                    .select_related("doctor__user")
                    .distinct()
                    .first()
                )
            except (TypeError, ValueError):
                paid_appointment = None
        context["paid_appointment"] = paid_appointment
        return context

    def form_valid(self, form):
        _, patient_profile, _ = get_user_profiles(self.request.user)
        if not patient_profile or form.instance.appointment.patient_id != patient_profile.pk:
            messages.error(self.request, "You can only pay for your own appointments.")
            return redirect("consultations:dashboard")
        form.instance.patient = patient_profile
        form.instance.status = "completed"
        form.instance.payment_date = timezone.now()
        self.object = form.save()
        messages.success(self.request, "Payment recorded successfully.")
        return redirect(
            f"{reverse('consultations:payment_create')}?paid={self.object.appointment_id}"
        )


class ReviewCreateView(PatientRequiredMixin, CreateView):
    model = Review
    template_name = "consultations/review_form.html"
    fields = ["appointment", "doctor", "rating", "comment"]
    success_url = reverse_lazy("consultations:doctors")

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        _, patient_profile, _ = get_user_profiles(self.request.user)
        if patient_profile:
            appts = get_reviewable_appointments_for_patient(patient_profile)
            form.fields["appointment"].queryset = appts
            form.fields["doctor"].queryset = Doctor.objects.filter(
                appointments__in=appts
            ).distinct().select_related("user")
            if not self.request.POST:
                preferred_appt_id = self.request.GET.get("appointment")
                if preferred_appt_id:
                    try:
                        match = appts.filter(pk=int(preferred_appt_id)).first()
                        if match:
                            form.fields["appointment"].initial = match.pk
                            form.fields["doctor"].initial = match.doctor_id
                    except (TypeError, ValueError):
                        pass
        else:
            form.fields["appointment"].queryset = Appointment.objects.none()
            form.fields["doctor"].queryset = Doctor.objects.none()
        return form

    def form_valid(self, form):
        _, patient_profile, _ = get_user_profiles(self.request.user)
        appointment = form.instance.appointment
        if not patient_profile or appointment.patient_id != patient_profile.pk:
            messages.error(self.request, "You can only review your own appointments.")
            return redirect("consultations:dashboard")
        if not is_appointment_reviewable(appointment):
            messages.error(
                self.request,
                "You can only review an appointment after it is completed or paid.",
            )
            return redirect("consultations:add_review")
        if Review.objects.filter(appointment=appointment).exists():
            messages.error(self.request, "You have already reviewed this appointment.")
            return redirect("consultations:dashboard")
        form.instance.patient = patient_profile
        form.instance.doctor = appointment.doctor
        try:
            self.object = form.save()
        except IntegrityError:
            messages.error(self.request, "You have already reviewed this appointment.")
            return redirect("consultations:dashboard")
        messages.success(self.request, "Review submitted successfully.")
        return redirect(self.get_success_url())


class AnalyticsDashboardView(StaffRequiredMixin, TemplateView):
    template_name = "consultations/analytics.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["total_revenue"] = (
            Payment.objects.filter(status="completed").aggregate(
                total=Sum("amount")
            )["total"]
            or 0
        )
        context["appointments_by_status"] = Appointment.objects.values(
            "status"
        ).annotate(count=Count("id"))
        context["active_availabilities"] = Availability.objects.filter(
            is_active=True
        ).count()
        context["doctor_count"] = Doctor.objects.count()
        context["patient_count"] = Patient.objects.count()
        context["appointment_count"] = Appointment.objects.count()
        return context
