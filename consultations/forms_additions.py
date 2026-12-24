import re

from django import forms

from .models import DemoPaymentDetail
from .utils_additions import DEMO_NETBANKING_BANKS

_PHONE_ALLOWED_RE = re.compile(r"^[0-9+\-() ]{6,15}$")
_LONG_DIGITS_RE = re.compile(r"\d{12,}")


class PatientProfileUpdateForm(forms.Form):
    full_name = forms.CharField(
        label="Full Name",
        max_length=250,
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Enter your full name",
                "autocomplete": "name",
            }
        ),
    )
    phone = forms.CharField(
        label="Phone Number",
        max_length=15,
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "e.g., 9876543210",
                "autocomplete": "tel",
            }
        ),
    )
    address = forms.CharField(
        label="Address",
        required=True,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Enter your residential address",
                "autocomplete": "street-address",
            }
        ),
    )
    emergency_contact = forms.CharField(
        label="Emergency Contact",
        max_length=15,
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "e.g., 9876543211",
            }
        ),
    )

    def clean_full_name(self):
        cleaned = " ".join((self.cleaned_data.get("full_name") or "").split())
        if not cleaned:
            raise forms.ValidationError("Full name is required.")
        parts = cleaned.split(" ", 1)
        first_name = parts[0]
        last_name = parts[1] if len(parts) > 1 else ""
        if len(first_name) > 150 or len(last_name) > 150:
            raise forms.ValidationError("Name parts must be 150 characters or fewer.")
        return cleaned

    def _validate_contact(self, field_name, label):
        value = " ".join((self.cleaned_data.get(field_name) or "").split())
        if not value:
            raise forms.ValidationError(f"{label} is required.")
        if len(value) > 15:
            raise forms.ValidationError(f"{label} must be 15 characters or fewer.")
        if not _PHONE_ALLOWED_RE.match(value):
            raise forms.ValidationError(
                f"Enter a valid {label.lower()} (6–15 characters: digits, +, -, spaces, or parentheses)."
            )
        return value

    def clean_phone(self):
        return self._validate_contact("phone", "Phone number")

    def clean_emergency_contact(self):
        return self._validate_contact("emergency_contact", "Emergency contact")

    def clean_address(self):
        value = (self.cleaned_data.get("address") or "").strip()
        if not value:
            raise forms.ValidationError("Address is required.")
        return value

    def split_full_name(self):
        cleaned = self.cleaned_data["full_name"]
        parts = cleaned.split(" ", 1)
        return parts[0], (parts[1] if len(parts) > 1 else "")


class DemoPaymentCheckoutForm(forms.Form):
    """
    Simulated payment checkout form.

    Intentionally excludes any manual Payment ID / Transaction ID field and any
    real card number, CVV, expiry, or UPI PIN fields.
    """

    method = forms.ChoiceField(
        label="Demo Payment Method",
        choices=DemoPaymentDetail.METHOD_CHOICES,
        initial="gpay",
        widget=forms.RadioSelect,
    )
    demo_upi_handle = forms.CharField(
        label="UPI ID (optional)",
        max_length=80,
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-control form-control-sm",
                "placeholder": "e.g., name@upi (optional)",
                "autocomplete": "off",
            }
        ),
    )
    demo_bank = forms.ChoiceField(
        label="Bank (for NetBanking)",
        choices=[("", "Select a bank (optional)")] + DEMO_NETBANKING_BANKS,
        required=False,
        widget=forms.Select(attrs={"class": "form-select form-select-sm"}),
    )

    def clean_demo_upi_handle(self):
        raw = (self.cleaned_data.get("demo_upi_handle") or "").strip()
        if not raw:
            return ""
        compact_digits = re.sub(r"[\s-]", "", raw)
        if _LONG_DIGITS_RE.search(compact_digits):
            raise forms.ValidationError(
                "Do not enter real card numbers or bank account numbers in Demo Mode."
            )
        if len(raw) > 80:
            raise forms.ValidationError("Demo handle must be 80 characters or fewer.")
        return raw
