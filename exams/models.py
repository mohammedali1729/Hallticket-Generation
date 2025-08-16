from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from students.models import Student, Department, Course, AcademicYear

class Subject(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=10, unique=True)
    department = models.ForeignKey(Department, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    year = models.IntegerField(
        choices=[(1, 'First Year'), (2, 'Second Year'), (3, 'Third Year'), (4, 'Fourth Year')],
        validators=[MinValueValidator(1), MaxValueValidator(4)]
    )
    semester = models.IntegerField(
        choices=[(1, 'Semester 1'), (2, 'Semester 2')],
        validators=[MinValueValidator(1), MaxValueValidator(2)]
    )
    credits = models.IntegerField(default=3)
    
    def __str__(self):
        return f"{self.code} - {self.name}"
    
    class Meta:
        unique_together = ['code', 'department']
        ordering = ['department', 'year', 'semester', 'name']

class ExamType(models.Model):
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    
    def __str__(self):
        return self.name

class Exam(models.Model):
    EXAM_STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('ongoing', 'Ongoing'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    title = models.CharField(max_length=200)
    exam_type = models.ForeignKey(ExamType, on_delete=models.CASCADE)
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE)
    department = models.ForeignKey(Department, on_delete=models.CASCADE, blank=True, null=True)
    
    # Exam Schedule
    start_date = models.DateField()
    end_date = models.DateField()
    
    # Status and Management
    status = models.CharField(max_length=15, choices=EXAM_STATUS_CHOICES, default='scheduled')
    registration_start_date = models.DateTimeField()
    registration_end_date = models.DateTimeField()
    
    # Hall Ticket Configuration
    hall_ticket_release_date = models.DateTimeField()
    instructions = models.TextField(blank=True, help_text="General instructions for the exam")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey('accounts.CustomUser', on_delete=models.SET_NULL, null=True)
    
    def __str__(self):
        return f"{self.title} - {self.academic_year.year}"
    
    @property
    def is_registration_open(self):
        from django.utils import timezone
        now = timezone.now()
        return self.registration_start_date <= now <= self.registration_end_date
    
    @property
    def can_generate_hall_tickets(self):
        from django.utils import timezone
        return timezone.now() >= self.hall_ticket_release_date
    
    class Meta:
        ordering = ['-start_date']

class ExamSubject(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='exam_subjects')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    exam_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    room_number = models.CharField(max_length=20, blank=True)
    max_marks = models.IntegerField(default=100)
    
    def __str__(self):
        return f"{self.exam.title} - {self.subject.code}"
    
    @property
    def duration_hours(self):
        from datetime import datetime, timedelta
        start = datetime.combine(datetime.today(), self.start_time)
        end = datetime.combine(datetime.today(), self.end_time)
        duration = end - start
        return duration.total_seconds() / 3600
    
    class Meta:
        unique_together = ['exam', 'subject']
        ordering = ['exam_date', 'start_time']

class StudentExamRegistration(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)
    subjects = models.ManyToManyField(ExamSubject, blank=True)
    registration_date = models.DateTimeField(auto_now_add=True)
    is_eligible = models.BooleanField(default=True)
    remarks = models.TextField(blank=True)
    
    def __str__(self):
        return f"{self.student.roll_number} - {self.exam.title}"
    
    class Meta:
        unique_together = ['student', 'exam']
        ordering = ['registration_date']

class ExamCenter(models.Model):
    name = models.CharField(max_length=100)
    address = models.TextField()
    capacity = models.IntegerField()
    facilities = models.TextField(blank=True)
    
    def __str__(self):
        return self.name

class ExamHall(models.Model):
    center = models.ForeignKey(ExamCenter, on_delete=models.CASCADE)
    hall_number = models.CharField(max_length=20)
    capacity = models.IntegerField()
    floor = models.CharField(max_length=20, blank=True)
    facilities = models.TextField(blank=True)
    
    def __str__(self):
        return f"{self.center.name} - Hall {self.hall_number}"
    
    class Meta:
        unique_together = ['center', 'hall_number']