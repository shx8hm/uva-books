from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    # View/Edit/Delete Account (Proposal Page 3, Section 1a)
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.profile_edit, name='profile_edit'),
    path('profile/delete/', views.profile_delete, name='profile_delete'),
]