# =============================================================================
# AI Citation
# Description: Marketplace views: landing, browse listings, my listings + CSV,
#              listing CRUD/detail/message (AJAX), cart, transactional checkout,
#              buyer order history and the seller's per-seller Orders Received
#              view with payment confirmation and reversal.
# Source / AI Use: Generated with Claude Code on 2026-11-08;
#                  updated 2026-11-14 for PlacedOrders seller payment tracking.
# Prompt Summary: "Phase 4/5: marketplace routes, derived listing status,
#                  transactional checkout_cart, seller sales, and the listing
#                  modal's AJAX message-to-Inbox handoff. Phase 4 update: read
#                  Seller Orders Received from PlacedOrders and mark a seller's
#                  share Paid. Phase 4.1: seller payment reversal to Unpaid.
#                  UI revision: searchable/filterable/paginated buyer and
#                  seller order tables."
# =============================================================================

import csv
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import DatabaseError, IntegrityError, connection, transaction
from django.db.models import DecimalField, F, Q, Sum
from django.db.models.expressions import RawSQL
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.catalog.models import Department, Material
from apps.common.presentation import (
    condition_tone,
    course_labels,
    derive_listing_status,
    material_label,
    transaction_status,
)
from apps.messaging.forms import MessageForm
from apps.messaging.models import Message

from .forms import ListingForm
from .models import Cart, CartListing, Listing, PlacedOrder, Transaction

BROWSE_PAGE_SIZE = 12
TABLE_PAGE_SIZE = 20
ORDERS_PAGE_SIZE = 10


# =============================================================================
# Shared helpers
# =============================================================================
def _parse_price(value):
    """1. Parse an optional price filter without raising on bad GET input."""
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, TypeError, ValueError):
        return None


def _cart_timestamp():
    """1a. DB time one second in the past.

    Cart validity triggers reject `last_updated > CURRENT_TIMESTAMP`. Evaluating
    CURRENT_TIMESTAMP in the same UPDATE can still trip the trigger at second
    precision, so a small DB-side offset is used instead of the server clock.
    """
    return RawSQL("CURRENT_TIMESTAMP - INTERVAL 1 SECOND", [])


def _active_cart_queryset(user):
    """1b. A cart is active only while it is unbought and has no transaction."""
    return Cart.objects.filter(
        user=user,
        is_bought=False,
        transaction__isnull=True,
    ).order_by("-last_updated", "-cart_id")


def _get_active_cart(user, for_update=False):
    queryset = _active_cart_queryset(user)
    if for_update:
        queryset = queryset.select_for_update()
    return queryset.first()


def _recalculate_cart(cart):
    """1d. Recompute Cart.value from line items and use DB time for the trigger."""
    total = (
        CartListing.objects.filter(cart=cart).aggregate(
            total=Sum(
                F("quantity") * F("listing__unit_price"),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            )
        )["total"]
        or Decimal("0.00")
    )
    Cart.objects.filter(pk=cart.pk).update(
        value=total,
        last_updated=_cart_timestamp(),
    )
    return total


def _order_queryset(user):
    """1e. Buyer order queryset with cart/listing/seller prefetches."""
    return (
        Transaction.objects.filter(buyer=user)
        .select_related("cart")
        .prefetch_related(
            "cart__cart_listings__listing__material__book",
            "cart__cart_listings__listing__seller",
        )
        .order_by("-date_time", "-transaction_id")
    )


def _attach_order_display(orders):
    """1f. Attach the derived status, first item and seller summary to orders."""
    for order in orders:
        order.status_label, order.status_tone = transaction_status(order.status)
        cart_listings = list(order.cart.cart_listings.all())
        order.first_item = cart_listings[0].listing if cart_listings else None
        order.extra_item_count = max(len(cart_listings) - 1, 0)

        sellers = {}
        for cart_listing in cart_listings:
            seller = cart_listing.listing.seller
            sellers[seller.pk] = seller.get_full_name().strip() or seller.username

        if len(sellers) == 1:
            order.seller_display = next(iter(sellers.values()))
        elif len(sellers) > 1:
            order.seller_display = "Multiple sellers"
        else:
            order.seller_display = "—"
    return orders


def _my_listings_data(request):
    """1g. Current user's listings with derived status/filter/sort applied."""
    listings = list(
        Listing.objects.filter(seller=request.user)
        .select_related("seller", "material__book")
        .prefetch_related(
            "cart_listings__cart__transaction",
            "material__course_materials__course__department",
        )
        .order_by("-listing_date", "-listing_id")
    )

    for listing in listings:
        listing.status_label, listing.status_tone = derive_listing_status(listing)
        listing.condition_tone = condition_tone(listing.listing_condition)
        listing.course_label_list = course_labels(listing.material)

    status_filter = request.GET.get("status", "").strip().lower()
    if status_filter not in {"available", "pending", "sold"}:
        status_filter = ""
    if status_filter:
        listings = [
            listing
            for listing in listings
            if listing.status_label.lower() == status_filter
        ]

    sort = request.GET.get("sort", "newest").strip()
    if sort not in {"newest", "oldest", "price_asc", "price_desc"}:
        sort = "newest"

    if sort == "oldest":
        listings.sort(key=lambda listing: (listing.listing_date, listing.pk))
    elif sort == "price_asc":
        listings.sort(
            key=lambda listing: (listing.unit_price, listing.listing_date, listing.pk)
        )
    elif sort == "price_desc":
        listings.sort(
            key=lambda listing: (listing.unit_price, listing.listing_date, listing.pk),
            reverse=True,
        )
    else:
        listings.sort(
            key=lambda listing: (listing.listing_date, listing.pk), reverse=True
        )

    return listings, status_filter, sort


# =============================================================================
# Landing + browse
# =============================================================================
def home(request):
    """2. Public landing page; the browse grid lives at /listings/browse/."""
    return render(request, "marketplace/home.html", {"public_page": True})


class BrowseListView(ListView):
    """3. Public listing grid with condition/price filters and sorting."""

    model = Listing
    template_name = "marketplace/browse_listings.html"
    context_object_name = "listings"
    paginate_by = BROWSE_PAGE_SIZE

    def get_queryset(self):
        # (DEMO) 1. Remove leading/trailing whitespace
        self.search_query = self.request.GET.get("q", "").strip()
        self.selected_department = self.request.GET.get("dept", "").strip()
        self.selected_conditions = [
            condition
            for condition in self.request.GET.getlist("condition")
            if condition in Listing.Condition.values
        ]
        self.min_price_value = self.request.GET.get("min_price", "").strip()
        self.max_price_value = self.request.GET.get("max_price", "").strip()
        self.sort = self.request.GET.get("sort", "newest").strip()
        if self.sort not in {"newest", "oldest", "price_asc", "price_desc"}:
            self.sort = "newest"

        queryset = (
            Listing.objects.filter(
                quantity__gt=0,
                seller__is_active=True,
                seller__deleted_at__isnull=True,
            )
            .select_related("seller", "material__book")
            .prefetch_related("material__course_materials__course__department")
        )

        # 3.1 Signed-in shoppers never see their own listings in Browse.
        if self.request.user.is_authenticated:
            queryset = queryset.exclude(seller=self.request.user)

        # DEMO. 3. Parameterize user input (prevent SQL injection)
        if self.search_query:
            queryset = queryset.filter(
                Q(material__book__title__icontains=self.search_query)
                | Q(
                    material__course_materials__course__course_name__course_name__icontains=self.search_query
                )
                | Q(
                    material__course_materials__course__department__department_abbr__icontains=self.search_query
                )
            ).distinct()

        if self.selected_department.isdigit():
            queryset = queryset.filter(
                material__course_materials__course__department_id=int(
                    self.selected_department
                )
            ).distinct()

        if self.selected_conditions:
            queryset = queryset.filter(
                listing_condition__in=self.selected_conditions
            )

        min_price = _parse_price(self.min_price_value)
        max_price = _parse_price(self.max_price_value)
        if min_price is not None and min_price >= 0:
            queryset = queryset.filter(unit_price__gte=min_price)
        if max_price is not None and max_price >= 0:
            queryset = queryset.filter(unit_price__lte=max_price)

        sort_map = {
            "newest": ("-listing_date", "-listing_id"),
            "oldest": ("listing_date", "listing_id"),
            "price_asc": ("unit_price", "-listing_date", "-listing_id"),
            "price_desc": ("-unit_price", "-listing_date", "-listing_id"),
        }
        return queryset.order_by(*sort_map[self.sort])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        for listing in context["listings"]:
            listing.condition_tone = condition_tone(listing.listing_condition)
        context.update(
            {
                "conditions": Listing.Condition.choices,
                "selected_conditions": self.selected_conditions,
                "departments": Department.objects.order_by("department_abbr"),
                "selected_department": self.selected_department,
                "search_query": self.search_query,
                "min_price_value": self.min_price_value,
                "max_price_value": self.max_price_value,
                "sort": self.sort,
                "public_page": True,
            }
        )
        return context


# =============================================================================
# My listings (Class-Based View)
# =============================================================================
class MyListingsView(LoginRequiredMixin, ListView):
    """4. Seller table with derived status filtering/sorting."""

    template_name = "marketplace/my_listings.html"
    context_object_name = "listings"
    paginate_by = TABLE_PAGE_SIZE

    def get_queryset(self):
        self.listings, self.status_filter, self.sort = _my_listings_data(self.request)
        return self.listings

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "status_filter": self.status_filter,
                "sort": self.sort,
                "status_choices": [
                    ("", "All statuses"),
                    ("available", "Available"),
                    ("pending", "Pending"),
                    ("sold", "Sold"),
                ],
                "sort_choices": [
                    ("newest", "Newest"),
                    ("oldest", "Oldest"),
                    ("price_asc", "Price: Low-High"),
                    ("price_desc", "Price: High-Low"),
                ],
            }
        )
        return context


@login_required
def my_listings_csv(request):
    """5. Export the currently filtered/sorted My Listings table as CSV."""
    listings, _, _ = _my_listings_data(request)

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    filename = f"uvabooks-my-listings-{timezone.localdate():%Y%m%d}.csv"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("\ufeff")

    writer = csv.writer(response)
    writer.writerow(
        [
            "Listing ID",
            "Title",
            "Course(s)",
            "Price",
            "Condition",
            "Quantity",
            "Status",
            "Listed Date",
        ]
    )
    for listing in listings:
        writer.writerow(
            [
                listing.pk,
                material_label(listing.material),
                ", ".join(listing.course_label_list),
                listing.unit_price,
                listing.get_listing_condition_display(),
                listing.quantity,
                listing.status_label,
                listing.listing_date,
            ]
        )
    return response


# =============================================================================
# Listing create/edit/delete
# =============================================================================
class ListingFormContextMixin:
    """6. Shared heading and material availability for listing forms."""

    form_title = "Listing"
    form_subtitle = ""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "form_title": self.form_title,
                "form_subtitle": self.form_subtitle,
                "has_materials": Material.objects.exists(),
            }
        )
        return context


class ListingCreateView(LoginRequiredMixin, ListingFormContextMixin, CreateView):
    model = Listing
    form_class = ListingForm
    template_name = "marketplace/listing_form.html"
    success_url = reverse_lazy("marketplace:my_listings")
    form_title = "New listing"
    form_subtitle = "Choose a catalog material and describe the copy you are selling."

    def form_valid(self, form):
        # 6.1 Seller and listing date are server-owned, never posted.
        form.instance.seller = self.request.user
        form.instance.listing_date = timezone.localdate()
        response = super().form_valid(form)
        messages.success(self.request, "Your listing was created.")
        return response


class ListingUpdateView(LoginRequiredMixin, ListingFormContextMixin, UpdateView):
    model = Listing
    form_class = ListingForm
    template_name = "marketplace/listing_form.html"
    success_url = reverse_lazy("marketplace:my_listings")
    form_title = "Edit listing"
    form_subtitle = "Update the price, condition, quantity or description."

    def get_queryset(self):
        return Listing.objects.filter(seller=self.request.user)

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Your listing was updated.")
        return response


class ListingDeleteView(LoginRequiredMixin, DeleteView):
    model = Listing
    template_name = "marketplace/listing_confirm_delete.html"
    success_url = reverse_lazy("marketplace:my_listings")

    def get_queryset(self):
        return Listing.objects.filter(seller=self.request.user)

    def form_valid(self, form):
        label = material_label(self.object.material)

        try:
            self.object.delete()
        except IntegrityError:
            messages.error(
                self.request,
                "This listing is referenced by a cart or order and cannot be deleted.",
            )
        else:
            messages.success(self.request, f'Listing "{label}" was deleted.')

        return redirect("marketplace:my_listings")


# =============================================================================
# Listing detail + message seller
# =============================================================================
def listing_detail(request, pk):
    """7. Listing detail with admin, owner and buyer contextual actions."""
    listing = get_object_or_404(
        Listing.objects.select_related("seller", "material__book").prefetch_related(
            "material__course_materials__course__department",
            "material__book__author_books__author",
            "cart_listings__cart__transaction",
        ),
        pk=pk,
    )

    is_admin = bool(request.user.is_authenticated and request.user.is_admin)
    is_owner = bool(
        request.user.is_authenticated and listing.seller_id == request.user.pk
    )

    # 7.1 Public users cannot view listings from inactive/soft-deleted sellers.
    if not (is_admin or is_owner) and (
        not listing.seller.is_active or listing.seller.deleted_at is not None
    ):
        raise Http404("This listing is no longer available.")

    status_label, status_tone = derive_listing_status(listing)
    is_available = bool(
        listing.quantity > 0
        and status_label == "Available"
        and listing.seller.is_active
        and listing.seller.deleted_at is None
    )

    return render(
        request,
        "marketplace/listing_detail.html",
        {
            "listing": listing,
            "is_admin": is_admin,
            "is_owner": is_owner,
            "status_label": status_label,
            "status_tone": status_tone,
            "condition_tone_value": condition_tone(listing.listing_condition),
            "is_available": is_available,
            "public_page": True,
        },
    )


@login_required
@require_POST
def listing_message(request, pk):
    """8. Start a seller conversation from the listing detail modal.

    The modal's chat.js posts with X-Requested-With; a successful request returns
    the new conversation URL so the browser moves straight into the Inbox. A
    normal POST keeps the Phase 4 redirect fallback for non-JS clients.
    """
    listing = get_object_or_404(
        Listing.objects.select_related("seller"),
        pk=pk,
    )
    is_ajax = request.headers.get("x-requested-with") == "XMLHttpRequest"

    def error_response(message):
        if is_ajax:
            return JsonResponse({"ok": False, "error": message}, status=400)
        messages.error(request, message)
        return redirect("marketplace:listing_detail", pk=pk)

    if listing.seller_id == request.user.pk:
        return error_response("You cannot message yourself about your own listing.")

    if not listing.seller.is_active or listing.seller.deleted_at is not None:
        return error_response("This seller is no longer active.")

    form = MessageForm(request.POST)
    if not form.is_valid():
        errors = form.errors.get("content")
        return error_response(
            errors[0] if errors else "Write a message before sending."
        )

    Message.objects.create(
        sender=request.user,
        receiver=listing.seller,
        content=form.cleaned_data["content"],
        timestamp=timezone.now(),
        is_deleted=False,
    )

    if is_ajax:
        return JsonResponse(
            {
                "ok": True,
                "redirect_url": reverse(
                    "messaging:conversation",
                    args=[listing.seller_id],
                ),
            }
        )

    messages.success(request, f"Message sent to {listing.seller.username}.")
    return redirect("marketplace:listing_detail", pk=pk)


# =============================================================================
# Cart + checkout
# =============================================================================
@login_required
def cart_view(request):
    """9. Active cart with line totals and the order-summary card."""
    cart = _get_active_cart(request.user)
    cart_listings = []

    if cart:
        cart_listings = list(
            CartListing.objects.filter(cart=cart)
            .select_related("listing__material__book", "listing__seller")
            .prefetch_related(
                "listing__material__course_materials__course__department"
            )
            .order_by("listing_id")
        )
        for cart_listing in cart_listings:
            cart_listing.line_total = (
                cart_listing.listing.unit_price * cart_listing.quantity
            )
            cart_listing.condition_tone = condition_tone(
                cart_listing.listing.listing_condition
            )

    subtotal = cart.value if cart else Decimal("0.00")
    fees = Decimal("0.00")
    tax = Decimal("0.00")
    total = subtotal + fees + tax

    return render(
        request,
        "marketplace/cart.html",
        {
            "cart": cart,
            "cart_listings": cart_listings,
            "subtotal": subtotal,
            "fees": fees,
            "tax": tax,
            "total": total,
        },
    )


@login_required
@require_POST
def cart_add(request, listing_id):
    """10. Add one copy of a listing to the user's active cart."""
    user = request.user

    try:
        with transaction.atomic():
            listing = get_object_or_404(
                Listing.objects.select_for_update()
                .select_related("seller")
                .prefetch_related("cart_listings__cart__transaction"),
                pk=listing_id,
            )

            if listing.seller_id == user.pk:
                messages.error(request, "You cannot buy your own listing.")
                return redirect("marketplace:listing_detail", pk=listing.pk)

            if listing.quantity <= 0:
                messages.error(request, "This listing is sold out.")
                return redirect("marketplace:listing_detail", pk=listing.pk)

            if not listing.seller.is_active or listing.seller.deleted_at is not None:
                messages.error(request, "This seller is no longer active.")
                return redirect("marketplace:listing_detail", pk=listing.pk)

            # 10.1 A pending transaction makes the listing unavailable even
            #      when copies remain; the detail page hides the button, but the
            #      POST endpoint must enforce the same rule.
            listing_status, _ = derive_listing_status(listing)
            if listing_status != "Available":
                messages.error(request, "This listing is no longer available.")
                return redirect("marketplace:listing_detail", pk=listing.pk)

            cart = _get_active_cart(user, for_update=True)
            if not cart:
                cart = Cart.objects.create(
                    user=user,
                    last_updated=_cart_timestamp(),
                    value=Decimal("0.00"),
                    is_bought=False,
                )

            cart_listing = CartListing.objects.filter(
                cart=cart, listing=listing
            ).first()
            if cart_listing:
                if cart_listing.quantity >= listing.quantity:
                    copies = "copy" if listing.quantity == 1 else "copies"
                    messages.error(
                        request,
                        f"Only {listing.quantity} {copies} available.",
                    )
                    return redirect("marketplace:cart")
                cart_listing.quantity += 1
                cart_listing.save(update_fields=["quantity"])
            else:
                CartListing.objects.create(
                    cart=cart,
                    listing=listing,
                    quantity=1,
                )

            _recalculate_cart(cart)

    except IntegrityError:
        messages.error(request, "This item could not be added to your cart.")
        return redirect("marketplace:listing_detail", pk=listing_id)

    messages.success(request, "Item added to your cart.")
    return redirect("marketplace:cart")


@login_required
@require_POST
def cart_remove(request, listing_id):
    """11. Remove a listing line from the active cart."""
    with transaction.atomic():
        cart = _get_active_cart(request.user, for_update=True)

        if not cart:
            messages.error(request, "Your cart is empty.")
            return redirect("marketplace:cart")

        deleted, _ = CartListing.objects.filter(
            cart=cart,
            listing_id=listing_id,
        ).delete()

        if not deleted:
            messages.error(request, "That item is not in your cart.")
        else:
            _recalculate_cart(cart)
            messages.success(request, "Item removed from your cart.")

    return redirect("marketplace:cart")


@login_required
@require_POST
def checkout(request):
    """12. Lock the cart/listings and run the checkout_cart stored procedure."""
    user = request.user

    try:
        with transaction.atomic():
            cart = _get_active_cart(user, for_update=True)
            if not cart:
                messages.error(request, "Your cart is empty.")
                return redirect("marketplace:cart")

            cart_items = list(
                CartListing.objects.filter(cart=cart).values(
                    "listing_id", "quantity"
                )
            )
            if not cart_items:
                messages.error(request, "Your cart is empty.")
                return redirect("marketplace:cart")

            listing_ids = [item["listing_id"] for item in cart_items]
            locked_listings = {
                listing.pk: listing
                for listing in Listing.objects.select_for_update()
                .select_related("seller")
                .filter(pk__in=listing_ids)
            }

            # 12.1 Re-check inventory and seller state while the rows are locked.
            for item in cart_items:
                listing = locked_listings.get(item["listing_id"])
                if listing is None or listing.quantity < item["quantity"]:
                    messages.error(
                        request,
                        "Some items are no longer available in the requested quantity.",
                    )
                    return redirect("marketplace:cart")

                if (
                    not listing.seller.is_active
                    or listing.seller.deleted_at is not None
                ):
                    messages.error(
                        request,
                        "A seller in your cart is no longer active.",
                    )
                    return redirect("marketplace:cart")

            # 12.2 The stored procedure owns the transaction/inventory update.
            with connection.cursor() as cursor:
                cursor.callproc("checkout_cart", [cart.pk, user.pk])
                while cursor.nextset():
                    pass

            transaction_record = Transaction.objects.filter(cart=cart).first()

        if transaction_record:
            status_label, _ = transaction_status(transaction_record.status)
            messages.success(
                request,
                f"Checkout complete. Order #{transaction_record.pk} is now "
                f"{status_label}.",
            )
        else:
            messages.success(request, "Checkout complete.")

        return redirect("marketplace:order_history")

    except DatabaseError as exc:
        messages.error(
            request,
            f"Checkout could not be completed: {exc}",
        )
        return redirect("marketplace:cart")


# =============================================================================
# Orders
# =============================================================================
class OrderListView(LoginRequiredMixin, ListView):
    """13. Buyer transaction history with search, status filter and pagination."""

    template_name = "marketplace/orders.html"
    context_object_name = "orders"
    paginate_by = ORDERS_PAGE_SIZE

    def get_queryset(self):
        self.search_query = self.request.GET.get("q", "").strip()
        self.selected_status = self.request.GET.get("status", "all").strip().lower()
        if self.selected_status not in {"all", "pending", "completed", "cancelled"}:
            self.selected_status = "all"

        queryset = _order_queryset(self.request.user)

        if self.search_query:
            search_term = self.search_query.lstrip("#").strip()
            if search_term:
                search_filter = Q(
                    cart__cart_listings__listing__material__book__title__icontains=search_term
                )
                if search_term.isdigit():
                    search_filter |= Q(transaction_id=int(search_term))
                queryset = queryset.filter(search_filter).distinct()

        # 13.1 Tab counts reflect the active search, not the unfiltered history.
        self.base_queryset = queryset

        if self.selected_status == "pending":
            queryset = queryset.filter(
                status__in=[
                    Transaction.Status.PROPOSED,
                    Transaction.Status.SUBMITTED,
                ]
            )
        elif self.selected_status == "completed":
            queryset = queryset.filter(status=Transaction.Status.PAID)
        elif self.selected_status == "cancelled":
            queryset = queryset.filter(status=Transaction.Status.CANCELLED)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        _attach_order_display(context["orders"])

        base = self.base_queryset
        context["status_tabs"] = [
            {"key": "all", "label": "All", "count": base.count()},
            {
                "key": "pending",
                "label": "Pending",
                "count": base.filter(
                    status__in=[
                        Transaction.Status.PROPOSED,
                        Transaction.Status.SUBMITTED,
                    ]
                ).count(),
            },
            {
                "key": "completed",
                "label": "Completed",
                "count": base.filter(status=Transaction.Status.PAID).count(),
            },
            {
                "key": "cancelled",
                "label": "Cancelled",
                "count": base.filter(status=Transaction.Status.CANCELLED).count(),
            },
        ]
        context.update(
            {
                "selected_status": self.selected_status,
                "search_query": self.search_query,
                "status_choices": [
                    ("all", "All statuses"),
                    ("pending", "Pending"),
                    ("completed", "Completed"),
                    ("cancelled", "Cancelled"),
                ],
            }
        )
        return context


class OrderDetailView(LoginRequiredMixin, DetailView):
    """14. Buyer-only order detail with line items."""

    model = Transaction
    template_name = "marketplace/order_detail.html"
    context_object_name = "order"

    def get_queryset(self):
        return _order_queryset(self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        order = context["order"]
        order.status_label, order.status_tone = transaction_status(order.status)

        items = list(order.cart.cart_listings.all())
        for item in items:
            item.line_total = item.quantity * item.listing.unit_price
            item.condition_tone = condition_tone(
                item.listing.listing_condition
            )
        context["items"] = items
        return context


# =============================================================================
# Seller orders received
# =============================================================================
class SellerSalesView(LoginRequiredMixin, ListView):
    """15. Per-seller placed orders for the current seller.

    PlacedOrders is the source of truth now: the checkout procedure creates one
    row per (transaction, seller), and the database trigger promotes the parent
    Transaction to Paid after every seller confirms. A cart may contain several
    sellers' listings, so each card still filters the transaction's cart lines
    down to the current seller before computing the seller's own total.
    """

    template_name = "marketplace/seller_sales.html"
    context_object_name = "orders"
    paginate_by = ORDERS_PAGE_SIZE

    def get_queryset(self):
        self.search_query = self.request.GET.get("q", "").strip()
        raw_status = self.request.GET.get("status", "").strip().lower()
        self.selected_status = {
            "unpaid": PlacedOrder.OrderStatus.UNPAID,
            "paid": PlacedOrder.OrderStatus.PAID,
        }.get(raw_status, "")

        queryset = PlacedOrder.objects.filter(
            seller=self.request.user,
            transaction__status__in=[
                Transaction.Status.SUBMITTED,
                Transaction.Status.PAID,
            ],
        )

        if self.search_query:
            search_term = self.search_query.lstrip("#").strip()
            if search_term:
                # 15.1 Match each name token so "Maria Garcia" works as well as
                #      either name alone, then OR in book-title and order-id.
                buyer_filter = Q()
                for part in search_term.split():
                    buyer_filter &= (
                        Q(transaction__buyer__first_name__icontains=part)
                        | Q(transaction__buyer__last_name__icontains=part)
                        | Q(transaction__buyer__username__icontains=part)
                    )
                search_filter = buyer_filter | Q(
                    transaction__cart__cart_listings__listing__seller=self.request.user,
                    transaction__cart__cart_listings__listing__material__book__title__icontains=search_term,
                )
                if search_term.isdigit():
                    search_filter |= Q(transaction_id=int(search_term))
                queryset = queryset.filter(search_filter).distinct()

        if self.selected_status:
            queryset = queryset.filter(order_status=self.selected_status)

        return (
            queryset.select_related("transaction__buyer", "transaction__cart")
            .prefetch_related(
                "transaction__cart__cart_listings__listing__material__book"
            )
            .order_by("-transaction__date_time", "-transaction_id")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment_tones = {
            PlacedOrder.OrderStatus.UNPAID: "warning",
            PlacedOrder.OrderStatus.PAID: "success",
            PlacedOrder.OrderStatus.CANCELLED: "danger",
        }

        for placed_order in context["orders"]:
            seller_items = []
            seller_total = Decimal("0.00")

            for cart_listing in (
                placed_order.transaction.cart.cart_listings.all()
            ):
                if cart_listing.listing.seller_id != self.request.user.pk:
                    continue
                cart_listing.line_total = (
                    cart_listing.quantity * cart_listing.listing.unit_price
                )
                seller_items.append(cart_listing)
                seller_total += cart_listing.line_total

            placed_order.seller_items = seller_items
            placed_order.seller_total = seller_total
            placed_order.payment_status_label = (
                placed_order.get_order_status_display()
            )
            placed_order.payment_status_tone = payment_tones.get(
                placed_order.order_status,
                "neutral",
            )

        context.update(
            {
                "search_query": self.search_query,
                "selected_status": self.selected_status,
                "status_choices": [
                    ("", "All payment statuses"),
                    ("Unpaid", "Unpaid"),
                    ("Paid", "Paid"),
                ],
            }
        )
        return context


@login_required
@require_POST
def mark_placed_order_paid(request, placed_order_id):
    """15a. Confirm one seller's share as paid; the DB trigger handles the rest.

    The seller filter prevents one seller from changing another seller's row.
    Limiting the parent status to Submitted/Paid matches the Orders Received
    page and avoids reviving a cancelled transaction.
    """
    placed_order = get_object_or_404(
        PlacedOrder,
        pk=placed_order_id,
        seller=request.user,
        transaction__status__in=[
            Transaction.Status.SUBMITTED,
            Transaction.Status.PAID,
        ],
    )

    if placed_order.order_status == PlacedOrder.OrderStatus.UNPAID:
        placed_order.order_status = PlacedOrder.OrderStatus.PAID
        placed_order.save(update_fields=["order_status"])
        messages.success(
            request,
            f"Order #{placed_order.transaction_id} marked as paid.",
        )
    elif placed_order.order_status == PlacedOrder.OrderStatus.PAID:
        messages.info(request, "This order is already marked as paid.")
    else:
        messages.error(request, "This order cannot be marked as paid.")

    return redirect("marketplace:seller_sales")


@login_required
@require_POST
def mark_placed_order_unpaid(request, placed_order_id):
    """15b. Reverse one seller's payment confirmation.

    Only the seller who owns the row may reverse it. The new database trigger
    reopens the parent Transaction from Paid to Submitted when this seller's
    share becomes Unpaid; Python never writes Transaction.status.
    """
    placed_order = get_object_or_404(
        PlacedOrder,
        pk=placed_order_id,
        seller=request.user,
        transaction__status__in=[
            Transaction.Status.SUBMITTED,
            Transaction.Status.PAID,
        ],
    )

    if placed_order.order_status == PlacedOrder.OrderStatus.PAID:
        placed_order.order_status = PlacedOrder.OrderStatus.UNPAID
        placed_order.save(update_fields=["order_status"])
        messages.success(
            request,
            f"Order #{placed_order.transaction_id} marked as unpaid.",
        )
    elif placed_order.order_status == PlacedOrder.OrderStatus.UNPAID:
        messages.info(request, "This order is already marked as unpaid.")
    else:
        messages.error(request, "This order cannot be marked as unpaid.")

    return redirect("marketplace:seller_sales")
