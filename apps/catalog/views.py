from django.http import HttpResponse

def course_list(request):
    return HttpResponse("<h1>Placeholder: Course List</h1>")

def course_detail(request, course_id):
    return HttpResponse(f"<h1>Placeholder: Course Detail for ID {course_id}</h1>")

def material_list(request):
    return HttpResponse("<h1>Placeholder: Material List</h1>")