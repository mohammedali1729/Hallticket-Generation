from django.urls import path
from . import views

app_name = 'halltickets'

urlpatterns = [
    path('', views.HallTicketListView.as_view(), name='hallticket_list'),
    path('generate/', views.HallTicketGenerationView.as_view(), name='generate_halltickets'),
    path('generate/single/<int:student_id>/<int:exam_id>/', views.SingleHallTicketGenerateView.as_view(), name='generate_single'),
    path('generate/bulk/<int:exam_id>/', views.BulkHallTicketGenerateView.as_view(), name='generate_bulk'),
    path('download/<uuid:ticket_id>/', views.HallTicketDownloadView.as_view(), name='download'),
    path('preview/<int:student_id>/<int:exam_id>/', views.HallTicketPreviewView.as_view(), name='preview'),
    path('history/', views.HallTicketHistoryView.as_view(), name='history'),
    path('batch/<uuid:batch_id>/', views.BatchStatusView.as_view(), name='batch_status'),
    path('templates/', views.TemplateListView.as_view(), name='template_list'),
    path('templates/create/', views.TemplateCreateView.as_view(), name='template_create'),
    path('templates/<int:pk>/edit/', views.TemplateUpdateView.as_view(), name='template_edit'),
    path('settings/', views.HallTicketSettingsView.as_view(), name='settings'),
]