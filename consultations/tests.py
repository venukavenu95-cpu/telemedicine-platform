import datetime
from django.contrib.auth import get_user_model
from django.test import TestCase
from consultations.models import (
    Appointment,
    Doctor,
    HealthMetric,
    Message,
    Patient,
    Prescription,
    PrescriptionItem,
)


def build_instance(model_cls, **preferred):
    """Create a model instance by filling required fields with safe defaults."""
    data = dict(preferred)
    for field in model_cls._meta.fields:
        if field.primary_key or field.name in data or field.auto_created:
            continue
        if getattr(field, "auto_now", False) or getattr(field, "auto_now_add", False):
            continue
        if field.null or field.has_default():
            continue

        if getattr(field, "choices", None):
            data[field.name] = field.choices[0][0]
            continue

        internal = field.get_internal_type()
        if internal in ("CharField", "TextField", "EmailField", "SlugField"):
            sample = f"test_{field.name}"
            if field.max_length:
                sample = sample[: field.max_length]
            data[field.name] = sample
        elif internal in ("IntegerField", "PositiveIntegerField", "SmallIntegerField", "BigIntegerField"):
            data[field.name] = 1
        elif internal in ("FloatField", "DecimalField"):
            data[field.name] = 1.0
        elif internal == "BooleanField":
            data[field.name] = False
        elif internal == "DateField":
            data[field.name] = datetime.date(2026, 12, 19)
        elif internal == "DateTimeField":
            data[field.name] = datetime.datetime(2026, 12, 19, 10, 0, 0)
        elif internal == "TimeField":
            data[field.name] = datetime.time(10, 0, 0)
    return model_cls.objects.create(**data)


class TelemedicineCoreTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.patient_user = User.objects.create_user(
            username="patient1",
            password="TestPassword123!",
        )
        self.doctor_user = User.objects.create_user(
            username="elcot",
            password="TestPassword123!",
        )

        patient_kwargs = {}
        if any(f.name == "user" for f in Patient._meta.fields):
            patient_kwargs["user"] = self.patient_user
        self.patient = build_instance(Patient, **patient_kwargs)

        doctor_kwargs = {}
        if any(f.name == "user" for f in Doctor._meta.fields):
            doctor_kwargs["user"] = self.doctor_user
        self.doctor = build_instance(Doctor, **doctor_kwargs)

        appt_kwargs = {"patient": self.patient}
        if any(f.name == "doctor" for f in Appointment._meta.fields):
            appt_kwargs["doctor"] = self.doctor
        self.appointment = build_instance(Appointment, **appt_kwargs)

    def test_home_page_status(self):
        response = self.client.get("/")
        self.assertIn(response.status_code, (200, 302))

    def test_prescription_and_item_creation(self):
        rx_kwargs = {"appointment": self.appointment}
        if any(f.name == "patient" for f in Prescription._meta.fields):
            rx_kwargs["patient"] = self.patient
        if any(f.name == "doctor" for f in Prescription._meta.fields):
            rx_kwargs["doctor"] = self.doctor
        if any(f.name == "notes" for f in Prescription._meta.fields):
            rx_kwargs["notes"] = "Mild fever. Rest and fluids."
        prescription = build_instance(Prescription, **rx_kwargs)

        item = build_instance(
            PrescriptionItem,
            prescription=prescription,
            medicine_name="Paracetamol 500mg",
            dosage="1 tablet",
            frequency="Twice daily",
            duration="3 days",
        )
        self.assertEqual(item.medicine_name, "Paracetamol 500mg")

    def test_health_metric_creation(self):
        metric = build_instance(
            HealthMetric,
            patient=self.patient,
            blood_pressure_systolic=120,
            blood_pressure_diastolic=80,
            heart_rate=76,
            temperature=98.6,
        )
        self.assertEqual(metric.heart_rate, 76)

    def test_message_creation(self):
        msg_kwargs = {"appointment": self.appointment}
        for field_name in ("content", "message", "body", "text"):
            if any(f.name == field_name for f in Message._meta.fields):
                msg_kwargs[field_name] = "Hello Patient1"
                break

        for field_name, default_user, default_patient, default_doctor in (
            ("sender", self.doctor_user, self.patient, self.doctor),
            ("recipient", self.patient_user, self.patient, self.doctor),
            ("receiver", self.patient_user, self.patient, self.doctor),
        ):
            if any(f.name == field_name for f in Message._meta.fields):
                rel_field = Message._meta.get_field(field_name)
                if rel_field.related_model == Doctor:
                    msg_kwargs[field_name] = default_doctor
                elif rel_field.related_model == Patient:
                    msg_kwargs[field_name] = default_patient
                else:
                    msg_kwargs[field_name] = default_user

        msg = build_instance(Message, **msg_kwargs)
        self.assertIsNotNone(msg.pk)