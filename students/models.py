from django.db import models


class Student(models.Model):
    PROGRAM_CHOICES = [
        ('CS', 'Computer Science'),
        ('ENG', 'Engineering'),
        ('BUS', 'Business Administration'),
        ('MED', 'Medicine'),
        ('LAW', 'Law'),
        ('EDU', 'Education'),
        ('ART', 'Arts'),
        ('SCI', 'Sciences'),
    ]

    YEAR_CHOICES = [
        (1, 'First Year'),
        (2, 'Second Year'),
        (3, 'Third Year'),
        (4, 'Fourth Year'),
        (5, 'Fifth Year'),
    ]

    student_id = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    program = models.CharField(max_length=3, choices=PROGRAM_CHOICES)
    year = models.IntegerField(choices=YEAR_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    # False until registration is confirmed via the Queue (FIFO processing)
    registration_confirmed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} ({self.student_id})"

    def get_program_display(self):
        return dict(self.PROGRAM_CHOICES).get(self.program, self.program)

    def get_year_display(self):
        return dict(self.YEAR_CHOICES).get(self.year, self.year)