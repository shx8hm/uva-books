from django.urls import path
from . import views

app_name = 'marketplace'

urlpatterns = [
    # Homepage / Browse Listings (search, sort, filter by material attributes)
    # Proposal Page 2, Section 4a
    path('', views.home, name='home'), 
    
    # My Listings (Seller's view)
    # Proposal Page 3, Section 2b
    path('listings/my/', views.my_listings, name='my_listings'),
    
    # Create/Edit/Delete Listing
    # Proposal Page 3, Section 2e
    path('listings/create/', views.listing_create, name='listing_create'),
    path('listings/<int:pk>/edit/', views.listing_edit, name='listing_edit'),
    path('listings/<int:pk>/delete/', views.listing_delete, name='listing_delete'),
    
    # View Listing Detail (Buyer's view)
    # Proposal Page 3, Section 2d
    path('listings/<int:pk>/', views.listing_detail, name='listing_detail'),
    
    # Cart (Add, Remove, View)
    # Proposal Page 3, Section 3
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:listing_id>/', views.cart_add, name='cart_add'),
    path('cart/remove/<int:listing_id>/', views.cart_remove, name='cart_remove'),
    
    # Checkout (Triggers the stored procedure)
    # Proposal Page 3, Section 3c
    path('checkout/', views.checkout, name='checkout'),
    
    # My Orders (Transaction history)
    # Proposal Page 3, Section 6b
    path('orders/', views.order_history, name='order_history'),
]