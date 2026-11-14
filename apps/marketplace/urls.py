# =============================================================================
# AI Citation
# Description: Marketplace routes: landing, browse, seller listings + CSV,
#              listing CRUD/detail/message, cart/checkout, buyer orders and
#              per-seller Orders Received payment confirmation and reversal.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-08;
#                  updated 2026-11-14 for PlacedOrders payment tracking.
# Prompt Summary: "Phase 4 + seller fulfillment: wire /listings/browse/,
#                  /listings/my/, listing CRUD/detail, cart/checkout, orders
#                  and /sales/. Phase 4 update: /sales/mark-paid/<id>/ and
#                  /sales/mark-unpaid/<id>/."
# =============================================================================

from django.urls import path

from . import views

app_name = 'marketplace'

urlpatterns = [
    # Homepage / landing (public grid moved to /listings/browse/).
    path('', views.home, name='home'),

    # Browse Listings (public; excludes the signed-in user's own rows).
    path('listings/browse/', views.BrowseListView.as_view(), name='browse'),

    # My Listings (Seller's view) + filtered CSV export.
    path('listings/my/', views.MyListingsView.as_view(), name='my_listings'),
    path('listings/my/export/', views.my_listings_csv, name='my_listings_csv'),

    # Create/Edit/Delete Listing.
    path('listings/create/', views.ListingCreateView.as_view(), name='listing_create'),
    path('listings/<int:pk>/edit/', views.ListingUpdateView.as_view(), name='listing_edit'),
    path('listings/<int:pk>/delete/', views.ListingDeleteView.as_view(), name='listing_delete'),

    # Start a conversation from the listing detail modal.
    path('listings/<int:pk>/message/', views.listing_message, name='listing_message'),

    # View Listing Detail (Buyer's view).
    path('listings/<int:pk>/', views.listing_detail, name='listing_detail'),

    # Cart (Add, Remove, View).
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:listing_id>/', views.cart_add, name='cart_add'),
    path('cart/remove/<int:listing_id>/', views.cart_remove, name='cart_remove'),

    # Checkout (POST; invokes the checkout_cart stored procedure).
    path('checkout/', views.checkout, name='checkout'),

    # My Orders (buyer transaction history) + detail.
    path('orders/', views.OrderListView.as_view(), name='order_history'),
    path('orders/<int:pk>/', views.OrderDetailView.as_view(), name='order_detail'),

    # Seller orders received (per-seller PlacedOrders rows).
    path('sales/', views.SellerSalesView.as_view(), name='seller_sales'),

    # POST-only payment status changes for one seller's PlacedOrder.
    path(
        'sales/mark-paid/<int:placed_order_id>/',
        views.mark_placed_order_paid,
        name='mark_placed_order_paid',
    ),
    path(
        'sales/mark-unpaid/<int:placed_order_id>/',
        views.mark_placed_order_unpaid,
        name='mark_placed_order_unpaid',
    ),
]
