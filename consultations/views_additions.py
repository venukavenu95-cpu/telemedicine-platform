from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import IntegrityError, transaction
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.safestring import mark_safe
from django.views import View

from .forms_additions import DemoPaymentCheckoutForm, PatientProfileUpdateForm
from .models import Appointment, DemoPaymentDetail, Patient, Payment, Review
from .utils import get_user_profiles
from .utils_additions import (
    authorize_appointment_billing_access,
    authorize_patient_profile_access,
    build_demo_upi_qr_svg,
    build_receipt_text,
    format_dd_mm_yyyy,
    generate_demo_reference_id,
    get_appointment_fee,
    get_completed_payment_for_appointment,
    get_payment_summary_for_appointment,
    get_payment_summary_map,
    sanitize_demo_paid_detail,
)

# Demo / Simulation Mode - No Real Charge. Visible labels stay clean while backend records is_demo=True.
DEMO_METHOD_META = [
    ("gpay", "GPay", "Google Pay UPI"),
    ("phonepe", "PhonePe", "PhonePe UPI"),
    ("paytm", "Paytm", "Paytm Wallet / UPI"),
    ("upi_qr", "UPI ID / QR", "UPI ID or QR Code"),
    ("card", "Card", "Card Payment"),
    ("netbanking", "NetBanking", "Online Bank Selection"),
]


def _build_patient_profile_context(request, patient, form, can_edit, role):
    doctor_profile, _, _ = get_user_profiles(request.user)
    # Dual-role doctor-admin accounts see doctor-first own-appointment scoping inline.
    effective_role = "doctor" if (role == "admin" and doctor_profile is not None) else role
    appts_qs = Appointment.objects.filter(patient=patient).select_related(
        "doctor__user", "patient__user"
    )
    if effective_role == "doctor" and doctor_profile is not None:
        appts_qs = appts_qs.filter(doctor=doctor_profile)
    appointments = list(appts_qs.order_by("-appointment_date", "-appointment_time", "-id"))
    pay_map = get_payment_summary_map(appointments)
    appointment_rows = [
        {
            "appointment": appt,
            "date_display": format_dd_mm_yyyy(appt.appointment_date),
            "payment_summary": pay_map.get(appt.pk),
        }
        for appt in appointments
    ]
    full_name = patient.user.get_full_name().strip()
    return {
        "patient_obj": patient,
        "full_name_display": full_name or patient.user.username,
        "dob_display": format_dd_mm_yyyy(patient.date_of_birth),
        "form": form,
        "can_edit": can_edit,
        "viewer_role": effective_role,
        "appointment_rows": appointment_rows,
    }


def _initial_profile_form_data(patient):
    return {
        "full_name": patient.user.get_full_name().strip(),
        "phone": patient.phone,
        "address": patient.address,
        "emergency_contact": patient.emergency_contact,
    }


def _save_patient_profile(patient, form):
    first_name, last_name = form.split_full_name()
    with transaction.atomic():
        user = patient.user
        user.first_name = first_name
        user.last_name = last_name
        user.save(update_fields=["first_name", "last_name"])

        patient.phone = form.cleaned_data["phone"]
        patient.address = form.cleaned_data["address"]
        patient.emergency_contact = form.cleaned_data["emergency_contact"]
        patient.save(update_fields=["phone", "address", "emergency_contact", "updated_at"])


class PatientOwnProfileView(LoginRequiredMixin, View):
    template_name = "consultations/patient_profile.html"

    def _get_patient_or_forbidden(self, request):
        _, patient_profile, role = get_user_profiles(request.user)
        if role != "patient" or patient_profile is None:
            return None, role, HttpResponseForbidden(
                "This patient profile page is available to patient accounts only."
            )
        return patient_profile, role, None

    def get(self, request):
        patient, role, denied = self._get_patient_or_forbidden(request)
        if denied:
            return denied
        form = PatientProfileUpdateForm(initial=_initial_profile_form_data(patient))
        context = _build_patient_profile_context(request, patient, form, True, role)
        return render(request, self.template_name, context)

    def post(self, request):
        patient, role, denied = self._get_patient_or_forbidden(request)
        if denied:
            return denied
        form = PatientProfileUpdateForm(request.POST)
        if form.is_valid():
            _save_patient_profile(patient, form)
            messages.success(request, "Your profile has been updated successfully.")
            return redirect("consultations:patient_own_profile")
        context = _build_patient_profile_context(request, patient, form, True, role)
        return render(request, self.template_name, context, status=400)


class PatientProfileDetailView(LoginRequiredMixin, View):
    template_name = "consultations/patient_profile.html"

    def _authorize(self, request, patient_id):
        patient = get_object_or_404(Patient.objects.select_related("user"), pk=patient_id)
        allowed, can_edit, role, reason = authorize_patient_profile_access(request.user, patient)
        if not allowed:
            return patient, False, role, HttpResponseForbidden(reason)
        return patient, can_edit, role, None

    def get(self, request, patient_id):
        patient, can_edit, role, denied = self._authorize(request, patient_id)
        if denied:
            return denied
        form = (
            PatientProfileUpdateForm(initial=_initial_profile_form_data(patient))
            if can_edit
            else None
        )
        context = _build_patient_profile_context(request, patient, form, can_edit, role)
        return render(request, self.template_name, context)

    def post(self, request, patient_id):
        patient, can_edit, role, denied = self._authorize(request, patient_id)
        if denied:
            return denied
        if not can_edit:
            return HttpResponseForbidden(
                "Read-only access: only the patient can update this profile."
            )
        form = PatientProfileUpdateForm(request.POST)
        if form.is_valid():
            _save_patient_profile(patient, form)
            messages.success(request, "Your profile has been updated successfully.")
            return redirect("consultations:patient_profile_detail", patient_id=patient.pk)
        context = _build_patient_profile_context(request, patient, form, True, role)
        return render(request, self.template_name, context, status=400)


class DemoPaymentSelectView(LoginRequiredMixin, View):
    template_name = "consultations/demo_payment_select.html"

    def get(self, request):
        _, patient_profile, role = get_user_profiles(request.user)
        if role != "patient" or patient_profile is None:
            return HttpResponseForbidden(
                "Payment checkout is available to patient accounts only."
            )

        appointments = list(
            Appointment.objects.filter(patient=patient_profile)
            .select_related("doctor__user", "patient__user")
            .order_by("-appointment_date", "-appointment_time", "-id")
        )
        pay_map = get_payment_summary_map(appointments)
        reviewed_ids = set(
            Review.objects.filter(appointment__in=appointments).values_list(
                "appointment_id", flat=True
            )
        )

        unpaid_rows = []
        paid_rows = []
        for appt in appointments:
            summary = pay_map.get(appt.pk)
            row = {
                "appointment": appt,
                "date_display": format_dd_mm_yyyy(appt.appointment_date),
                "fee": get_appointment_fee(appt),
                "payment_summary": summary,
                "has_review": appt.pk in reviewed_ids,
            }
            if summary is not None:
                paid_rows.append(row)
            else:
                unpaid_rows.append(row)

        return render(
            request,
            self.template_name,
            {
                "unpaid_rows": unpaid_rows,
                "paid_rows": paid_rows,
                "patient_profile": patient_profile,
            },
        )


class DemoPaymentCheckoutView(LoginRequiredMixin, View):
    template_name = "consultations/demo_payment_checkout.html"

    def _get_authorized_appointment(self, request, appointment_id):
        _, patient_profile, role = get_user_profiles(request.user)
        appointment = get_object_or_404(
            Appointment.objects.select_related("doctor__user", "patient__user"),
            pk=appointment_id,
        )
        if role != "patient" or patient_profile is None or appointment.patient_id != patient_profile.pk:
            return None, None, HttpResponseForbidden(
                "Only the patient booked on this appointment can complete checkout."
            )
        return appointment, patient_profile, None

    def _render_checkout(self, request, appointment, form, status=200):
        qr_svg = mark_safe(
            build_demo_upi_qr_svg(f"telemed-demo-appt-{appointment.pk}-{appointment.doctor_id}")
        )
        selected_method = (
            form["method"].value() or form.initial.get("method") or "gpay"
        )
        context = {
            "appointment": appointment,
            "fee": get_appointment_fee(appointment),
            "appointment_date_display": format_dd_mm_yyyy(appointment.appointment_date),
            "form": form,
            "demo_methods": DEMO_METHOD_META,
            "selected_method": selected_method,
            "demo_qr_svg": qr_svg,
        }
        return render(request, self.template_name, context, status=status)

    def get(self, request, appointment_id):
        appointment, _, denied = self._get_authorized_appointment(request, appointment_id)
        if denied:
            return denied

        if get_completed_payment_for_appointment(appointment) is not None:
            messages.info(
                request,
                "This appointment is already marked as Paid / Received. Showing your receipt.",
            )
            return redirect("consultations:demo_payment_receipt", appointment_id=appointment.pk)

        form = DemoPaymentCheckoutForm(initial={"method": "gpay"})
        return self._render_checkout(request, appointment, form)

    def post(self, request, appointment_id):
        appointment, patient_profile, denied = self._get_authorized_appointment(
            request, appointment_id
        )
        if denied:
            return denied

        form = DemoPaymentCheckoutForm(request.POST)
        if not form.is_valid():
            return self._render_checkout(request, appointment, form, status=400)

        method = form.cleaned_data["method"]
        paid_detail = sanitize_demo_paid_detail(
            method,
            demo_upi_handle=form.cleaned_data.get("demo_upi_handle", ""),
            demo_bank=form.cleaned_data.get("demo_bank", ""),
        )
        already_paid = False
        created_ref = None

        with transaction.atomic():
            locked_appointment = (
                Appointment.objects.select_for_update()
                .select_related("doctor__user", "patient__user")
                .get(pk=appointment.pk)
            )
            if locked_appointment.patient_id != patient_profile.pk:
                return HttpResponseForbidden(
                    "Only the patient booked on this appointment can complete checkout."
                )

            if Payment.objects.filter(
                appointment=locked_appointment, status="completed"
            ).exists():
                already_paid = True
            else:
                amount = get_appointment_fee(locked_appointment)
                now = timezone.now()
                for _ in range(5):
                    ref_id = generate_demo_reference_id(method, locked_appointment.pk)
                    try:
                        with transaction.atomic():
                            payment = Payment.objects.create(
                                appointment=locked_appointment,
                                patient=patient_profile,
                                amount=amount,
                                payment_id=ref_id,
                                status="completed",
                                payment_date=now,
                            )
                            DemoPaymentDetail.objects.create(
                                payment=payment,
                                appointment=locked_appointment,
                                method=method,
                                reference_id=ref_id,
                                is_demo=True,
                                paid_detail=paid_detail,
                                verified_at=now,
                            )
                        created_ref = ref_id
                        break
                    except IntegrityError:
                        continue

                if created_ref is None:
                    raise RuntimeError("Unable to generate a unique demo payment reference ID.")

        if already_paid:
            messages.info(
                request,
                "This appointment is already marked as Paid / Received. Showing your receipt.",
            )
        else:
            # Demo / Simulation Mode - No Real Charge (persisted with DemoPaymentDetail.is_demo=True).
            messages.success(
                request,
                f"Payment completed. Reference: {created_ref}",
            )
        return redirect("consultations:demo_payment_receipt", appointment_id=appointment.pk)


class DemoPaymentReceiptView(LoginRequiredMixin, View):
    template_name = "consultations/demo_payment_receipt.html"

    def get(self, request, appointment_id):
        appointment = get_object_or_404(
            Appointment.objects.select_related("doctor__user", "patient__user"),
            pk=appointment_id,
        )
        allowed, role, is_owner_patient = authorize_appointment_billing_access(
            request.user, appointment
        )
        if not allowed:
            return HttpResponseForbidden(
                "You are not authorized to view this payment receipt."
            )

        summary = get_payment_summary_for_appointment(appointment)
        if summary is None:
            return render(
                request,
                self.template_name,
                {
                    "appointment": appointment,
                    "appointment_date_display": format_dd_mm_yyyy(appointment.appointment_date),
                    "summary": None,
                    "viewer_role": role,
                    "is_owner_patient": is_owner_patient,
                    "show_review_link": False,
                    "has_review": False,
                },
                status=404,
            )

        has_review = Review.objects.filter(appointment=appointment).exists()
        show_review_link = is_owner_patient and not has_review

        return render(
            request,
            self.template_name,
            {
                "appointment": appointment,
                "appointment_date_display": format_dd_mm_yyyy(appointment.appointment_date),
                "summary": summary,
                "viewer_role": role,
                "is_owner_patient": is_owner_patient,
                "has_review": has_review,
                "show_review_link": show_review_link,
                "receipt_txt_url": reverse(
                    "consultations:demo_payment_receipt_txt", args=[appointment.pk]
                ),
            },
        )


class DemoPaymentReceiptTxtView(LoginRequiredMixin, View):
    def get(self, request, appointment_id):
        appointment = get_object_or_404(
            Appointment.objects.select_related("doctor__user", "patient__user"),
            pk=appointment_id,
        )
        allowed, _, _ = authorize_appointment_billing_access(request.user, appointment)
        if not allowed:
            return HttpResponseForbidden(
                "You are not authorized to download this payment receipt."
            )

        summary = get_payment_summary_for_appointment(appointment)
        if summary is None:
            return HttpResponse(
                "No completed payment receipt found for this appointment.\n",
                status=404,
                content_type="text/plain; charset=utf-8",
            )

        content = build_receipt_text(appointment, summary)
        response = HttpResponse(content, content_type="text/plain; charset=utf-8")
        response["Content-Disposition"] = (
            f'attachment; filename="receipt-appointment-{appointment.pk}.txt"'
        )
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "no-store"
        return response


class DoctorRecordsView(LoginRequiredMixin, View):
    template_name = "consultations/doctor_records.html"

    def get(self, request):
        doctor_profile, _, role = get_user_profiles(request.user)
        if role not in ("doctor", "admin") or (role == "doctor" and doctor_profile is None):
            return HttpResponseForbidden(
                "Only doctors and administrators can access appointment billing records."
            )

        qs = Appointment.objects.select_related(
            "doctor__user", "patient__user"
        ).order_by("-appointment_date", "-appointment_time", "-id")
        # Dual-role doctor-admin accounts render doctor-first own records inline; cross-doctor view is in /admin/.
        effective_admin = role == "admin" and doctor_profile is None
        if not effective_admin:
            qs = qs.filter(doctor=doctor_profile)

        appointments = list(qs)
        pay_map = get_payment_summary_map(appointments)

        status_filter = request.GET.get("status", "all").strip().lower()
        if status_filter not in ("all", "paid", "pending"):
            status_filter = "all"

        all_rows = []
        paid_count = 0
        pending_count = 0
        total_received = Decimal("0.00")

        for appt in appointments:
            summary = pay_map.get(appt.pk)
            if summary is not None:
                paid_count += 1
                total_received += Decimal(summary["amount"])
            else:
                pending_count += 1
            all_rows.append(
                {
                    "appointment": appt,
                    "date_display": format_dd_mm_yyyy(appt.appointment_date),
                    "fee": get_appointment_fee(appt),
                    "payment_summary": summary,
                }
            )

        if status_filter == "paid":
            rows = [r for r in all_rows if r["payment_summary"] is not None]
        elif status_filter == "pending":
            rows = [r for r in all_rows if r["payment_summary"] is None]
        else:
            rows = all_rows

        return render(
            request,
            self.template_name,
            {
                "rows": rows,
                "is_admin": effective_admin,
                "doctor_profile": doctor_profile,
                "status_filter": status_filter,
                "total_count": len(all_rows),
                "paid_count": paid_count,
                "pending_count": pending_count,
                "total_received": total_received,
            },
        )
