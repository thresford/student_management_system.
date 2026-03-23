from django.core.management.base import BaseCommand
from students.models import Student
import random
from faker import Faker

fake = Faker()


class Command(BaseCommand):
    help = 'Populate database with sample student data'

    def handle(self, *args, **kwargs):
        programs = ['CS', 'ENG', 'BUS', 'MED', 'LAW', 'EDU', 'ART', 'SCI']
        years = [1, 2, 3, 4, 5]

        for i in range(50):
            student = Student.objects.create(
                student_id=f"STU{2024}{i + 1:04d}",
                name=fake.name(),
                email=fake.email(),
                phone=fake.phone_number()[:15],
                program=random.choice(programs),
                year=random.choice(years),
                gpa=round(random.uniform(2.0, 4.0), 2),
                address=fake.address(),
                date_of_birth=fake.date_of_birth(minimum_age=18, maximum_age=30),
                is_active=random.choice([True, False])
            )
            self.stdout.write(self.style.SUCCESS(f'Created student: {student.name}'))

        self.stdout.write(self.style.SUCCESS('Successfully populated database with 50 students'))