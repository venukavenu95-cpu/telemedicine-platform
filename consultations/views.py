import json

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Avg, Count, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST
from django.views.generic import (
    CreateView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
    View,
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


class HomeView(TemplateView):
    template_name = "consultations/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["doctors"] = Doctor.objects.filter(is_available=True)[:6]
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

        doctor_profile = Doctor.objects.filter(user=user).first()
        patient_profile = Patient.objects.filter(user=user).first()

        context["doctor_profile"] = doctor_profile
        context["patient_profile"] = patient_profile

        if doctor_profile:
            context["appointments"] = Appointment.objects.filter(
                doctor=doctor_profile
            ).select_related("patient__user")
            context["prescriptions"] = Prescription.objects.filter(
                doctor=doctor_profile
            )
        elif patient_profile:
            context["appointments"] = Appointment.objects.filter(
                patient=patient_profile
            ).select_related("doctor__user")
            context["prescriptions"] = Prescription.objects.filter(
                patient=patient_profile
            )
            context["health_metrics"] = HealthMetric.objects.filter(
                patient=patient_profile
            )[:10]
        else:
            context["appointments"] = Appointment.objects.none()
            context["prescriptions"] = Prescription.objects.none()
            context["health_metrics"] = HealthMetric.objects.none()

        context["unread_messages"] = Message.objects.filter(
            receiver=user, is_read=False
        ).count()
        return context


class AppointmentCreateView(LoginRequiredMixin, CreateView):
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
        patient = Patient.objects.filter(user=self.request.user).first()
        if not patient:
            messages.error(
                self.request,
                "Please complete your Patient profile in Admin before booking.",
            )
            return redirect("consultations:dashboard")
        form.instance.patient = patient
        messages.success(self.request, "Appointment scheduled successfully.")
        return super().form_valid(form)


class AppointmentUpdateView(LoginRequiredMixin, UpdateView):
    model = Appointment
    template_name = "consultations/appointment_update.html"
    fields = ["status", "diagnosis", "notes", "meeting_link"]
    success_url = reverse_lazy("consultations:dashboard")


class VideoCallView(LoginRequiredMixin, DetailView):
    model = Appointment
    template_name = "consultations/video_call.html"
    context_object_name = "appointment"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["chat_messages"] = Message.objects.filter(
            appointment=self.object
        ).select_related("sender", "receiver")
        return context


@method_decorator(require_POST, name="dispatch")
class VideoCallChatView(LoginRequiredMixin, View):
    def post(self, request, pk):
        appointment = get_object_or_404(Appointment, pk=pk)
        data = json.loads(request.body.decode("utf-8"))
        content = (data.get("content") or "").strip()
        if not content:
            return JsonResponse({"error": "Message cannot be empty"}, status=400)

        sender = request.user
        if sender == appointment.doctor.user:
            receiver = appointment.patient.user
        elif sender == appointment.patient.user:
            receiver = appointment.doctor.user
        else:
            receiver = appointment.doctor.user

        msg = Message.objects.create(
            sender=sender,
            receiver=receiver,
            appointment=appointment,
            content=content,
        )
        return JsonResponse(
            {
                "id": msg.pk,
                "sender": sender.get_full_name() or sender.username,
                "content": msg.content,
                "created_at": msg.created_at.strftime("%H:%M"),
            }
        )


class PrescriptionDetailView(LoginRequiredMixin, DetailView):
    model = Prescription
    template_name = "consultations/prescription_detail.html"
    context_object_name = "prescription"


class HealthMetricCreateView(LoginRequiredMixin, CreateView):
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
        patient = Patient.objects.filter(user=self.request.user).first()
        if not patient:
            messages.error(
                self.request,
                "Please complete your Patient profile before logging health metrics.",
            )
            return redirect("consultations:dashboard")
        form.instance.patient = patient
        messages.success(self.request, "Health metric recorded.")
        return super().form_valid(form)


class MessageInboxView(LoginRequiredMixin, ListView):
    model = Message
    template_name = "consultations/messages.html"
    context_object_name = "messages_list"

    def get_queryset(self):
        user = self.request.user
        return Message.objects.filter(sender=user) | Message.objects.filter(
            receiver=user
        )


class MessageCreateView(LoginRequiredMixin, CreateView):
    model = Message
    template_name = "consultations/message_form.html"
    fields = ["receiver", "appointment", "content"]
    success_url = reverse_lazy("consultations:messages")

    def form_valid(self, form):
        form.instance.sender = self.request.user
        return super().form_valid(form)


class MarkMessageReadView(LoginRequiredMixin, View):
    def post(self, request, pk):
        msg = get_object_or_404(Message, pk=pk, receiver=request.user)
        msg.is_read = True
        msg.read_at = timezone.now()
        msg.save(update_fields=["is_read", "read_at"])
        return redirect("consultations:messages")


class PaymentCreateView(LoginRequiredMixin, CreateView):
    model = Payment
    template_name = "consultations/payment_form.html"
    fields = ["appointment", "amount", "payment_id"]
    success_url = reverse_lazy("consultations:dashboard")

    def form_valid(self, form):
        patient = Patient.objects.filter(user=self.request.user).first()
        if not patient:
            messages.error(self.request, "Patient profile required for payment.")
            return redirect("consultations:dashboard")
        form.instance.patient = patient
        form.instance.status = "completed"
        form.instance.payment_date = timezone.now()
        return super().form_valid(form)


class ReviewCreateView(LoginRequiredMixin, CreateView):
    model = Review
    template_name = "consultations/review_form.html"
    fields = ["appointment", "doctor", "rating", "comment"]
    success_url = reverse_lazy("consultations:doctors")

    def form_valid(self, form):
        patient = Patient.objects.filter(user=self.request.user).first()
        if not patient:
            messages.error(self.request, "Patient profile required to submit a review.")
            return redirect("consultations:doctors")
        form.instance.patient = patient
        return super().form_valid(form)


class AnalyticsDashboardView(LoginRequiredMixin, TemplateView):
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
        return context