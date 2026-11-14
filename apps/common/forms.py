# =============================================================================
# AI Citation
# Description: BootstrapFormMixin applies the correct Bootstrap 5 widget class
#              to every field without repeating widget attrs in each form.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-06.
# Prompt Summary: "Phase 1/2: all forms must share Bootstrap styling and show
#                  inline validation errors under their inputs."
# =============================================================================

from django import forms


class BootstrapFormMixin:
    """1. Adds Bootstrap 5 classes to each widget exactly once.

    Templates render the widget and the inline errors; this mixin only handles
    presentation classes so form definitions stay focused on validation.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            widget = field.widget

            # 1.1 Checkboxes use the form-check component, selects use
            #     form-select, and everything else uses form-control.
            if isinstance(widget, forms.CheckboxInput):
                css_class = "form-check-input"
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                css_class = "form-select"
            else:
                css_class = "form-control"

            classes = widget.attrs.get("class", "").split()
            if css_class not in classes:
                classes.append(css_class)
            widget.attrs["class"] = " ".join(classes).strip()
