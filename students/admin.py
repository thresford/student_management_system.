from django.contrib import admin
from .models import Student

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['student_id', 'name', 'program', 'year', 'created_at']
    list_filter = ['program', 'year']
    search_fields = ['student_id', 'name']