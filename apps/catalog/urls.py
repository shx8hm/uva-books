from django.urls import path
from . import views

app_name = 'catalog'

urlpatterns = [
    # View List of Courses (search/sort by subject and number)
    # Proposal Page 3, Section 4a
    path('courses/', views.course_list, name='course_list'),
    
    # View Course Details (subject, number, description, list of required materials)
    # Proposal Page 3, Section 4b
    path('courses/<int:course_id>/', views.course_detail, name='course_detail'),
    
    # Optional: Material Search
    path('materials/', views.material_list, name='material_list'),
]