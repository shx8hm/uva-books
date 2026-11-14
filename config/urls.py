# =============================================================================
# AI Citation
# Description: Root URL configuration. Account settings live at /profile/,
#              allauth at /accounts/, custom administration at /manage/.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-06.
# Prompt Summary: "Phase 1/2/6: wire the centralized app shell to account
#                  settings, Google OAuth and the custom admin routes."
# =============================================================================

"""
MASTER (uppermost) URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),

    # 1. Our account routes are mounted at the root so the public contract is
    #    /profile/ (not /accounts/profile/). allauth keeps its own namespace.
    path('', include('apps.accounts.urls')),

    # 2. allauth URLs: /accounts/login/, /accounts/logout/, Google callback, ...
    path('accounts/', include('allauth.urls')),

    # 3. Custom administration screens, separate from django.contrib.admin.
    path('manage/', include('apps.adminpanel.urls')),

    # 4. App-specific URL lists.
    path('', include('apps.marketplace.urls')),     # homepage goes here
    path('catalog/', include('apps.catalog.urls')),
    path('messaging/', include('apps.messaging.urls')),
]
