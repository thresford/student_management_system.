from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('students/', views.student_list, name='student_list'),
    path('student/<str:student_id>/', views.student_detail, name='student_detail'),
    path('add/', views.add_student, name='add_student'),
    path('update/<str:student_id>/', views.update_student, name='update_student'),
    path('delete/<str:student_id>/', views.delete_student, name='delete_student'),
    path('undo/', views.undo_delete, name='undo_delete'),
    path('search/', views.search_student, name='search_student'),
    path('queue/', views.queue_management, name='queue_management'),
    path('process-queue/', views.process_registration_queue, name='process_queue'),
    path('data-structures/', views.data_structures_demo, name='data_structures_demo'),
]