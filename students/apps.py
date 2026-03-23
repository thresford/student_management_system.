from django.apps import AppConfig
import sys


class StudentsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'students'
    verbose_name = 'Student Management System'

    def ready(self):
        # Only initialize data structures during normal server operation, not during migrations
        if 'migrate' in sys.argv or 'makemigrations' in sys.argv:
            return

        try:
            # Import here to avoid circular imports
            from .data_structures import data_structure_manager
            from .models import Student

            # Initialize data structures with existing students
            students = Student.objects.all()
            data_structure_manager.initialize_from_db(students)
        except Exception as e:
            # Table might not exist yet, that's ok
            pass