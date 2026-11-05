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
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),

    # 11/04 9:52 (Wed.) - add allauth URLs
    # (this creates "/accounts/login/ and /accounts/google/login/callback/" routes)
    path('accounts/', include('apps.accounts.urls')),    # place this FIRST so our custom edit account views overrides any default allauth views.
    path('accounts/', include('allauth.urls')),

    # 1. 11/4 Connect App-Specific URL-(lists)
    path('', include('apps.marketplace.urls')),     # homepage goes here
    path('catalog/', include('apps.catalog.urls')),
    path('messaging/', include('apps.messaging.urls')),
]
