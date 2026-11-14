# =============================================================================
# AI Citation
# Description: Shared validation for messaging content. Used by the conversation
#              AJAX endpoint and the listing-detail Message Seller modal.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-08.
# Prompt Summary: "Phase 5: enforce non-blank, 1000-character messages in one
#                  shared form for both messaging entry points."
# =============================================================================

from django import forms

from apps.common.forms import BootstrapFormMixin


class MessageForm(BootstrapFormMixin, forms.Form):
    """1. The Message.content column is TEXT; the product limit is 1,000 chars.

    The browser textarea also carries maxlength="1000"; this server-side form is
    the authority for blank/whitespace and over-limit submissions.
    """

    content = forms.CharField(
        required=True,
        max_length=1000,
        strip=True,
        label="Message",
        widget=forms.Textarea(
            attrs={
                "rows": 4,
                "maxlength": "1000",
                "placeholder": "Write a message...",
            }
        ),
        error_messages={
            "required": "Write a message before sending.",
            "max_length": "Messages cannot exceed 1,000 characters.",
        },
    )
