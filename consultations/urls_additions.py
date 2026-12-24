from django.urls import path

from .views_additions import (
    DemoPaymentCheckoutView,
    DemoPaymentReceiptTxtView,
    DemoPaymentReceiptView,
    DemoPaymentSelectView,
    DoctorRecordsView,
    PatientOwnProfileView,
    PatientProfileDetailView,
)

additive_urlpatterns = [
    path("patient/profile/", PatientOwnProfileView.as_view(), name="patient_own_profile"),
    path(
        "patients/<int:patient_id>/profile/",
        PatientProfileDetailView.as_view(),
        name="patient_profile_detail",
    ),
    path("demo-pay/", DemoPaymentSelectView.as_view(), name="demo_payment_select"),
    path(
        "appointments/<int:appointment_id>/demo-pay/",
        DemoPaymentCheckoutView.as_view(),
        name="demo_payment_checkout",
    ),
    path(
        "appointments/<int:appointment_id>/demo-pay/receipt/",
        DemoPaymentReceiptView.as_view(),
        name="demo_payment_receipt",
    ),
    path(
        "appointments/<int:appointment_id>/demo-pay/receipt.txt",
        DemoPaymentReceiptTxtView.as_view(),
        name="demo_payment_receipt_txt",
    ),
    path("doctor/records/", DoctorRecordsView.as_view(), name="doctor_records"),
]
