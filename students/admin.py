from django.contrib import admin
from .models import Student, Department, Course, AcademicYear, StudentBatch

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'created_at')
    search_fields = ('name', 'code')
    ordering = ('name',)

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'department', 'duration_years')
    list_filter = ('department', 'duration_years')
    search_fields = ('name', 'code')
    ordering = ('department', 'name')

@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin):
    list_display = ('year', 'start_date', 'end_date', 'is_current')
    list_filter = ('is_current',)
    ordering = ('-year',)

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('roll_number', 'get_full_name', 'department', 'course', 'current_year', 'is_active')
    list_filter = ('department', 'course', 'current_year', 'academic_year', 'is_active', 'gender')
    search_fields = ('roll_number', 'first_name', 'last_name', 'email', 'registration_number')
    ordering = ('roll_number',)
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('roll_number', 'registration_number', 'photo')
        }),
        ('Personal Information', {
            'fields': ('first_name', 'last_name', 'father_name', 'mother_name', 
                      'date_of_birth', 'gender', 'address')
        }),
        ('Contact Information', {
            'fields': ('email', 'phone_number')
        }),
        ('Academic Information', {
            'fields': ('department', 'course', 'academic_year', 'current_year', 'admission_date')
        }),
        ('Status', {
            'fields': ('is_active', 'created_by')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(StudentBatch)
class StudentBatchAdmin(admin.ModelAdmin):
    list_display = ('name', 'department', 'academic_year')
    list_filter = ('department', 'academic_year')
    filter_horizontal = ('students',)

