# =============================================================================
# AI Citation
# Description: URL map for the custom /manage/ administration application,
#              including the approved CatalogRequest review queue.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-06;
#                  updated 2026-11-07 for CatalogRequest.
# Prompt Summary: "Phase 6 + follow-up: routes for dashboard, catalog CRUD,
#                  catalog requests, users, listings, transactions and messages."
# =============================================================================

from django.urls import path

from . import views

app_name = "adminpanel"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),

    # 1. Courses and their two lookup tables.
    path("courses/", views.CourseListView.as_view(), name="course_list"),
    path("courses/create/", views.CourseCreateView.as_view(), name="course_create"),
    path("courses/<int:pk>/edit/", views.CourseUpdateView.as_view(), name="course_update"),
    path("courses/<int:pk>/delete/", views.CourseDeleteView.as_view(), name="course_delete"),

    path("courses/departments/", views.DepartmentListView.as_view(), name="department_list"),
    path("courses/departments/create/", views.DepartmentCreateView.as_view(), name="department_create"),
    path("courses/departments/<int:pk>/edit/", views.DepartmentUpdateView.as_view(), name="department_update"),
    path("courses/departments/<int:pk>/delete/", views.DepartmentDeleteView.as_view(), name="department_delete"),

    path("courses/names/", views.CourseNameListView.as_view(), name="coursename_list"),
    path("courses/names/create/", views.CourseNameCreateView.as_view(), name="coursename_create"),
    # CourseName's primary key is its VARCHAR course_name, hence <str:pk>.
    path("courses/names/<str:pk>/edit/", views.CourseNameUpdateView.as_view(), name="coursename_update"),
    path("courses/names/<str:pk>/delete/", views.CourseNameDeleteView.as_view(), name="coursename_delete"),

    # 2. Materials (Material + optional Book child).
    path("materials/", views.MaterialListView.as_view(), name="material_list"),
    path("materials/create/", views.MaterialCreateView.as_view(), name="material_create"),
    path("materials/<int:pk>/edit/", views.MaterialUpdateView.as_view(), name="material_update"),
    path("materials/<int:pk>/delete/", views.MaterialDeleteView.as_view(), name="material_delete"),

    # 2b. User-submitted catalog requests.
    path("catalog-requests/", views.CatalogRequestListView.as_view(), name="catalog_request_list"),
    path("catalog-requests/<int:pk>/approve/", views.catalog_request_approve, name="catalog_request_approve"),
    path("catalog-requests/<int:pk>/reject/", views.catalog_request_reject, name="catalog_request_reject"),

    # 3. User management.
    path("users/", views.UserListView.as_view(), name="user_list"),
    path("users/<int:pk>/toggle-active/", views.user_toggle_active, name="user_toggle_active"),
    path("users/<int:pk>/delete/", views.user_delete, name="user_delete"),

    # 4. Marketplace moderation.
    path("listings/", views.ListingListView.as_view(), name="listing_list"),
    path("listings/<int:pk>/delete/", views.ListingDeleteView.as_view(), name="listing_delete"),

    path("transactions/", views.TransactionListView.as_view(), name="transaction_list"),
    path("transactions/<int:pk>/cancel/", views.transaction_cancel, name="transaction_cancel"),
    path("transactions/<int:pk>/delete/", views.TransactionDeleteView.as_view(), name="transaction_delete"),

    path("messages/", views.MessageListView.as_view(), name="message_list"),
    path("messages/<int:pk>/toggle-removed/", views.message_toggle_removed, name="message_toggle_removed"),
]
