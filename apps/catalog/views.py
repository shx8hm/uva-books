# =============================================================================
# AI Citation
# Description: Catalog views: searchable/paginated course list with CSV export,
#              context-aware course detail for students/admins, required
#              materials and available listings, and CatalogRequest submission.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-07;
#                  updated 2026-11-08 for the admin course-detail context.
# Prompt Summary: "Phase 3 + admin context: /catalog/courses/ and
#                  /catalog/courses/<id>/, with an admin prefill URL for adding
#                  a material to the current course."
# =============================================================================

import csv

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, ListView

from apps.common.presentation import condition_tone
from apps.marketplace.models import Listing

from .forms import CatalogRequestForm
from .models import CatalogRequest, Course, Department, Material

COURSES_PER_PAGE = 20


def _course_search_params(request):
    """1. Normalize the two course-list filters once per request."""
    search_query = request.GET.get("q", "").strip()
    selected_department = request.GET.get("dept", "").strip()
    return search_query, selected_department


def _filtered_courses(request):
    """2. Shared queryset for the HTML list and the CSV export.

    Keeping this in one helper guarantees the downloaded CSV matches the
    filters the user currently sees, including a department selection.
    """
    search_query, selected_department = _course_search_params(request)

    queryset = Course.objects.select_related("department", "course_name")

    if search_query:
        query = Q(course_name__course_name__icontains=search_query)
        # 2.1 Course number is an integer column; only compare it numerically.
        if search_query.isdigit():
            query |= Q(course_number=int(search_query))
        queryset = queryset.filter(query)

    if selected_department.isdigit():
        queryset = queryset.filter(department_id=int(selected_department))

    return queryset.order_by("department__department_abbr", "course_number")


class CourseListView(ListView):
    """3. Public course catalog with search, department filter and pagination."""

    model = Course
    template_name = "catalog/course_list.html"
    context_object_name = "courses"
    paginate_by = COURSES_PER_PAGE

    def get_queryset(self):
        self.search_query, self.selected_department = _course_search_params(
            self.request
        )
        return _filtered_courses(self.request)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "departments": Department.objects.order_by("department_abbr"),
                "search_query": self.search_query,
                "selected_department": self.selected_department,
                "public_page": True,
            }
        )
        return context


def course_list_csv(request):
    """4. Download the same filtered course list as a CSV attachment."""
    courses = _filtered_courses(request)

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    filename = f"uvabooks-courses-{timezone.localdate():%Y%m%d}.csv"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'

    # 4.1 The BOM keeps Excel from mangling accented course titles.
    response.write("\ufeff")

    writer = csv.writer(response)
    writer.writerow(
        ["Department", "Course Number", "Course Title", "Credits", "Description"]
    )

    for course in courses.iterator():
        writer.writerow(
            [
                course.department.department_abbr,
                course.course_number,
                course.course_name.course_name,
                course.course_name.credits,
                course.course_name.description or "",
            ]
        )

    return response


def course_detail(request, course_id):
    """5. Course header plus required materials and available listings.

    Listings come only from active, non-soft-deleted sellers and only where
    quantity > 0. No Listing status column is added; availability is derived
    from quantity per the schema contract.
    """
    course = get_object_or_404(
        Course.objects.select_related("department", "course_name"),
        pk=course_id,
    )

    # 5.1 A course-material pair is unique, so this join cannot duplicate rows.
    materials = list(
        Material.objects.filter(course_materials__course=course)
        .select_related("book")
        .prefetch_related("book__author_books__author")
        .order_by("book__title", "material_id")
    )

    listings = list(
        Listing.objects.filter(
            material__course_materials__course=course,
            quantity__gt=0,
            seller__is_active=True,
            seller__deleted_at__isnull=True,
        )
        .select_related("seller", "material__book")
        .order_by("unit_price", "-listing_date")
    )

    # 5.2 Condition pills are a presentation concern, not a database column.
    for listing in listings:
        listing.condition_tone = condition_tone(listing.listing_condition)

    # 5.3 Admins get a direct "add material" action that pre-selects this course
    #     in the Material form. The query parameter is also read by
    #     MaterialCreateView.get_initial().
    admin_material_add_url = (
        f'{reverse("adminpanel:material_create")}?course_id={course.pk}'
    )

    return render(
        request,
        "catalog/course_detail.html",
        {
            "course": course,
            "materials": materials,
            "listings": listings,
            "public_page": True,
            "admin_material_add_url": admin_material_add_url,
        },
    )


def material_list(request):
    return HttpResponse("<h1>Placeholder: Material List</h1>")


class CatalogRequestCreateView(LoginRequiredMixin, CreateView):
    """6. Submit a request and immediately show the requester's request history.

    The review fields are never accepted from the browser: `requester` is taken
    from the session, and `status`, `reviewed_at` and `reviewed_by` stay at their
    database defaults until an administrator acts on the request.
    """

    model = CatalogRequest
    form_class = CatalogRequestForm
    template_name = "catalog/request_form.html"
    success_url = reverse_lazy("catalog:catalog_request_create")

    def form_valid(self, form):
        # 6.1 The requester is the signed-in user, never a posted value.
        form.instance.requester = self.request.user
        response = super().form_valid(form)
        messages.success(
            self.request,
            "Your material request was submitted for review.",
        )
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # 6.2 The same page doubles as a status tracker for the requester.
        context["my_requests"] = CatalogRequest.objects.filter(
            requester=self.request.user
        ).order_by("-created_at")[:10]
        return context
