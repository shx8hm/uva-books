# =============================================================================
# AI Citation
# Description: Catalog routes: course list, CSV export, course detail, the
#              material placeholder and the CatalogRequest submission page.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-07.
# Prompt Summary: "Phase 3: wire /catalog/courses/ and /catalog/courses/<id>/
#                  plus the filtered CSV export; keep CatalogRequest."
# =============================================================================

from django.urls import path

from . import views

app_name = 'catalog'

urlpatterns = [
    # View List of Courses (search/sort by subject and number)
    # Proposal Page 3, Section 4a
    path('courses/', views.CourseListView.as_view(), name='course_list'),

    # Filtered CSV download. Must precede the integer detail route.
    path('courses/export/', views.course_list_csv, name='course_list_csv'),

    # View Course Details (subject, number, description, list of required materials)
    # Proposal Page 3, Section 4b
    path('courses/<int:course_id>/', views.course_detail, name='course_detail'),

    # Optional: Material Search
    path('materials/', views.material_list, name='material_list'),

    # Request a material that is not yet in the catalog (CatalogRequest).
    path('requests/new/', views.CatalogRequestCreateView.as_view(), name='catalog_request_create'),
]
