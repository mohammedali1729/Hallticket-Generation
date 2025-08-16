from django.db import models
from django.utils import timezone
from students.models import Student
from exams.models import Exam, StudentExamRegistration
import uuid

class HallTicketTemplate(models.Model):
    name = models.CharField(max_length=100)
    html_template = models.TextField()
    css_styles = models.TextField(blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if self.is_default:
            # Ensure only one template is default
            HallTicketTemplate.objects.filter(is_default=True).update(is_default=False)
        super().save(*args, **kwargs)

class HallTicket(models.Model):
    GENERATION_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('generated', 'Generated'),
        ('sent', 'Sent'),
        ('failed', 'Failed'),
    ]
    
    ticket_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)
    registration = models.ForeignKey(StudentExamRegistration, on_delete=models.CASCADE)
    
    # Generation details
    generated_at = models.DateTimeField(null=True, blank=True)
    generated_by = models.ForeignKey(
        'accounts.CustomUser', 
        on_delete=models.SET_NULL, 
        null=True, 
        related_name='generated_hall_tickets'
    )
    
    # File and template
    pdf_file = models.FileField(upload_to='hall_tickets/', blank=True, null=True)
    template_used = models.ForeignKey(HallTicketTemplate, on_delete=models.SET_NULL, null=True)
    
    # Status tracking
    status = models.CharField(max_length=15, choices=GENERATION_STATUS_CHOICES, default='pending')
    download_count = models.IntegerField(default=0)
    last_downloaded_at = models.DateTimeField(null=True, blank=True)
    
    # Additional data for hall ticket
    seat_number = models.CharField(max_length=20, blank=True)
    exam_center = models.ForeignKey('exams.ExamCenter', on_delete=models.SET_NULL, null=True, blank=True)
    exam_hall = models.ForeignKey('exams.ExamHall', on_delete=models.SET_NULL, null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Hall Ticket - {self.student.roll_number} ({self.exam.title})"
    
    @property
    def ticket_number(self):
        return f"HT{self.exam.id:04d}{self.student.id:06d}"
    
    def mark_as_generated(self, user):
        self.status = 'generated'
        self.generated_at = timezone.now()
        self.generated_by = user
        self.save()
    
    def increment_download_count(self):
        self.download_count += 1
        self.last_downloaded_at = timezone.now()
        self.save()
    
    class Meta:
        unique_together = ['student', 'exam']
        ordering = ['-created_at']

class HallTicketBatch(models.Model):
    """For tracking bulk hall ticket generations"""
    BATCH_STATUS_CHOICES = [
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('partial', 'Partially Completed'),
    ]
    
    batch_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    
    # Processing details
    total_tickets = models.IntegerField(default=0)
    completed_tickets = models.IntegerField(default=0)
    failed_tickets = models.IntegerField(default=0)
    
    # Status and timing
    status = models.CharField(max_length=15, choices=BATCH_STATUS_CHOICES, default='processing')
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # User who initiated the batch
    created_by = models.ForeignKey('accounts.CustomUser', on_delete=models.SET_NULL, null=True)
    
    # Error log for debugging
    error_log = models.TextField(blank=True)
    
    def __str__(self):
        return f"Batch: {self.name} ({self.exam.title})"
    
    @property
    def progress_percentage(self):
        if self.total_tickets == 0:
            return 0
        return (self.completed_tickets / self.total_tickets) * 100
    
    def mark_as_completed(self):
        self.status = 'completed'
        self.completed_at = timezone.now()
        self.save()
    
    class Meta:
        ordering = ['-started_at']

class HallTicketHistory(models.Model):
    """Audit log for hall ticket operations"""
    ACTION_CHOICES = [
        ('generated', 'Generated'),
        ('downloaded', 'Downloaded'),
        ('sent', 'Sent via Email'),
        ('regenerated', 'Regenerated'),
        ('deleted', 'Deleted'),
    ]
    
    hall_ticket = models.ForeignKey(HallTicket, on_delete=models.CASCADE, related_name='history')
    action = models.CharField(max_length=15, choices=ACTION_CHOICES)
    user = models.ForeignKey('accounts.CustomUser', on_delete=models.SET_NULL, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    
    def __str__(self):
        return f"{self.hall_ticket.student.roll_number} - {self.action} at {self.timestamp}"
    
    class Meta:
        ordering = ['-timestamp']

class HallTicketSettings(models.Model):
    """Global settings for hall ticket system"""
    college_name = models.CharField(max_length=200, default="Your College Name")
    college_logo = models.ImageField(upload_to='college/', blank=True, null=True)
    college_address = models.TextField(blank=True)
    
    # Email settings
    enable_email_notifications = models.BooleanField(default=False)
    email_subject_template = models.CharField(
        max_length=200, 
        default="Hall Ticket for {exam_title}"
    )
    email_body_template = models.TextField(
        default="Dear {student_name},\n\nYour hall ticket for {exam_title} is attached.\n\nBest regards,\nExam Section"
    )
    
    # Security settings
    enable_download_limit = models.BooleanField(default=False)
    max_download_count = models.IntegerField(default=5)
    
    # Display settings
    show_student_photo = models.BooleanField(default=True)
    show_barcode = models.BooleanField(default=True)
    show_instructions = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Hall Ticket Settings - {self.college_name}"
    
    class Meta:
        verbose_name = "Hall Ticket Settings"
        verbose_name_plural = "Hall Ticket Settings"