from django.shortcuts import render
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required

# 1. 11/4 Temporary homepage view
def home(request):
    # minimal view for testing deployment
    return render(request, 'marketplace/home.html')

@login_required
def my_listings(request):
    return HttpResponse("<h1>Placeholder: My Listings</h1>")

@login_required
def listing_create(request):
    return HttpResponse("<h1>Placeholder: Create Listing</h1>")

@login_required
def listing_edit(request, pk):
    return HttpResponse(f"<h1>Placeholder: Edit Listing {pk}</h1>")

@login_required
def listing_delete(request, pk):
    return HttpResponse(f"<h1>Placeholder: Delete Listing {pk}</h1>")

def listing_detail(request, pk):
    return HttpResponse(f"<h1>Placeholder: Listing Detail {pk}</h1>")

@login_required
def cart_view(request):
    return HttpResponse("<h1>Placeholder: View Cart</h1>")

@login_required
def cart_add(request, listing_id):
    return HttpResponse(f"<h1>Placeholder: Added to Cart {listing_id}</h1>")

@login_required
def cart_remove(request, listing_id):
    return HttpResponse(f"<h1>Placeholder: Removed from Cart {listing_id}</h1>")

@login_required
def checkout(request):
    return HttpResponse("<h1>Placeholder: Checkout</h1>")

@login_required
def order_history(request):
    return HttpResponse("<h1>Placeholder: Order History</h1>")