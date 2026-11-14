# =============================================================================
# AI Citation
# Description: Custom administration views for the dashboard, catalog CRUD,
#              required CourseMaterial linking, CatalogRequest review,
#              user soft-delete/suspension and marketplace moderation.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-06;
#                  updated 2026-11-08 for the admin course-context material
#                  prefill and required Material-to-Course link workflow.
# Prompt Summary: "Phase 6 + follow-ups: /manage/ screens, CatalogRequest
#                  review, soft-deleted users, and manual CourseMaterial sync."
# =============================================================================

from datetime import timedelta

from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from apps.accounts.models import User
from apps.catalog.models import (
    CatalogRequest,
    Course,
    CourseMaterial,
    CourseName,
    Department,
    Material,
)
from apps.common.permissions import AdminRequiredMixin, admin_required
from apps.common.presentation import (
    derive_listing_status,
    material_label,
    transaction_status,
)
from apps.marketplace.models import Listing, Transaction
from apps.messaging.models import Message

from .forms import CourseForm, CourseNameForm, DepartmentForm, MaterialForm

PAGE_SIZE = 20
RECENT_COUNT = 5


# =============================================================================
# Dashboard
# =============================================================================
@admin_required
def dashboard(request):
    """1. Headline counts, pending catalog requests and recent marketplace data."""
    now = timezone.now()
    week_ago = now - timedelta(days=7)

    stats = [
        {
            "label": "Total users",
            "value": User.objects.count(),
            "trend": f"{User.objects.filter(date_joined__gte=week_ago).count()} new in the last 7 days",
            "icon": "bi-people",
        },
        {
            "label": "Active listings",
            "value": Listing.objects.filter(quantity__gt=0).count(),
            "trend": f"{Listing.objects.filter(listing_date__gte=week_ago.date()).count()} posted this week",
            "icon": "bi-tags",
        },
        {
            "label": "Transactions",
            "value": Transaction.objects.count(),
            "trend": f"{Transaction.objects.filter(date_time__gte=week_ago).count()} in the last 7 days",
            "icon": "bi-receipt",
        },
        {
            "label": "Visible messages",
            "value": Message.objects.filter(is_deleted=False).count(),
            "trend": f"{Message.objects.filter(timestamp__gte=week_ago, is_deleted=False).count()} in the last 7 days",
            "icon": "bi-chat-dots",
        },
    ]

    recent_listings = list(
        Listing.objects.select_related("seller", "material__book")
        .prefetch_related("cart_listings__cart__transaction")
        .order_by("-listing_date", "-listing_id")[:RECENT_COUNT]
    )
    for listing in recent_listings:
        listing.status_label, listing.status_tone = derive_listing_status(listing)

    recent_users = User.objects.order_by("-date_joined")[:RECENT_COUNT]

    pending_transactions = Transaction.objects.filter(
        status__in=[Transaction.Status.PROPOSED, Transaction.Status.SUBMITTED]
    ).count()

    # 1.1 The dashboard widget shows only pending requests so the queue stays
    #     actionable; the full history lives on the catalog request list page.
    pending_catalog_requests = (
        CatalogRequest.objects.select_related("requester")
        .filter(status=CatalogRequest.Status.PENDING)
        .order_by("created_at", "request_id")[:RECENT_COUNT]
    )
    pending_catalog_request_count = CatalogRequest.objects.filter(
        status=CatalogRequest.Status.PENDING
    ).count()

    return render(
        request,
        "adminpanel/dashboard.html",
        {
            "stats": stats,
            "recent_listings": recent_listings,
            "recent_users": recent_users,
            "pending_transactions": pending_transactions,
            "pending_catalog_requests": pending_catalog_requests,
            "pending_catalog_request_count": pending_catalog_request_count,
        },
    )


# =============================================================================
# Shared form/delete behaviour
# =============================================================================
class AdminFormContextMixin:
    """2. Supplies the shared page heading and cancel target for form pages."""

    form_title = "Form"
    form_subtitle = ""
    cancel_url_name = ""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "form_title": self.form_title,
                "form_subtitle": self.form_subtitle,
                "cancel_url_name": self.cancel_url_name,
            }
        )
        return context


class AdminDeleteView(AdminRequiredMixin, DeleteView):
    """3. POST-only deletion because the UI confirms through a modal.

    Legacy relations use NO ACTION foreign keys. When MySQL refuses a delete,
    the IntegrityError is surfaced as a friendly message instead of a 500.
    """

    http_method_names = ["post"]
    object_label = "Record"
    blocked_message = (
        "This record could not be deleted because other records still reference it."
    )

    def get_object_label(self):
        return str(self.object)

    def form_valid(self, form):
        label = self.get_object_label()

        try:
            self.object.delete()
        except IntegrityError:
            messages.error(self.request, self.blocked_message)
        else:
            messages.success(
                self.request,
                f'{self.object_label} "{label}" was deleted.',
            )

        return redirect(self.get_success_url())


# =============================================================================
# Courses
# =============================================================================
class CourseListView(AdminRequiredMixin, ListView):
    model = Course
    template_name = "adminpanel/course_list.html"
    context_object_name = "courses"
    paginate_by = PAGE_SIZE

    def get_queryset(self):
        self.search_query = self.request.GET.get("q", "").strip()
        self.selected_department = self.request.GET.get("dept", "").strip()

        queryset = Course.objects.select_related("department", "course_name").annotate(
            material_count=Count("course_materials")
        )

        if self.search_query:
            query = (
                Q(course_name__course_name__icontains=self.search_query)
                | Q(course_name__description__icontains=self.search_query)
                | Q(department__department_abbr__icontains=self.search_query)
                | Q(department__department_name__icontains=self.search_query)
            )
            # 4. Only compare the integer column when the term is numeric.
            if self.search_query.isdigit():
                query |= Q(course_number=int(self.search_query))
            queryset = queryset.filter(query)

        if self.selected_department.isdigit():
            queryset = queryset.filter(department_id=int(self.selected_department))

        return queryset.order_by("department__department_abbr", "course_number")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["departments"] = Department.objects.order_by("department_abbr")
        context["search_query"] = self.search_query
        context["selected_department"] = self.selected_department
        return context


class CourseCreateView(AdminRequiredMixin, AdminFormContextMixin, CreateView):
    model = Course
    form_class = CourseForm
    template_name = "adminpanel/course_form.html"
    success_url = reverse_lazy("adminpanel:course_list")
    form_title = "New course"
    form_subtitle = "Link a course name and department to a catalog number."
    cancel_url_name = "adminpanel:course_list"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Course "{self.object}" was created.')
        return response


class CourseUpdateView(AdminRequiredMixin, AdminFormContextMixin, UpdateView):
    model = Course
    form_class = CourseForm
    template_name = "adminpanel/course_form.html"
    success_url = reverse_lazy("adminpanel:course_list")
    form_title = "Edit course"
    form_subtitle = "Update the catalog number or its linked lookups."
    cancel_url_name = "adminpanel:course_list"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Course "{self.object}" was updated.')
        return response


class CourseDeleteView(AdminDeleteView):
    model = Course
    success_url = reverse_lazy("adminpanel:course_list")
    object_label = "Course"
    blocked_message = (
        "This course still has required materials linked to it. Remove those "
        "CourseMaterial links before deleting the course."
    )


# =============================================================================
# Departments
# =============================================================================
class DepartmentListView(AdminRequiredMixin, ListView):
    model = Department
    template_name = "adminpanel/department_list.html"
    context_object_name = "departments"
    paginate_by = PAGE_SIZE

    def get_queryset(self):
        self.search_query = self.request.GET.get("q", "").strip()
        queryset = Department.objects.annotate(course_count=Count("courses"))
        if self.search_query:
            queryset = queryset.filter(
                Q(department_name__icontains=self.search_query)
                | Q(department_abbr__icontains=self.search_query)
            )
        return queryset.order_by("department_abbr")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_query"] = self.search_query
        return context


class DepartmentCreateView(AdminRequiredMixin, AdminFormContextMixin, CreateView):
    model = Department
    form_class = DepartmentForm
    template_name = "adminpanel/department_form.html"
    success_url = reverse_lazy("adminpanel:department_list")
    form_title = "New department"
    form_subtitle = "Departments provide the abbreviation shown on course badges."
    cancel_url_name = "adminpanel:department_list"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Department "{self.object}" was created.')
        return response


class DepartmentUpdateView(AdminRequiredMixin, AdminFormContextMixin, UpdateView):
    model = Department
    form_class = DepartmentForm
    template_name = "adminpanel/department_form.html"
    success_url = reverse_lazy("adminpanel:department_list")
    form_title = "Edit department"
    form_subtitle = "Update the department name or display abbreviation."
    cancel_url_name = "adminpanel:department_list"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Department "{self.object}" was updated.')
        return response


class DepartmentDeleteView(AdminDeleteView):
    model = Department
    success_url = reverse_lazy("adminpanel:department_list")
    object_label = "Department"
    blocked_message = (
        "This department still has courses assigned to it. Move or delete those "
        "courses before deleting the department."
    )


# =============================================================================
# Course names
# =============================================================================
class CourseNameListView(AdminRequiredMixin, ListView):
    model = CourseName
    template_name = "adminpanel/coursename_list.html"
    context_object_name = "course_names"
    paginate_by = PAGE_SIZE

    def get_queryset(self):
        self.search_query = self.request.GET.get("q", "").strip()
        queryset = CourseName.objects.annotate(course_count=Count("courses"))
        if self.search_query:
            queryset = queryset.filter(
                Q(course_name__icontains=self.search_query)
                | Q(description__icontains=self.search_query)
            )
        return queryset.order_by("course_name")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_query"] = self.search_query
        return context


class CourseNameCreateView(AdminRequiredMixin, AdminFormContextMixin, CreateView):
    model = CourseName
    form_class = CourseNameForm
    template_name = "adminpanel/coursename_form.html"
    success_url = reverse_lazy("adminpanel:coursename_list")
    form_title = "New course name"
    form_subtitle = "Course names hold the shared title, description and credits."
    cancel_url_name = "adminpanel:coursename_list"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Course name "{self.object}" was created.')
        return response


class CourseNameUpdateView(AdminRequiredMixin, AdminFormContextMixin, UpdateView):
    model = CourseName
    form_class = CourseNameForm
    template_name = "adminpanel/coursename_form.html"
    success_url = reverse_lazy("adminpanel:coursename_list")
    form_title = "Edit course name"
    form_subtitle = "The course name itself is fixed; its description and credits can change."
    cancel_url_name = "adminpanel:coursename_list"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Course name "{self.object}" was updated.')
        return response


class CourseNameDeleteView(AdminDeleteView):
    model = CourseName
    success_url = reverse_lazy("adminpanel:coursename_list")
    object_label = "Course name"
    blocked_message = (
        "This course name is still used by one or more courses. Reassign those "
        "courses before deleting it."
    )


# =============================================================================
# Materials
# =============================================================================
class MaterialListView(AdminRequiredMixin, ListView):
    model = Material
    template_name = "adminpanel/material_list.html"
    context_object_name = "materials"
    paginate_by = PAGE_SIZE

    def get_queryset(self):
        self.search_query = self.request.GET.get("q", "").strip()
        self.selected_type = self.request.GET.get("type", "").strip()

        queryset = (
            Material.objects.select_related("book")
            .prefetch_related("book__author_books__author")
            .annotate(listing_count=Count("listings", distinct=True))
        )

        if self.search_query:
            queryset = queryset.filter(
                Q(book__title__icontains=self.search_query)
                | Q(book__isbn__icontains=self.search_query)
                | Q(book__author_books__author__first_name__icontains=self.search_query)
                | Q(book__author_books__author__last_name__icontains=self.search_query)
            ).distinct()

        if self.selected_type in Material.Type.values:
            queryset = queryset.filter(type=self.selected_type)

        return queryset.order_by("-material_id")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_query"] = self.search_query
        context["selected_type"] = self.selected_type
        context["material_types"] = Material.Type.choices
        return context


def _sync_material_courses(material, courses):
    """4a. Synchronize the CourseMaterial link rows for a material.

    The link table is managed = False, so Django cannot infer this relation
    from a ManyToManyField. The selected courses are created/reused and any
    unchecked course links are removed. The caller wraps this in a transaction
    with the Material/Book save so a failure cannot leave a half-linked row.
    """
    selected_course_ids = [course.pk for course in courses]

    # 4a.1 Remove links the administrator unchecked.
    CourseMaterial.objects.filter(material=material).exclude(
        course_id__in=selected_course_ids
    ).delete()

    # 4a.2 Create missing links; existing pairs are left intact.
    for course in courses:
        CourseMaterial.objects.update_or_create(
            course_id=course.pk,
            material_id=material.pk,
        )


class MaterialCreateView(AdminRequiredMixin, AdminFormContextMixin, CreateView):
    model = Material
    form_class = MaterialForm
    template_name = "adminpanel/material_form.html"
    success_url = reverse_lazy("adminpanel:material_list")
    form_title = "New material"
    form_subtitle = "Link the material to at least one course; Book materials also need title, ISBN and year."
    cancel_url_name = "adminpanel:material_list"

    def get_initial(self):
        """4b. Pre-select the course passed from an admin course-detail page.

        The link is /manage/materials/create/?course_id=<id>. An invalid or
        missing ID simply leaves the required selector empty.
        """
        initial = super().get_initial()
        course_id = self.request.GET.get("course_id", "").strip()

        if course_id.isdigit() and Course.objects.filter(pk=int(course_id)).exists():
            initial["courses"] = [int(course_id)]

        return initial

    def form_valid(self, form):
        # 4c. Save the Material/Book first, then synchronize the link rows.
        with transaction.atomic():
            response = super().form_valid(form)
            _sync_material_courses(self.object, form.cleaned_data["courses"])

        messages.success(
            self.request,
            f'Material "{material_label(self.object)}" was created.',
        )
        return response


class MaterialUpdateView(AdminRequiredMixin, AdminFormContextMixin, UpdateView):
    model = Material
    form_class = MaterialForm
    template_name = "adminpanel/material_form.html"
    success_url = reverse_lazy("adminpanel:material_list")
    form_title = "Edit material"
    form_subtitle = "Update the linked courses and the Book details stored in the child row."
    cancel_url_name = "adminpanel:material_list"

    def form_valid(self, form):
        # 4d. The same transaction covers the update and the link diff.
        with transaction.atomic():
            response = super().form_valid(form)
            _sync_material_courses(self.object, form.cleaned_data["courses"])

        messages.success(
            self.request,
            f'Material "{material_label(self.object)}" was updated.',
        )
        return response


class MaterialDeleteView(AdminDeleteView):
    model = Material
    success_url = reverse_lazy("adminpanel:material_list")
    object_label = "Material"
    blocked_message = (
        "This material still has listings or course links. Remove those "
        "references before deleting it."
    )

    def get_object_label(self):
        return material_label(self.object)


# =============================================================================
# Catalog requests
# =============================================================================
class CatalogRequestListView(AdminRequiredMixin, ListView):
    model = CatalogRequest
    template_name = "adminpanel/catalog_request_list.html"
    context_object_name = "catalog_requests"
    paginate_by = PAGE_SIZE

    def get_queryset(self):
        self.search_query = self.request.GET.get("q", "").strip()
        self.selected_status = self.request.GET.get("status", "").strip()

        queryset = CatalogRequest.objects.select_related(
            "requester", "reviewed_by"
        ).order_by("-created_at", "-request_id")

        if self.search_query:
            queryset = queryset.filter(
                Q(title__icontains=self.search_query)
                | Q(isbn__icontains=self.search_query)
                | Q(requester__username__icontains=self.search_query)
                | Q(requester__email__icontains=self.search_query)
                | Q(requester__first_name__icontains=self.search_query)
                | Q(requester__last_name__icontains=self.search_query)
            )

        if self.selected_status in CatalogRequest.Status.values:
            queryset = queryset.filter(status=self.selected_status)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_query"] = self.search_query
        context["selected_status"] = self.selected_status
        context["statuses"] = CatalogRequest.Status.choices
        return context


def _review_catalog_request(request, pk, new_status, action_label):
    """5. Shared approve/reject transition with reviewer stamping."""
    catalog_request = get_object_or_404(CatalogRequest, pk=pk)

    if catalog_request.status != CatalogRequest.Status.PENDING:
        messages.error(request, "Only pending requests can be reviewed.")
    else:
        catalog_request.status = new_status
        catalog_request.reviewed_at = timezone.now()
        catalog_request.reviewed_by = request.user
        catalog_request.save(update_fields=["status", "reviewed_at", "reviewed_by"])
        messages.success(
            request,
            f'Request "{catalog_request.title}" was {action_label}.',
        )

    return redirect("adminpanel:catalog_request_list")


@admin_required
@require_POST
def catalog_request_approve(request, pk):
    """5a. Approve a pending CatalogRequest."""
    return _review_catalog_request(
        request,
        pk,
        CatalogRequest.Status.APPROVED,
        "approved",
    )


@admin_required
@require_POST
def catalog_request_reject(request, pk):
    """5b. Reject a pending CatalogRequest."""
    return _review_catalog_request(
        request,
        pk,
        CatalogRequest.Status.REJECTED,
        "rejected",
    )


# =============================================================================
# Users
# =============================================================================
class UserListView(AdminRequiredMixin, ListView):
    model = User
    template_name = "adminpanel/user_list.html"
    context_object_name = "users_list"
    paginate_by = PAGE_SIZE

    def get_queryset(self):
        self.search_query = self.request.GET.get("q", "").strip()
        self.selected_status = self.request.GET.get("status", "").strip()
        self.selected_role = self.request.GET.get("role", "").strip()

        queryset = User.objects.annotate(listing_count=Count("listings")).order_by(
            "-date_joined"
        )

        if self.search_query:
            queryset = queryset.filter(
                Q(username__icontains=self.search_query)
                | Q(email__icontains=self.search_query)
                | Q(first_name__icontains=self.search_query)
                | Q(last_name__icontains=self.search_query)
            )

        # 5. Soft-deleted rows are distinct from ordinary suspensions.
        if self.selected_status == "active":
            queryset = queryset.active()
        elif self.selected_status == "suspended":
            queryset = queryset.filter(is_active=False, deleted_at__isnull=True)
        elif self.selected_status == "deleted":
            queryset = queryset.filter(deleted_at__isnull=False)

        if self.selected_role == "admin":
            queryset = queryset.filter(Q(is_admin=True) | Q(is_superuser=True))
        elif self.selected_role == "user":
            queryset = queryset.filter(is_admin=False, is_superuser=False)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_query"] = self.search_query
        context["selected_status"] = self.selected_status
        context["selected_role"] = self.selected_role
        return context


@admin_required
@require_POST
def user_toggle_active(request, pk):
    """6. Suspend or reactivate a non-deleted user account."""
    account = get_object_or_404(User, pk=pk)

    if account.pk == request.user.pk:
        messages.error(request, "You cannot suspend your own account.")
        return redirect("adminpanel:user_list")

    # 6.1 A soft-deleted account is terminal; reactivation would contradict the
    #     audit trail and leave deleted_at inconsistent with is_active.
    if account.deleted_at is not None:
        messages.error(request, "Deleted accounts cannot be reactivated.")
        return redirect("adminpanel:user_list")

    account.is_active = not account.is_active
    account.save(update_fields=["is_active"])

    state = "reactivated" if account.is_active else "suspended"
    messages.success(request, f'User "{account.username}" was {state}.')
    return redirect("adminpanel:user_list")


@admin_required
@require_POST
def user_delete(request, pk):
    """7. Soft-delete a user; never call account.delete()."""
    account = get_object_or_404(User, pk=pk)

    if account.pk == request.user.pk:
        messages.error(request, "You cannot delete your own account from user management.")
        return redirect("adminpanel:user_list")

    if account.deleted_at is not None:
        messages.info(request, f'User "{account.username}" is already deleted.')
        return redirect("adminpanel:user_list")

    # 7.1 Preserve listings, transactions and messages for other users. The
    #     inactive flag is what Django's ModelBackend checks on future logins.
    account.deleted_at = timezone.now()
    account.is_active = False
    account.save(update_fields=["deleted_at", "is_active"])

    messages.success(
        request,
        f'User "{account.username}" was soft-deleted. Marketplace history is preserved.',
    )
    return redirect("adminpanel:user_list")


# =============================================================================
# Listings moderation
# =============================================================================
class ListingListView(AdminRequiredMixin, ListView):
    model = Listing
    template_name = "adminpanel/listing_list.html"
    context_object_name = "listings"
    paginate_by = PAGE_SIZE

    def get_queryset(self):
        self.search_query = self.request.GET.get("q", "").strip()
        self.selected_condition = self.request.GET.get("condition", "").strip()

        queryset = (
            Listing.objects.select_related("seller", "material__book")
            .prefetch_related("cart_listings__cart__transaction")
            .order_by("-listing_date", "-listing_id")
        )

        if self.search_query:
            queryset = queryset.filter(
                Q(material__book__title__icontains=self.search_query)
                | Q(seller__username__icontains=self.search_query)
                | Q(seller__email__icontains=self.search_query)
            )

        if self.selected_condition in Listing.Condition.values:
            queryset = queryset.filter(listing_condition=self.selected_condition)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        for listing in context["listings"]:
            listing.status_label, listing.status_tone = derive_listing_status(listing)
        context["search_query"] = self.search_query
        context["selected_condition"] = self.selected_condition
        context["conditions"] = Listing.Condition.choices
        return context


class ListingDeleteView(AdminDeleteView):
    model = Listing
    success_url = reverse_lazy("adminpanel:listing_list")
    object_label = "Listing"
    blocked_message = (
        "This listing is referenced by a cart. Remove it from the cart before "
        "deleting the listing."
    )

    def get_object_label(self):
        return material_label(self.object.material)


# =============================================================================
# Transactions moderation
# =============================================================================
class TransactionListView(AdminRequiredMixin, ListView):
    model = Transaction
    template_name = "adminpanel/transaction_list.html"
    context_object_name = "transactions"
    paginate_by = PAGE_SIZE

    def get_queryset(self):
        self.search_query = self.request.GET.get("q", "").strip()
        self.selected_status = self.request.GET.get("status", "").strip()

        queryset = Transaction.objects.select_related("buyer", "cart").order_by(
            "-date_time"
        )

        if self.search_query:
            queryset = queryset.filter(
                Q(buyer__username__icontains=self.search_query)
                | Q(buyer__email__icontains=self.search_query)
            )

        if self.selected_status in Transaction.Status.values:
            queryset = queryset.filter(status=self.selected_status)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        for transaction_record in context["transactions"]:
            label, tone = transaction_status(transaction_record.status)
            transaction_record.status_label = label
            transaction_record.status_tone = tone
        context["search_query"] = self.search_query
        context["selected_status"] = self.selected_status
        context["statuses"] = Transaction.Status.choices
        return context


@admin_required
@require_POST
def transaction_cancel(request, pk):
    """8. Cancel a pending transaction; paid records stay immutable."""
    transaction_record = get_object_or_404(Transaction, pk=pk)

    if transaction_record.status not in (
        Transaction.Status.PROPOSED,
        Transaction.Status.SUBMITTED,
    ):
        messages.error(request, "Only pending transactions can be cancelled.")
    else:
        # 8.1 Inventory is owned by the checkout_cart procedure; cancelling a
        #     pending order here must not adjust listing quantities directly.
        transaction_record.status = Transaction.Status.CANCELLED
        transaction_record.save(update_fields=["status"])
        messages.success(
            request,
            f"Transaction #{transaction_record.pk} was cancelled.",
        )

    return redirect("adminpanel:transaction_list")


class TransactionDeleteView(AdminDeleteView):
    model = Transaction
    success_url = reverse_lazy("adminpanel:transaction_list")
    object_label = "Transaction"
    blocked_message = "This transaction could not be deleted."


# =============================================================================
# Message moderation
# =============================================================================
class MessageListView(AdminRequiredMixin, ListView):
    model = Message
    template_name = "adminpanel/message_list.html"
    context_object_name = "messages_list"
    paginate_by = PAGE_SIZE

    def get_queryset(self):
        self.search_query = self.request.GET.get("q", "").strip()
        self.selected_visibility = self.request.GET.get("visibility", "").strip()

        queryset = Message.objects.select_related("sender", "receiver").order_by(
            "-timestamp"
        )

        if self.search_query:
            queryset = queryset.filter(
                Q(content__icontains=self.search_query)
                | Q(sender__username__icontains=self.search_query)
                | Q(receiver__username__icontains=self.search_query)
                | Q(sender__email__icontains=self.search_query)
                | Q(receiver__email__icontains=self.search_query)
            )

        if self.selected_visibility == "visible":
            queryset = queryset.filter(is_deleted=False)
        elif self.selected_visibility == "removed":
            queryset = queryset.filter(is_deleted=True)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_query"] = self.search_query
        context["selected_visibility"] = self.selected_visibility
        return context


@admin_required
@require_POST
def message_toggle_removed(request, pk):
    """9. Soft-delete or restore a message; the row is retained for moderation."""
    message = get_object_or_404(Message, pk=pk)
    message.is_deleted = not message.is_deleted
    message.save(update_fields=["is_deleted"])

    action = "restored" if not message.is_deleted else "removed"
    messages.success(request, f"Message #{message.pk} was {action}.")
    return redirect("adminpanel:message_list")
