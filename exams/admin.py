from django.contrib import admin
from .models import Subject, ExamType, Exam, ExamSubject, StudentExamRegistration, ExamCenter, ExamHall

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'department', 'course', 'year', 'semester', 'credits')
    list_filter = ('department', 'course', 'year', 'semester')
    search_fields = ('name', 'code')
    ordering = ('department', 'course', 'year', 'semester', 'name')

@admin.register(ExamType)
class ExamTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)

@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ('title', 'exam_type', 'department', 'start_date', 'end_date', 'status')
    list_filter = ('exam_type', 'department', 'status', 'academic_year')
    search_fields = ('title',)
    ordering = ('-start_date',)
    readonly_fields = ('created_at', 'updated_at')

@admin.register(ExamSubject)
class ExamSubjectAdmin(admin.ModelAdmin):
    list_display = ('exam', 'subject', 'exam_date', 'start_time', 'end_time', 'room_number')
    list_filter = ('exam', 'exam_date')
    ordering = ('exam', 'exam_date', 'start_time')

@admin.register(StudentExamRegistration)
class StudentExamRegistrationAdmin(admin.ModelAdmin):
    list_display = ('student', 'exam', 'registration_date', 'is_eligible')
    list_filter = ('exam', 'is_eligible', 'registration_date')
    search_fields = ('student__roll_number', 'student__first_name', 'student__last_name')
    filter_horizontal = ('subjects',)

@admin.register(ExamCenter)
class ExamCenterAdmin(admin.ModelAdmin):
    list_display = ('name', 'capacity')
    search_fields = ('name',)

@admin.register(ExamHall)
class ExamHallAdmin(admin.ModelAdmin):
    list_display = ('center', 'hall_number', 'capacity', 'floor')
    list_filter = ('center', 'floor')
    ordering = ('center', 'hall_number')

