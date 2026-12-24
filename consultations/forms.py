from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Q
from django.forms import inlineformset_factory

from .models import Appointment, Doctor, Message, Patient, Prescription, PrescriptionItem, Review
from .utils import format_user_display, get_user_profiles, sanitize_http_url


class StyledAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"class": "form-control", "placeholder": "Enter your username", "autofocus": True}
        )
        self.fields["password"].widget.attrs.update(
            {"class": "form-control", "placeholder": "Enter your password"}
        )


class PatientRegistrationForm(UserCreationForm):
    GENDER_CHOICES = [
        ("", "Select gender"),
        ("Male", "Male"),
        ("Female", "Female"),
        ("Other", "Other"),
    ]
    BLOOD_GROUP_CHOICES = [
        ("", "Optional"),
        ("A+", "A+"),
        ("A-", "A-"),
        ("B+", "B+"),
        ("B-", "B-"),
        ("AB+", "AB+"),
        ("AB-", "AB-"),
        ("O+", "O+"),
        ("O-", "O-"),
    ]

    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(required=True)

    date_of_birth = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    gender = forms.ChoiceField(choices=GENDER_CHOICES)
    blood_group = forms.ChoiceField(choices=BLOOD_GROUP_CHOICES, required=False)
    phone = forms.CharField(max_length=15)
    emergency_contact = forms.CharField(max_length=15)
    address = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}))
    medical_history = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
    )

    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "password1",
            "password2",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.setdefault("class", "form-select")
            else:
                field.widget.attrs.setdefault("class", "form-control")

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data.get("last_name", "").strip()
        user.email = self.cleaned_data["email"].strip()
        user.is_staff = False
        user.is_superuser = False
        user.is_active = True

        if commit:
            user.save()
            Patient.objects.create(
                user=user,
                date_of_birth=self.cleaned_data["date_of_birth"],
                gender=self.cleaned_data["gender"],
                blood_group=self.cleaned_data.get("blood_group", ""),
                address=self.cleaned_data["address"].strip(),
                phone=self.cleaned_data["phone"].strip(),
                emergency_contact=self.cleaned_data["emergency_contact"].strip(),
                medical_history=self.cleaned_data.get("medical_history", "").strip(),
            )
        return user


class UserChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        doctor = getattr(obj, "doctor_profile", None)
        if doctor is not None:
            return f"{doctor} ({doctor.specialization})"
        return format_user_display(obj)


class AppointmentChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return (
            f"#{obj.pk} · {obj.appointment_date} {obj.appointment_time.strftime('%H:%M')} · "
            f"{obj.doctor} / {obj.patient} ({obj.get_status_display()})"
        )


class MessageCreateForm(forms.ModelForm):
    receiver = UserChoiceField(
        queryset=User.objects.none(),
        empty_label="Select recipient",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    appointment = AppointmentChoiceField(
        queryset=Appointment.objects.none(),
        required=False,
        empty_label="None (general message)",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = Message
        fields = ["receiver", "appointment", "content"]
        widgets = {
            "content": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Write your message here...",
                }
            ),
        }

    def __init__(self, *args, user=None, preferred_receiver_id=None, preferred_appointment_id=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.sender = user
        self.doctor_profile, self.patient_profile, self.role = get_user_profiles(user)
        self.appointment_receiver_map = {}

        if self.role == "patient" and self.patient_profile:
            appts = (
                Appointment.objects.filter(patient=self.patient_profile)
                .select_related("doctor__user", "patient__user")
                .order_by("-appointment_date", "-appointment_time")
            )
            self.fields["appointment"].queryset = appts
            self.fields["receiver"].label = "Doctor"

            receivers = (
                User.objects.filter(doctor_profile__isnull=False, is_active=True)
                .select_related("doctor_profile")
                .distinct()
                .order_by("first_name", "last_name", "username")
            )
            self.fields["receiver"].queryset = receivers
            for appt in appts:
                self.appointment_receiver_map[str(appt.pk)] = appt.doctor.user_id

            if not self.is_bound:
                default_appt = self._pick_appointment(appts, preferred_appointment_id)
                default_receiver = self._pick_receiver(
                    receivers,
                    preferred_receiver_id,
                    default_appt.doctor.user_id if default_appt else None,
                )
                if default_appt:
                    self.fields["appointment"].initial = default_appt.pk
                if default_receiver:
                    self.fields["receiver"].initial = default_receiver.pk

        elif self.role == "doctor" and self.doctor_profile:
            appts = (
                Appointment.objects.filter(doctor=self.doctor_profile)
                .select_related("patient__user", "doctor__user")
                .order_by("-appointment_date", "-appointment_time")
            )
            self.fields["appointment"].queryset = appts
            self.fields["receiver"].label = "Patient"

            receivers = (
                User.objects.filter(
                    Q(patient_profile__appointments__doctor=self.doctor_profile)
                    | Q(sent_messages__receiver=user, patient_profile__isnull=False),
                    patient_profile__isnull=False,
                    is_active=True,
                )
                .select_related("patient_profile")
                .distinct()
                .order_by("first_name", "last_name", "username")
            )
            self.fields["receiver"].queryset = receivers
            for appt in appts:
                self.appointment_receiver_map[str(appt.pk)] = appt.patient.user_id

            if not self.is_bound:
                default_appt = self._pick_appointment(appts, preferred_appointment_id)
                default_receiver = self._pick_receiver(
                    receivers,
                    preferred_receiver_id,
                    default_appt.patient.user_id if default_appt else None,
                )
                if default_appt:
                    self.fields["appointment"].initial = default_appt.pk
                if default_receiver:
                    self.fields["receiver"].initial = default_receiver.pk

        else:
            appts = Appointment.objects.select_related("doctor__user", "patient__user").order_by(
                "-appointment_date", "-appointment_time"
            )
            self.fields["appointment"].queryset = appts
            receivers = (
                User.objects.filter(is_active=True)
                .exclude(pk=user.pk)
                .select_related("doctor_profile", "patient_profile")
                .order_by("username")
            )
            self.fields["receiver"].queryset = receivers
            for appt in appts:
                self.appointment_receiver_map[str(appt.pk)] = appt.doctor.user_id

            if not self.is_bound:
                default_appt = self._pick_appointment(appts, preferred_appointment_id)
                default_receiver = self._pick_receiver(
                    receivers,
                    preferred_receiver_id,
                    None,
                )
                if default_appt:
                    self.fields["appointment"].initial = default_appt.pk
                if default_receiver:
                    self.fields["receiver"].initial = default_receiver.pk

    def _pick_appointment(self, qs, preferred_id):
        if preferred_id:
            try:
                match = qs.filter(pk=int(preferred_id)).first()
                if match:
                    return match
            except (TypeError, ValueError):
                pass
        return qs.first()

    def _pick_receiver(self, qs, preferred_id, fallback_id):
        for candidate_id in (preferred_id, fallback_id):
            if candidate_id:
                try:
                    match = qs.filter(pk=int(candidate_id)).first()
                    if match:
                        return match
                except (TypeError, ValueError):
                    pass
        return qs.first()

    def clean(self):
        cleaned_data = super().clean()
        receiver = cleaned_data.get("receiver")
        appointment = cleaned_data.get("appointment")

        if receiver == self.sender:
            raise forms.ValidationError("You cannot send a message to yourself.")

        if self.role == "patient" and self.patient_profile:
            if appointment and appointment.patient_id != self.patient_profile.pk:
                raise forms.ValidationError("You can only reference your own appointments.")
            if appointment:
                cleaned_data["receiver"] = appointment.doctor.user
                receiver = cleaned_data["receiver"]
            if receiver and not Doctor.objects.filter(user=receiver).exists():
                raise forms.ValidationError("Patients can only send messages to doctors.")

        elif self.role == "doctor" and self.doctor_profile:
            if appointment and appointment.doctor_id != self.doctor_profile.pk:
                raise forms.ValidationError("You can only reference appointments assigned to you.")
            if appointment:
                cleaned_data["receiver"] = appointment.patient.user
                receiver = cleaned_data["receiver"]
            if receiver and not Patient.objects.filter(user=receiver).exists():
                raise forms.ValidationError("Doctors can only send messages to their patients.")

        return cleaned_data


class AppointmentMeetingLinkForm(forms.ModelForm):
    meeting_link = forms.URLField(
        required=False,
        label="Google Meet Link",
        assume_scheme="https",
        widget=forms.URLInput(
            attrs={
                "class": "form-control",
                "placeholder": "https://meet.google.com/abc-defg-hij",
                "autocomplete": "off",
            }
        ),
    )

    class Meta:
        model = Appointment
        fields = ["meeting_link"]

    def clean_meeting_link(self):
        raw_value = (self.cleaned_data.get("meeting_link") or "").strip()
        if not raw_value:
            return None
        safe_url = sanitize_http_url(raw_value)
        if not safe_url:
            raise forms.ValidationError("Enter a valid http:// or https:// meeting URL.")
        return safe_url


class PrescriptionForm(forms.ModelForm):
    appointment = AppointmentChoiceField(
        queryset=Appointment.objects.none(),
        empty_label="Select appointment",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = Prescription
        fields = ["appointment", "notes"]
        widgets = {
            "notes": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Clinical notes or follow-up instructions...",
                }
            ),
        }

    def __init__(self, *args, user=None, preferred_appointment_id=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.doctor_profile, _, self.role = get_user_profiles(user)

        # Dual-role doctor-admin accounts scope inline dropdown to their own appointments (full cross-doctor view via /admin/).
        if self.role == "admin" and self.doctor_profile is None:
            qs = Appointment.objects.select_related("doctor__user", "patient__user").order_by(
                "-appointment_date", "-appointment_time", "-id"
            )
        elif self.doctor_profile and self.role in ("doctor", "admin"):
            qs = (
                Appointment.objects.filter(doctor=self.doctor_profile)
                .select_related("doctor__user", "patient__user")
                .order_by("-appointment_date", "-appointment_time", "-id")
            )
        else:
            qs = Appointment.objects.none()

        self.fields["appointment"].queryset = qs

        if self.instance and self.instance.pk:
            # Keep the prescription bound to its original appointment during edits.
            self.fields["appointment"].queryset = Appointment.objects.filter(
                pk=self.instance.appointment_id
            ).select_related("doctor__user", "patient__user")
            self.fields["appointment"].disabled = True
        elif not self.is_bound and preferred_appointment_id:
            try:
                match = qs.filter(pk=int(preferred_appointment_id)).first()
                if match:
                    self.fields["appointment"].initial = match.pk
            except (TypeError, ValueError):
                pass

    def clean_appointment(self):
        appointment = self.cleaned_data.get("appointment")
        if self.instance and self.instance.pk:
            return self.instance.appointment
        if appointment is None:
            raise forms.ValidationError("Please select an appointment.")
        if self.role == "admin":
            return appointment
        if self.role == "doctor" and self.doctor_profile and appointment.doctor_id == self.doctor_profile.pk:
            return appointment
        raise forms.ValidationError("You can only prescribe for your assigned appointments.")


class PrescriptionItemForm(forms.ModelForm):
    class Meta:
        model = PrescriptionItem
        fields = ["medicine_name", "dosage", "frequency", "duration", "instructions"]
        widgets = {
            "medicine_name": forms.TextInput(
                attrs={"class": "form-control form-control-sm", "placeholder": "e.g., Paracetamol"}
            ),
            "dosage": forms.TextInput(
                attrs={"class": "form-control form-control-sm", "placeholder": "e.g., 500 mg"}
            ),
            "frequency": forms.TextInput(
                attrs={"class": "form-control form-control-sm", "placeholder": "e.g., Twice daily"}
            ),
            "duration": forms.TextInput(
                attrs={"class": "form-control form-control-sm", "placeholder": "e.g., 5 days"}
            ),
            "instructions": forms.Textarea(
                attrs={
                    "class": "form-control form-control-sm",
                    "rows": 1,
                    "placeholder": "e.g., After food (optional)",
                }
            ),
        }


PrescriptionItemFormSet = inlineformset_factory(
    Prescription,
    PrescriptionItem,
    form=PrescriptionItemForm,
    extra=1,
    can_delete=True,
)


class PatientReviewForm(forms.ModelForm):
    rating = forms.TypedChoiceField(
        choices=[(i, str(i)) for i in range(1, 6)],
        coerce=int,
        widget=forms.RadioSelect(attrs={"required": True}),
    )
    comment = forms.CharField(
        required=False,
        max_length=500,
        widget=forms.Textarea(
            attrs={
                "class": "form-control form-control-sm",
                "rows": 2,
                "placeholder": "Share a short comment about your consultation (optional)...",
            }
        ),
    )

    class Meta:
        model = Review
        fields = ["rating", "comment"]
