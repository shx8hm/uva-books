# =============================================================================
# AI Citation
# Description: User-facing form for requesting a material that is not yet in the
#              catalog (the approved CatalogRequest table).
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-07.
# Prompt Summary: "CatalogRequest user workflow: let users submit a new material
#                  or course request with validated title, optional ISBN and note."
# =============================================================================

import re

from django import forms
from django.core.exceptions import ValidationError

from apps.common.forms import BootstrapFormMixin
from .models import CatalogRequest

ISBN_PATTERN = re.compile(r"^\d{13}$")


class CatalogRequestForm(BootstrapFormMixin, forms.ModelForm):
    """1. Only the fields a requester can know; review fields are admin-only."""

    class Meta:
        model = CatalogRequest
        fields = ["title", "isbn", "note"]
        labels = {
            "title": "Material or course title",
            "isbn": "ISBN (optional)",
            "note": "Additional details",
        }
        widgets = {
            "title": forms.TextInput(
                attrs={"placeholder": "e.g. Introduction to Algorithms, 4th edition"}
            ),
            "isbn": forms.TextInput(
                attrs={"placeholder": "9780262046305", "inputmode": "numeric"}
            ),
            "note": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Include the course code (for example CS 4750), edition, or author.",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["title"].help_text = "Use the title your instructor lists on the syllabus."
        self.fields["isbn"].help_text = "13 digits, if you have the book in hand."
        self.fields["note"].help_text = "Course code, edition, author, or anything else an admin should know."

    def clean_title(self):
        return (self.cleaned_data.get("title") or "").strip()

    def clean_isbn(self):
        # 2. The legacy Book.isbn column is CHAR(13); keep requests compatible
        #    with it so an approved request can be copied into a Book row later.
        value = (self.cleaned_data.get("isbn") or "").strip()
        if value and not ISBN_PATTERN.match(value):
            raise ValidationError("ISBN must be exactly 13 digits, or leave it blank.")
        return value or None

    def clean_note(self):
        value = (self.cleaned_data.get("note") or "").strip()
        return value or None
