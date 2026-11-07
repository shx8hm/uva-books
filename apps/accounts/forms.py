# =============================================================================
# AI Citation
# Description: Account settings forms: editable profile fields, the user's
#              address, and the typed DELETE confirmation for account removal.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-06.
# Prompt Summary: "Phase 2: profile ModelForm excluding username/email, inline
#                  address validation, and a delete form that requires DELETE."
# =============================================================================

import re

from allauth.account.forms import LoginForm as AllauthLoginForm
from django import forms
from django.core.exceptions import ValidationError

from apps.common.forms import BootstrapFormMixin
from .models import Address, User

# 1. Legacy columns are narrow (phone VARCHAR(15), zip VARCHAR(10)); validate
#    formats that fit those widths instead of letting MySQL truncate input.
PHONE_PATTERN = re.compile(r"^[0-9+()\-.\s]{7,15}$")
ZIP_PATTERN = re.compile(r"^\d{5}(-\d{4})?$")


class ProfileForm(BootstrapFormMixin, forms.ModelForm):
    """2. Editable identity fields. Username and email are deliberately absent."""

    class Meta:
        model = User
        fields = ["first_name", "last_name", "phone_number"]
        labels = {
            "first_name": "First name",
            "last_name": "Last name",
            "phone_number": "Phone number",
        }
        widgets = {
            "first_name": forms.TextInput(
                attrs={"placeholder": "Alex", "autocomplete": "given-name"}
            ),
            "last_name": forms.TextInput(
                attrs={"placeholder": "Morgan", "autocomplete": "family-name"}
            ),
            "phone_number": forms.TextInput(
                attrs={
                    "placeholder": "434-555-0123",
                    "autocomplete": "tel",
                    "inputmode": "tel",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["phone_number"].help_text = (
            "Digits, spaces, dashes, parentheses and an optional leading +."
        )

    def clean_phone_number(self):
        value = (self.cleaned_data.get("phone_number") or "").strip()
        digits = re.sub(r"\D", "", value)
        # 2.1 The legacy column is VARCHAR(15); require a plausible number and
        #     reject strings made only of separators.
        if not PHONE_PATTERN.match(value) or not (7 <= len(digits) <= 15):
            raise ValidationError(
                "Enter a phone number with 7 to 15 digits, using spaces, dashes "
                "or parentheses as separators."
            )
        return value


class AddressForm(BootstrapFormMixin, forms.ModelForm):
    """3. Address rows are shared when users come from the OAuth placeholder."""

    class Meta:
        model = Address
        fields = [
            "address_line_1",
            "address_line_2",
            "city",
            "state",
            "zip",
            "country",
        ]
        labels = {
            "address_line_1": "Street address",
            "address_line_2": "Apartment, suite, etc.",
            "city": "City",
            "state": "State",
            "zip": "ZIP code",
            "country": "Country",
        }
        widgets = {
            "address_line_1": forms.TextInput(
                attrs={"placeholder": "1600 University Ave", "autocomplete": "address-line1"}
            ),
            "address_line_2": forms.TextInput(
                attrs={"placeholder": "Apt 4B (optional)", "autocomplete": "address-line2"}
            ),
            "city": forms.TextInput(
                attrs={"placeholder": "Charlottesville", "autocomplete": "address-level2"}
            ),
            "state": forms.TextInput(
                attrs={"placeholder": "VA", "autocomplete": "address-level1", "maxlength": "2"}
            ),
            "zip": forms.TextInput(
                attrs={"placeholder": "22904", "autocomplete": "postal-code", "inputmode": "numeric"}
            ),
            "country": forms.TextInput(
                attrs={"placeholder": "USA", "autocomplete": "country", "maxlength": "3"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["state"].help_text = "Two-letter code, for example VA."
        self.fields["country"].help_text = "Three-letter code, for example USA."
        self.fields["zip"].help_text = "Five digits, optionally followed by a four-digit extension."

    def clean_state(self):
        # 3.1 The column is CHAR(2); normalize casing and require both letters.
        value = (self.cleaned_data.get("state") or "").strip().upper()
        if len(value) != 2 or not value.isalpha():
            raise ValidationError("Use the two-letter state code, for example VA.")
        return value

    def clean_country(self):
        value = (self.cleaned_data.get("country") or "").strip().upper()
        if len(value) != 3 or not value.isalpha():
            raise ValidationError("Use the three-letter country code, for example USA.")
        return value

    def clean_zip(self):
        value = (self.cleaned_data.get("zip") or "").strip()
        if not ZIP_PATTERN.match(value):
            raise ValidationError("Enter a ZIP code such as 22904 or 22904-1234.")
        return value


class LoginForm(BootstrapFormMixin, AllauthLoginForm):
    """4. allauth's login form with Bootstrap widgets and familiar placeholders."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 4.1 allauth sets the semantic autocomplete values; keep them and add
        #     the visible placeholders required by the IAM mockup.
        self.fields["login"].widget.attrs.update(
            {"placeholder": "Username", "autocomplete": "username"}
        )
        self.fields["password"].widget.attrs.update(
            {"placeholder": "Password", "autocomplete": "current-password"}
        )


class DeleteAccountForm(forms.Form):
    """5. The destructive action is guarded by an exact, server-side check."""

    confirm = forms.CharField(
        label="Type DELETE to confirm",
        max_length=6,
        strip=False,
        widget=forms.TextInput(
            attrs={
                "placeholder": "DELETE",
                "autocomplete": "off",
                "autocapitalize": "characters",
                "spellcheck": "false",
                "class": "form-control",
            }
        ),
    )

    def clean_confirm(self):
        value = self.cleaned_data.get("confirm")
        if value != "DELETE":
            raise ValidationError('Type DELETE exactly (all capitals) to confirm.')
        return value
