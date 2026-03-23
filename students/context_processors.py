from .models import Student

def stats_processor(request):
    total_students = Student.objects.count()
    return {
        'total_students': total_students,
        'active_students': total_students,
        'avg_gpa': 0,
        'current_year': 2024,
    }
