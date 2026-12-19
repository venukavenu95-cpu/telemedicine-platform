from django.urls import path

from .views import (
    AnalyticsDashboardView,
    AppointmentCreateView,
    AppointmentUpdateView,
    DashboardView,
    DoctorDetailView,
    DoctorListView,
    HealthMetricCreateView,
    HomeView,
    MarkMessageReadView,
    MessageCreateView,
    MessageInboxView,
    PaymentCreateView,
    PrescriptionDetailView,
    ReviewCreateView,
    VideoCallChatView,
    VideoCallView,
)

app_name = "consultations"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("doctors/", DoctorListView.as_view(), name="doctors"),
    path("doctors/<int:pk>/", DoctorDetailView.as_view(), name="doctor_detail"),
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("appointments/book/", AppointmentCreateView.as_view(), name="book_appointment"),
    path(
        "appointments/<int:pk>/update/",
        AppointmentUpdateView.as_view(),
        name="update_appointment",
    ),
    path("appointments/<int:pk>/video/", VideoCallView.as_view(), name="video_call"),
    path(
        "prescriptions/<int:pk>/",
        PrescriptionDetailView.as_view(),
        name="prescription_detail",
    ),
    path(
        "health-metrics/add/",
        HealthMetricCreateView.as_view(),
        name="add_health_metric",
    ),
    path("messages/", MessageInboxView.as_view(), name="messages"),
    path("messages/send/", MessageCreateView.as_view(), name="send_message"),
    path(
        "messages/<int:pk>/read/",
        MarkMessageReadView.as_view(),
        name="mark_message_read",
    ),
    path("payments/new/", PaymentCreateView.as_view(), name="payment_create"),
    path("reviews/add/", ReviewCreateView.as_view(), name="add_review"),
    path("analytics/", AnalyticsDashboardView.as_view(), name="analytics"),
    path(
        "appointments/<int:pk>/video/chat/",
        VideoCallChatView.as_view(),
        name="video_call_chat",
    ),
]