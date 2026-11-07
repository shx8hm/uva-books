# =============================================================================
# AI Citation
# Description: AppConfig for the custom administration screens.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-06.
# Prompt Summary: "Phase 6: register the custom /manage/ admin application."
# =============================================================================

from django.apps import AppConfig


class AdminPanelConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.adminpanel"
    label = "adminpanel"
    verbose_name = "Administration"
