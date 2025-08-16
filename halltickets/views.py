from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView, TemplateView
from django.urls import reverse_lazy
from django.contrib import messages
from django.db.models import Q, Count
from django.http import HttpResponse, JsonResponse, FileResponse
from django.template.loader import render_to_string
from django.utils import timezone
from django.core.exceptions import PermissionDenied
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from accounts.views import AdminRequiredMixin
from students.models import Student
from exams.models import Exam, StudentExamRegistration
from .models import (HallTicket, HallTicketTemplate, HallTicketBatch, 
                    HallTicketHistory, HallTicketSettings)
from .forms import HallTicketGenerationForm, HallTicketTemplateForm, HallTicketSettingsForm
from .utils import generate_hall_ticket_pdf, send_hall_ticket_email
import uuid
import os
from io import BytesIO
from threading import Thread

class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Dashboard statistics
        context.update({
            'total_students': Student.objects.count(),
            'active_students': Student.objects.filter(is_active=True).count(),
            'total_exams': Exam.objects.count(),
            'upcoming_exams': Exam.objects.filter(
                start_date__gte=timezone.now().date(),
                status='scheduled'
            ).count(),
            'total_hall_tickets': HallTicket.objects.count(),
            'generated_hall_tickets': HallTicket.objects.filter(status='generated').count(),
            'recent_hall_tickets': HallTicket.objects.select_related(
                'student', 'exam'
            ).order_by('-created_at')[:5],
            'recent_exams': Exam.objects.order_by('-created_at')[:5],
        })
        
        return context

class HallTicketListView(LoginRequiredMixin, ListView):
    model = HallTicket
    template_name = 'halltickets/hallticket_list.html'
    context_object_name = 'hall_tickets'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = HallTicket.objects.select_related(
            'student', 'exam', 'generated_by'
        )
        
        # Search functionality
        search_query = self.request.GET.get('search')
        if search_query:
            queryset = queryset.filter(
                Q(student__roll_number__icontains=search_query) |
                Q(student__first_name__icontains=search_query) |
                Q(student__last_name__icontains=search_query) |
                Q(exam__title__icontains=search_query) |
                Q(ticket_number__icontains=search_query)
            )
        
        # Filter by exam
        exam_id = self.request.GET.get('exam')
        if exam_id:
            queryset = queryset.filter(exam_id=exam_id)
        
        # Filter by status
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset.order_by('-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'exams': Exam.objects.all(),
            'status_choices': HallTicket.GENERATION_STATUS_CHOICES,
            'search_query': self.request.GET.get('search', ''),
            'selected_exam': self.request.GET.get('exam', ''),
            'selected_status': self.request.GET.get('status', ''),
        })
        return context

class HallTicketGenerationView(LoginRequiredMixin, TemplateView):
    template_name = 'halltickets/generation_form.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'exams': Exam.objects.filter(status__in=['scheduled', 'ongoing']),
            'form': HallTicketGenerationForm(),
        })
        return context

class SingleHallTicketGenerateView(LoginRequiredMixin, TemplateView):
    def post(self, request, student_id, exam_id):
        try:
            student = get_object_or_404(Student, id=student_id)
            exam = get_object_or_404(Exam, id=exam_id)
            
            # Check if student is registered for the exam
            try:
                registration = StudentExamRegistration.objects.get(
                    student=student, exam=exam
                )
            except StudentExamRegistration.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'message': 'Student is not registered for this exam'
                })
            
            # Check if hall ticket already exists
            hall_ticket, created = HallTicket.objects.get_or_create(
                student=student,
                exam=exam,
                defaults={
                    'registration': registration,
                    'created_by': request.user,
                }
            )
            
            if not created and hall_ticket.status == 'generated':
                return JsonResponse({
                    'success': False,
                    'message': 'Hall ticket already generated for this student'
                })
            
            # Generate PDF
            success = generate_hall_ticket_pdf(hall_ticket, request.user)
            
            if success:
                # Log the generation
                HallTicketHistory.objects.create(
                    hall_ticket=hall_ticket,
                    action='generated',
                    user=request.user,
                    ip_address=request.META.get('REMOTE_ADDR'),
                    user_agent=request.META.get('HTTP_USER_AGENT', ''),
                    notes=f'Single hall ticket generated'
                )
                
                return JsonResponse({
                    'success': True,
                    'message': 'Hall ticket generated successfully',
                    'download_url': hall_ticket.pdf_file.url if hall_ticket.pdf_file else None
                })
            else:
                return JsonResponse({
                    'success': False,
                    'message': 'Failed to generate hall ticket PDF'
                })
                
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error: {str(e)}'
            })

class BulkHallTicketGenerateView(LoginRequiredMixin, TemplateView):
    def post(self, request, exam_id):
        try:
            exam = get_object_or_404(Exam, id=exam_id)
            student_ids = request.POST.getlist('student_ids')
            
            if not student_ids:
                return JsonResponse({
                    'success': False,
                    'message': 'No students selected'
                })
            
            # Create batch record
            batch = HallTicketBatch.objects.create(
                exam=exam,
                name=f"Bulk Generation - {timezone.now().strftime('%Y%m%d_%H%M%S')}",
                total_tickets=len(student_ids),
                created_by=request.user
            )
            
            # Start background task for generation
            thread = Thread(
                target=self._generate_bulk_hall_tickets,
                args=(batch, student_ids, request.user)
            )
            thread.start()
            
            return JsonResponse({
                'success': True,
                'message': 'Bulk generation started',
                'batch_id': str(batch.batch_id)
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error: {str(e)}'
            })
    
    def _generate_bulk_hall_tickets(self, batch, student_ids, user):
        """Background task for bulk hall ticket generation"""
        try:
            for student_id in student_ids:
                try:
                    student = Student.objects.get(id=student_id)
                    
                    # Check registration
                    try:
                        registration = StudentExamRegistration.objects.get(
                            student=student, exam=batch.exam
                        )
                    except StudentExamRegistration.DoesNotExist:
                        batch.failed_tickets += 1
                        batch.error_log += f"Student {student.roll_number}: Not registered\n"
                        continue
                    
                    # Create or get hall ticket
                    hall_ticket, created = HallTicket.objects.get_or_create(
                        student=student,
                        exam=batch.exam,
                        defaults={
                            'registration': registration,
                            'created_by': user,
                        }
                    )
                    
                    # Generate PDF
                    success = generate_hall_ticket_pdf(hall_ticket, user)
                    
                    if success:
                        batch.completed_tickets += 1
                        
                        # Log generation
                        HallTicketHistory.objects.create(
                            hall_ticket=hall_ticket,
                            action='generated',
                            user=user,
                            notes=f'Bulk generation - Batch {batch.batch_id}'
                        )
                    else:
                        batch.failed_tickets += 1
                        batch.error_log += f"Student {student.roll_number}: PDF generation failed\n"
                
                except Exception as e:
                    batch.failed_tickets += 1
                    batch.error_log += f"Student ID {student_id}: {str(e)}\n"
                
                # Update batch status
                batch.save()
            
            # Mark batch as completed
            if batch.failed_tickets == 0:
                batch.status = 'completed'
            elif batch.completed_tickets > 0:
                batch.status = 'partial'
            else:
                batch.status = 'failed'
            
            batch.mark_as_completed()
            
        except Exception as e:
            batch.status = 'failed'
            batch.error_log += f"Batch error: {str(e)}\n"
            batch.save()

class HallTicketDownloadView(LoginRequiredMixin, DetailView):
    def get(self, request, ticket_id):
        try:
            hall_ticket = get_object_or_404(HallTicket, ticket_id=ticket_id)
            
            # Check permissions (students can only download their own tickets)
            if not request.user.is_admin and not request.user.is_teacher:
                # Add logic for student access if needed
                if hasattr(request.user, 'student') and request.user.student != hall_ticket.student:
                    raise PermissionDenied
            
            if not hall_ticket.pdf_file:
                messages.error(request, 'Hall ticket PDF not found.')
                return redirect('halltickets:hallticket_list')
            
            # Increment download count
            hall_ticket.increment_download_count()
            
            # Log download
            HallTicketHistory.objects.create(
                hall_ticket=hall_ticket,
                action='downloaded',
                user=request.user,
                ip_address=request.META.get('REMOTE_ADDR'),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
            )
            
            # Serve file
            response = FileResponse(
                hall_ticket.pdf_file.open('rb'),
                content_type='application/pdf'
            )
            response['Content-Disposition'] = f'attachment; filename="hall_ticket_{hall_ticket.student.roll_number}.pdf"'
            
            return response
            
        except Exception as e:
            messages.error(request, f'Error downloading hall ticket: {str(e)}')
            return redirect('halltickets:hallticket_list')

class HallTicketPreviewView(LoginRequiredMixin, TemplateView):
    template_name = 'halltickets/preview.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        student_id = kwargs.get('student_id')
        exam_id = kwargs.get('exam_id')
        
        student = get_object_or_404(Student, id=student_id)
        exam = get_object_or_404(Exam, id=exam_id)
        
        try:
            registration = StudentExamRegistration.objects.get(
                student=student, exam=exam
            )
        except StudentExamRegistration.DoesNotExist:
            messages.error(self.request, 'Student is not registered for this exam.')
            return context
        
        # Get or create hall ticket for preview
        hall_ticket, created = HallTicket.objects.get_or_create(
            student=student,
            exam=exam,
            defaults={
                'registration': registration,
                'status': 'pending'
            }
        )
        
        # Get settings and template
        settings = HallTicketSettings.objects.first()
        template = HallTicketTemplate.objects.filter(is_default=True).first()
        
        context.update({
            'student': student,
            'exam': exam,
            'hall_ticket': hall_ticket,
            'registration': registration,
            'settings': settings,
            'template': template,
            'exam_subjects': exam.exam_subjects.all().order_by('exam_date', 'start_time'),
        })
        
        return context

class HallTicketHistoryView(LoginRequiredMixin, ListView):
    model = HallTicketHistory
    template_name = 'halltickets/history.html'
    context_object_name = 'history_records'
    paginate_by = 50
    
    def get_queryset(self):
        return HallTicketHistory.objects.select_related(
            'hall_ticket__student', 'hall_ticket__exam', 'user'
        ).order_by('-timestamp')

class BatchStatusView(LoginRequiredMixin, DetailView):
    model = HallTicketBatch
    template_name = 'halltickets/batch_status.html'
    context_object_name = 'batch'
    slug_field = 'batch_id'
    slug_url_kwarg = 'batch_id'

class TemplateListView(AdminRequiredMixin, ListView):
    model = HallTicketTemplate
    template_name = 'halltickets/template_list.html'
    context_object_name = 'templates'

class TemplateCreateView(AdminRequiredMixin, CreateView):
    model = HallTicketTemplate
    form_class = HallTicketTemplateForm
    template_name = 'halltickets/template_form.html'
    success_url = reverse_lazy('halltickets:template_list')

class TemplateUpdateView(AdminRequiredMixin, UpdateView):
    model = HallTicketTemplate
    form_class = HallTicketTemplateForm
    template_name = 'halltickets/template_form.html'
    success_url = reverse_lazy('halltickets:template_list')

class HallTicketSettingsView(AdminRequiredMixin, TemplateView):
    template_name = 'halltickets/settings.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        settings, created = HallTicketSettings.objects.get_or_create()
        context['form'] = HallTicketSettingsForm(instance=settings)
        return context
    
    def post(self, request, *args, **kwargs):
        settings, created = HallTicketSettings.objects.get_or_create()
        form = HallTicketSettingsForm(request.POST, request.FILES, instance=settings)
        
        if form.is_valid():
            form.save()
            messages.success(request, 'Settings updated successfully!')
            return redirect('halltickets:settings')
        
        return self.render_to_response({'form': form})