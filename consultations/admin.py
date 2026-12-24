from django.contrib import admin

# Register your models here.
from .models import (
    Availability,
    Appointment,
    Doctor,
    HealthMetric,
    Message,
    Patient,
    Payment,
    Prescription,
    PrescriptionItem,
    Review,
)

admin.site.register([
    Doctor,
    Patient,
    Appointment,
    Prescription,
    PrescriptionItem,
    Message,
    HealthMetric,
    Payment,
    Review,
    Availability,
])

from .models import DemoPaymentDetail

admin.site.register(DemoPaymentDetail)