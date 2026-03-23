from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from .models import Student
from .forms import StudentForm, SearchForm
from .data_structures import student_data_structures
import time


def ensure_data_structures_initialized():
    """Ensure in-memory structures are always loaded from DB."""
    student_data_structures.initialize_from_db()


def confirm_student_registration(student_id, processed_names):
    """
    Persist registration confirmation and add student to the linked list.
    Safe if the row is already confirmed (no duplicate linked-list insert).
    """
    student = Student.objects.filter(student_id=student_id).first()
    if not student:
        return
    if not student.registration_confirmed:
        student.registration_confirmed = True
        student.save(update_fields=['registration_confirmed'])
        student_data_structures.linked_list.add(student)
    processed_names.append(student.name)


def index(request):
    """Home page"""
    ensure_data_structures_initialized()

    recent_students = Student.objects.filter(registration_confirmed=True).order_by('-created_at')[:5]
    total_students = Student.objects.count()
    registered_students = Student.objects.filter(registration_confirmed=True).count()
    pending_registrations = Student.objects.filter(registration_confirmed=False).count()

    context = {
        'recent_students': recent_students,
        'total_students': total_students,
        'registered_students': registered_students,
        'pending_registrations': pending_registrations,
        'linked_list_size': student_data_structures.get_linked_list_size(),
        'queue_size': student_data_structures.get_queue_size(),
        'undo_stack_size': student_data_structures.undo_stack.size(),
    }
    return render(request, 'students/index.html', context)


def student_list(request):
    """Display all students"""
    ensure_data_structures_initialized()
    # Keep this list consistent with "Recently Registered Students":
    # only confirmed registrations are shown here.
    students = Student.objects.filter(registration_confirmed=True)

    search_query = request.GET.get('search', '')
    if search_query:
        students = students.filter(
            Q(name__icontains=search_query) |
            Q(student_id__icontains=search_query)
        )

    paginator = Paginator(students, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'students': page_obj,
        'search_query': search_query,
    }
    return render(request, 'students/student_list.html', context)


def student_detail(request, student_id):
    """Display student details"""
    ensure_data_structures_initialized()
    student = get_object_or_404(Student, student_id=student_id)
    return render(request, 'students/student_detail.html', {'student': student})


def add_student(request):
    """Add new student"""
    ensure_data_structures_initialized()
    if request.method == 'POST':
        form = StudentForm(request.POST)
        if form.is_valid():
            student = form.save(commit=False)
            student.registration_confirmed = False
            student.save()

            # Queue (FIFO) holds registration requests; linked list gets the record after confirmation
            student_data_structures.enqueue_registration(student.student_id)

            messages.success(
                request,
                f'Record for {student.name} saved. Confirm processing in the Queue to complete registration.',
            )
            messages.info(request, 'The student is in the registration queue until you confirm.')
            return redirect('queue_management')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = StudentForm()

    return render(request, 'students/add_student.html', {'form': form})


def update_student(request, student_id):
    """Update student information"""
    ensure_data_structures_initialized()
    student = get_object_or_404(Student, student_id=student_id)

    if request.method == 'POST':
        old_student_id = student.student_id
        form = StudentForm(request.POST, instance=student)
        if form.is_valid():
            updated_student = form.save()

            if updated_student.registration_confirmed:
                student_data_structures.linked_list.remove(old_student_id)
                student_data_structures.linked_list.add(updated_student)
            else:
                if old_student_id != updated_student.student_id:
                    student_data_structures.remove_registration_id(old_student_id)
                    student_data_structures.enqueue_registration(updated_student.student_id)

            messages.success(request, f'Student {updated_student.name} updated successfully!')
            return redirect('student_detail', student_id=updated_student.student_id)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = StudentForm(instance=student)

    return render(request, 'students/update_student.html', {'form': form, 'student': student})


def delete_student(request, student_id):
    """Delete student with undo capability"""
    ensure_data_structures_initialized()
    student = get_object_or_404(Student, student_id=student_id)

    if request.method == 'POST':
        try:
            student_name = student.name

            # Store in data structures stack and remove from others
            student_data_structures.delete_student(student)

            # Delete from database
            student.delete()

            messages.success(request, f'Student {student_name} has been deleted.')
            messages.info(request, 'You can undo this action using the Undo button.')
            return redirect('student_list')

        except Exception as e:
            messages.error(request, f'Error deleting student: {str(e)}')
            return redirect('student_detail', student_id=student.student_id)

    return render(request, 'students/confirm_delete.html', {'student': student})


def undo_delete(request):
    """Undo last delete operation"""
    ensure_data_structures_initialized()
    deleted_data = student_data_structures.undo_delete()

    if deleted_data:
        try:
            # Restore student to database
            student = Student.objects.create(
                student_id=deleted_data['student_id'],
                name=deleted_data['name'],
                program=deleted_data['program'],
                year=deleted_data['year'],
                registration_confirmed=deleted_data.get('registration_confirmed', True),
            )

            if student.registration_confirmed:
                student_data_structures.linked_list.add(student)
            else:
                student_data_structures.enqueue_registration(student.student_id)

            messages.success(request, f'Student {student.name} has been restored!')
        except Exception as e:
            messages.error(request, f'Error restoring student: {str(e)}')
    else:
        messages.info(request, 'Nothing to undo.')

    return redirect('student_list')


def search_student(request):
    """Search for students (linked list for exact ID, DB for filters)."""
    ensure_data_structures_initialized()
    students = []
    search_performed = False
    search_method = ""
    search_time = 0

    if request.method == 'POST':
        form = SearchForm(request.POST)
        if form.is_valid():
            search_performed = True
            student_id = form.cleaned_data.get('student_id')
            name = form.cleaned_data.get('name')
            program = form.cleaned_data.get('program')
            year = form.cleaned_data.get('year')

            # If searching by exact ID only, use linked list traversal
            if student_id and not name and not program and not year:
                start_time = time.time()
                student = student_data_structures.search_by_id(student_id)
                if not student:
                    student = Student.objects.filter(student_id=student_id).first()
                search_time = (time.time() - start_time) * 1000

                if student:
                    students = [student]
                    search_method = f"Linked List / DB lookup - {search_time:.3f} ms"
                    messages.success(request, 'Student found.')
                else:
                    search_method = f"Not Found ({search_time:.3f} ms)"
                    messages.warning(request, 'Student not found.')
            else:
                # Complex search using database
                start_time = time.time()
                query = Q()
                if student_id:
                    query &= Q(student_id__icontains=student_id)
                if name:
                    query &= Q(name__icontains=name)
                if program:
                    query &= Q(program=program)
                if year:
                    query &= Q(year=year)

                if query:
                    students = Student.objects.filter(query)
                    search_time = (time.time() - start_time) * 1000
                    search_method = f"Database Query - {search_time:.3f} ms"

    else:
        form = SearchForm()

    context = {
        'form': form,
        'students': students,
        'search_performed': search_performed,
        'search_method': search_method,
    }
    return render(request, 'students/search_student.html', context)


def process_registration_queue(request):
    """Legacy endpoint for queue processing."""
    if request.method != 'POST':
        messages.info(request, 'Open the Queue page to confirm processing.')
        return redirect('queue_management')

    ensure_data_structures_initialized()
    processed_names = []
    count = 0
    while not student_data_structures.registration_queue.is_empty() and count < 5:
        sid = student_data_structures.process_queue()
        if sid:
            confirm_student_registration(sid, processed_names)
            count += 1

    if processed_names:
        messages.success(request, f'Processed {len(processed_names)} registration(s).')
        messages.info(request, 'Processed: ' + ', '.join(processed_names))
    else:
        messages.info(request, 'No pending registrations in the Queue.')

    return redirect('queue_management')


def queue_management(request):
    """Queue page with explicit confirmation before processing."""
    ensure_data_structures_initialized()

    if request.method == 'POST':
        action = request.POST.get('action', 'next')
        confirmed = request.POST.get('confirm_process') == 'on'

        if not confirmed:
            messages.warning(request, 'Please confirm queue processing first.')
            return redirect('queue_management')

        processed_names = []
        if action == 'all':
            while not student_data_structures.registration_queue.is_empty():
                sid = student_data_structures.process_queue()
                if sid:
                    confirm_student_registration(sid, processed_names)
        else:
            sid = student_data_structures.process_queue()
            if sid:
                confirm_student_registration(sid, processed_names)

        if processed_names:
            messages.success(request, f'Processed {len(processed_names)} queued student(s).')
            messages.info(request, 'Processed: ' + ', '.join(processed_names))
        else:
            messages.info(request, 'No pending registrations in the Queue.')

        return redirect('queue_management')

    queue_ids = list(student_data_structures.registration_queue.get_all())
    queue_items = []
    for sid in queue_ids:
        row = Student.objects.filter(student_id=sid).first()
        if row:
            queue_items.append(row)

    context = {
        'queue_items': queue_items,
        'queue_size': student_data_structures.get_queue_size(),
    }
    return render(request, 'students/queue_management.html', context)


def data_structures_demo(request):
    """Data structures demo page"""
    ensure_data_structures_initialized()

    context = {
        'linked_list_size': student_data_structures.get_linked_list_size(),
        'undo_stack_size': student_data_structures.undo_stack.size(),
        'queue_size': student_data_structures.get_queue_size(),
    }
    return render(request, 'students/data_structures_demo.html', context)