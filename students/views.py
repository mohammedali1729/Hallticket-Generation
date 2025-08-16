from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView, TemplateView
from django.urls import reverse_lazy
from django.contrib import messages
from django.db.models import Q, Count
from django.http import HttpResponse, JsonResponse
from django.core.paginator import Paginator
from accounts.views import AdminRequiredMixin
from .models import Student, Department, Course, AcademicYear, StudentBatch
from .forms import StudentForm, StudentImportForm, DepartmentForm, CourseForm
import csv
import pandas as pd
from io import BytesIO

class StudentListView(LoginRequiredMixin, ListView):
    model = Student
    template_name = 'students/student_list.html'
    context_object_name = 'students'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = Student.objects.select_related('department', 'course', 'academic_year')
        
        # Search functionality
        search_query = self.request.GET.get('search')
        if search_query:
            queryset = queryset.filter(
                Q(roll_number__icontains=search_query) |
                Q(first_name__icontains=search_query) |
                Q(last_name__icontains=search_query) |
                Q(email__icontains=search_query) |
                Q(registration_number__icontains=search_query)
            )
        
        # Filter by department
        department_id = self.request.GET.get('department')
        if department_id:
            queryset = queryset.filter(department_id=department_id)
        
        # Filter by course
        course_id = self.request.GET.get('course')
        if course_id:
            queryset = queryset.filter(course_id=course_id)
        
        # Filter by year
        year = self.request.GET.get('year')
        if year:
            queryset = queryset.filter(current_year=year)
        
        # Filter by academic year
        academic_year_id = self.request.GET.get('academic_year')
        if academic_year_id:
            queryset = queryset.filter(academic_year_id=academic_year_id)
        
        # Filter by active status
        is_active = self.request.GET.get('is_active')
        if is_active:
            queryset = queryset.filter(is_active=is_active == 'true')
        
        return queryset.order_by('roll_number')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'departments': Department.objects.all(),
            'courses': Course.objects.all(),
            'academic_years': AcademicYear.objects.all(),
            'year_choices': Student.YEAR_CHOICES,
            'search_query': self.request.GET.get('search', ''),
            'selected_department': self.request.GET.get('department', ''),
            'selected_course': self.request.GET.get('course', ''),
            'selected_year': self.request.GET.get('year', ''),
            'selected_academic_year': self.request.GET.get('academic_year', ''),
            'selected_active_status': self.request.GET.get('is_active', ''),
            'total_students': Student.objects.count(),
            'active_students': Student.objects.filter(is_active=True).count(),
        })
        return context

class StudentDetailView(LoginRequiredMixin, DetailView):
    model = Student
    template_name = 'students/student_detail.html'
    context_object_name = 'student'

class StudentCreateView(LoginRequiredMixin, CreateView):
    model = Student
    form_class = StudentForm
    template_name = 'students/student_form.html'
    success_url = reverse_lazy('students:student_list')
    
    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, 'Student created successfully!')
        return super().form_valid(form)

class StudentUpdateView(LoginRequiredMixin, UpdateView):
    model = Student
    form_class = StudentForm
    template_name = 'students/student_form.html'
    success_url = reverse_lazy('students:student_list')
    
    def form_valid(self, form):
        messages.success(self.request, 'Student updated successfully!')
        return super().form_valid(form)

class StudentDeleteView(LoginRequiredMixin, DeleteView):
    model = Student
    template_name = 'students/student_confirm_delete.html'
    success_url = reverse_lazy('students:student_list')
    
    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Student deleted successfully!')
        return super().delete(request, *args, **kwargs)

class StudentImportView(AdminRequiredMixin, TemplateView):
    template_name = 'students/student_import.html'
    
    def post(self, request, *args, **kwargs):
        form = StudentImportForm(request.POST, request.FILES)
        if form.is_valid():
            csv_file = request.FILES['csv_file']
            try:
                # Read CSV file
                df = pd.read_csv(csv_file)
                
                # Validate required columns
                required_columns = ['roll_number', 'first_name', 'last_name', 'email', 
                                  'phone_number', 'department_code', 'course_code']
                missing_columns = [col for col in required_columns if col not in df.columns]
                
                if missing_columns:
                    messages.error(request, f'Missing required columns: {", ".join(missing_columns)}')
                    return self.render_to_response({'form': form})
                
                # Process each row
                created_count = 0
                error_count = 0
                errors = []
                
                for index, row in df.iterrows():
                    try:
                        # Get related objects
                        department = Department.objects.get(code=row['department_code'])
                        course = Course.objects.get(code=row['course_code'])
                        academic_year = AcademicYear.objects.filter(is_current=True).first()
                        
                        # Create student
                        student, created = Student.objects.get_or_create(
                            roll_number=row['roll_number'],
                            defaults={
                                'first_name': row['first_name'],
                                'last_name': row['last_name'],
                                'email': row['email'],
                                'phone_number': row['phone_number'],
                                'department': department,
                                'course': course,
                                'academic_year': academic_year,
                                'father_name': row.get('father_name', ''),
                                'mother_name': row.get('mother_name', ''),
                                'date_of_birth': pd.to_datetime(row.get('date_of_birth', '2000-01-01')).date(),
                                'gender': row.get('gender', 'M'),
                                'address': row.get('address', ''),
                                'current_year': int(row.get('current_year', 1)),
                                'admission_date': pd.to_datetime(row.get('admission_date', '2023-01-01')).date(),
                                'created_by': request.user,
                            }
                        )
                        
                        if created:
                            created_count += 1
                    
                    except Exception as e:
                        error_count += 1
                        errors.append(f"Row {index + 2}: {str(e)}")
                
                if created_count > 0:
                    messages.success(request, f'Successfully imported {created_count} students.')
                
                if error_count > 0:
                    messages.warning(request, f'{error_count} rows had errors.')
                    for error in errors[:10]:  # Show first 10 errors
                        messages.error(request, error)
                
            except Exception as e:
                messages.error(request, f'Error processing file: {str(e)}')
        
        return self.render_to_response({'form': form})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = StudentImportForm()
        return context

class StudentExportView(LoginRequiredMixin, TemplateView):
    def get(self, request, *args, **kwargs):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="students.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            'Roll Number', 'Registration Number', 'First Name', 'Last Name',
            'Email', 'Phone', 'Department', 'Course', 'Current Year',
            'Academic Year', 'Father Name', 'Date of Birth', 'Gender',
            'Address', 'Is Active', 'Admission Date'
        ])
        
        students = Student.objects.select_related('department', 'course', 'academic_year')
        for student in students:
            writer.writerow([
                student.roll_number,
                student.registration_number or '',
                student.first_name,
                student.last_name,
                student.email,
                student.phone_number,
                student.department.name,
                student.course.name,
                student.get_current_year_display(),
                student.academic_year.year,
                student.father_name,
                student.date_of_birth,
                student.get_gender_display(),
                student.address,
                'Yes' if student.is_active else 'No',
                student.admission_date,
            ])
        
        return response

# Department Views
class DepartmentListView(LoginRequiredMixin, ListView):
    model = Department
    template_name = 'students/department_list.html'
    context_object_name = 'departments'
    
    def get_queryset(self):
        return Department.objects.annotate(student_count=Count('student'))

class DepartmentCreateView(AdminRequiredMixin, CreateView):
    model = Department
    form_class = DepartmentForm
    template_name = 'students/department_form.html'
    success_url = reverse_lazy('students:department_list')
    
    def form_valid(self, form):
        messages.success(self.request, 'Department created successfully!')
        return super().form_valid(form)

# Course Views
class CourseListView(LoginRequiredMixin, ListView):
    model = Course
    template_name = 'students/course_list.html'
    context_object_name = 'courses'
    
    def get_queryset(self):
        return Course.objects.select_related('department').annotate(student_count=Count('student'))

class CourseCreateView(AdminRequiredMixin, CreateView):
    model = Course
    form_class = CourseForm
    template_name = 'students/course_form.html'
    success_url = reverse_lazy('students:course_list')
    
    def form_valid(self, form):
        messages.success(self.request, 'Course created successfully!')
        return super().form_valid(form)