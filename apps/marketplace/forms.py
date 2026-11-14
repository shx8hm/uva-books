# =============================================================================
# AI Citation
# Description: Marketplace listing form with a searchable material selector.
#              Message validation now lives in apps.messaging.forms.MessageForm.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-08.
# Prompt Summary: "Phase 4/5: listing form with Material/Price/Condition/
#                  Description/Quantity; shared messaging form extraction."
# =============================================================================

from decimal import Decimal

from django import forms
from django.core.exceptions import ObjectDoesNotExist, ValidationError

from apps.catalog.models import Material
from apps.common.forms import BootstrapFormMixin
from .models import Listing


class MaterialChoiceField(forms.ModelChoiceField):
    """1. Label materials with their title/ISBN instead of Material.__str__."""

    def label_from_instance(self, material):
        try:
            return f"{material.book.title} (ISBN {material.book.isbn})"
        except ObjectDoesNotExist:
            return f"{material.get_type_display()} #{material.material_id}"


class ListingForm(BootstrapFormMixin, forms.ModelForm):
    """2. Seller-editable fields. Seller and listing date are set by the view."""

    material = MaterialChoiceField(
        queryset=Material.objects.select_related("book").order_by(
            "book__title", "material_id"
        ),
        required=True,
        label="Material",
        widget=forms.Select(
            attrs={"data-placeholder": "Search for a book or material"}
        ),
    )

    class Meta:
        model = Listing
        fields = [
            "material",
            "unit_price",
            "listing_condition",
            "description",
            "quantity",
        ]
        labels = {
            "unit_price": "Price",
            "listing_condition": "Condition",
            "description": "Description",
            "quantity": "Quantity",
        }
        widgets = {
            "unit_price": forms.NumberInput(
                attrs={"min": "0.01", "step": "0.01", "placeholder": "25.00"}
            ),
            "description": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Edition, highlights, notes, and pickup details.",
                }
            ),
            "quantity": forms.NumberInput(
                attrs={"min": "0", "step": "1", "placeholder": "1"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["material"].help_text = (
            "Choose an existing material. If yours is missing, request it via Admin."
        )
        self.fields["unit_price"].help_text = "Dollar amount greater than zero."
        self.fields["quantity"].help_text = "Use 0 when the item is sold out."
        # 2.1 Keep the HTML constraints aligned with the MySQL CHECK constraints.
        self.fields["unit_price"].widget.attrs["min"] = "0.01"
        self.fields["quantity"].widget.attrs["min"] = "0"

    def clean_unit_price(self):
        price = self.cleaned_data.get("unit_price")
        if price is None or price <= Decimal("0.00"):
            raise ValidationError("Price must be greater than zero.")
        return price

    def clean_quantity(self):
        quantity = self.cleaned_data.get("quantity")
        if quantity is None or quantity < 0:
            raise ValidationError("Quantity cannot be negative.")
        return quantity
