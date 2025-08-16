from django.urls import path
from . import views

app_name = 'exams'

urlpatterns = [
    path('', views.ExamListView.as_view(), name='exam_list'),
    path('create/', views.ExamCreateView.as_view(), name='exam_create'),
    path('<int:pk>/', views.ExamDetailView.as_view(), name='exam_detail'),
    path('<int:pk>/edit/', views.ExamUpdateView.as_view(), name='exam_edit'),
    path('<int:pk>/delete/', views.ExamDeleteView.as_view(), name='exam_delete'),
    path('<int:pk>/subjects/', views.ExamSubjectListView.as_view(), name='exam_subjects'),
    path('<int:pk>/subjects/add/', views.ExamSubjectCreateView.as_view(), name='exam_subject_add'),
    path('<int:pk>/registrations/', views.ExamRegistrationListView.as_view(), name='exam_registrations'),
    path('<int:pk>/register-students/', views.BulkStudentRegistrationView.as_view(), name='bulk_register'),
    path('subjects/', views.SubjectListView.as_view(), name='subject_list'),
    path('subjects/create/', views.SubjectCreateView.as_view(), name='subject_create'),
]