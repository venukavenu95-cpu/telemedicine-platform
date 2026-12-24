from .models import Message
from .utils import get_user_profiles


def role_context(request):
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {
            "nav_role": "guest",
            "nav_doctor_profile": None,
            "nav_patient_profile": None,
            "nav_unread_count": 0,
        }

    doctor_profile, patient_profile, role = get_user_profiles(user)
    unread_count = Message.objects.filter(receiver=user, is_read=False).count()

    return {
        "nav_role": role,
        "nav_doctor_profile": doctor_profile,
        "nav_patient_profile": patient_profile,
        "nav_unread_count": unread_count,
    }
