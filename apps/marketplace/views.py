from django.shortcuts import render

# 1. 11/4 Temporary homepage view
def home(request):
    # minimal view for testing deployment
    return render(request, 'marketplace/home.html')