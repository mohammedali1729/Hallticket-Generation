#students/forms.py
from django import forms
from django.core.exceptions import ValidationError
from .models import Student, Department, Course, AcademicYear, StudentBatch
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Fieldset, Submit, Row, Column, HTML
from crispy_forms.bootstrap import TabHolder, Tab

class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = [
            'roll_number', 'registration_number', 'first_name', 'last_name',
            'father_name', 'mother_name', 'date_of_birth', 'gender',
            'email', 'phone_number', 'address', 'department', 'course',
            'academic_year', 'current_year', 'photo', 'admission_date'
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'admission_date': forms.DateInput(attrs={'type': 'date'}),
            'address': forms.Textarea(attrs={'rows': 3}),
            'roll_number': forms.TextInput(attrs={'placeholder': 'e.g., CSE2023001'}),
            'registration_number': forms.TextInput(attrs={'placeholder': 'e.g., REG2023001'}),
            'email': forms.EmailInput(attrs={'placeholder': 'student@example.com'}),
            'phone_number': forms.TextInput(attrs={'placeholder': '+91-9876543210'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            TabHolder(
                Tab('Personal Information',
                    Row(
                        Column('first_name', css_class='form-group col-md-6 mb-0'),
                        Column('last_name', css_class='form-group col-md-6 mb-0'),
                        css_class='form-row'
                    ),
                    Row(
                        Column('father_name', css_class='form-group col-md-6 mb-0'),
                        Column('mother_name', css_class='form-group col-md-6 mb-0'),
                        css_class='form-row'
                    ),
                    Row(
                        Column('date_of_birth', css_class='form-group col-md-4 mb-0'),
                        Column('gender', css_class='form-group col-md-4 mb-0'),
                        Column('photo', css_class='form-group col-md-4 mb-0'),
                        css_class='form-row'
                    ),
                    'address',
                ),
                Tab('Contact Information',
                    Row(
                        Column('email', css_class='form-group col-md-6 mb-0'),
                        Column('phone_number', css_class='form-group col-md-6 mb-0'),
                        css_class='form-row'
                    ),
                ),
                Tab('Academic Information',
                    Row(
                        Column('roll_number', css_class='form-group col-md-6 mb-0'),
                        Column('registration_number', css_class='form-group col-md-6 mb-0'),
                        css_class='form-row'
                    ),
                    Row(
                        Column('department', css_class='form-group col-md-6 mb-0'),
                        Column('course', css_class='form-group col-md-6 mb-0'),
                        css_class='form-row'
                    ),
                    Row(
                        Column('academic_year', css_class='form-group col-md-4 mb-0'),
                        Column('current_year', css_class='form-group col-md-4 mb-0'),
                        Column('admission_date', css_class='form-group col-md-4 mb-0'),
                        css_class='form-row'
                    ),
                )
            ),
            Submit('submit', 'Save Student', css_class='btn btn-primary')
        )
    
    def clean_roll_number(self):
        roll_number = self.cleaned_data['roll_number'].upper()
        
        # Check for uniqueness (excluding current instance if updating)
        queryset = Student.objects.filter(roll_number=roll_number)
        if self.instance and self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        
        if queryset.exists():
            raise ValidationError('A student with this roll number already exists.')
        
        return roll_number
    
    def clean_email(self):
        email = self.cleaned_data['email']
        
        # Check for uniqueness (excluding current instance if updating)
        queryset = Student.objects.filter(email=email)
        if self.instance and self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        
        if queryset.exists():
            raise ValidationError('A student with this email already exists.')
        
        return email

class StudentSearchForm(forms.Form):
    search = forms.CharField(
        max_length=100, 
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Search by roll number, name, email...',
            'class': 'form-control'
        })
    )
    department = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        required=False,
        empty_label="All Departments",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    course = forms.ModelChoiceField(
        queryset=Course.objects.all(),
        required=False,
        empty_label="All Courses",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    academic_year = forms.ModelChoiceField(
        queryset=AcademicYear.objects.all(),
        required=False,
        empty_label="All Academic Years",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    current_year = forms.ChoiceField(
        choices=[('', 'All Years')] + Student.YEAR_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    is_active = forms.ChoiceField(
        choices=[('', 'All Status'), ('true', 'Active'), ('false', 'Inactive')],
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )

class StudentImportForm(forms.Form):
    csv_file = forms.FileField(
        label="CSV File",
        help_text="Upload a CSV file with student data. Required columns: roll_number, first_name, last_name, email, phone_number, department_code, course_code",
        widget=forms.FileInput(attrs={
            'class': 'form-control-file',
            'accept': '.csv'
        })
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Fieldset(
                'Import Students from CSV',
                'csv_file',
                HTML('''
                    <div class="alert alert-info mt-3">
                        <h6>CSV Format Requirements:</h6>
                        <ul>
                            <li><strong>Required columns:</strong> roll_number, first_name, last_name, email, phone_number, department_code, course_code</li>
                            <li><strong>Optional columns:</strong> registration_number, father_name, mother_name, date_of_birth, gender, address, current_year, admission_date</li>
                            <li><strong>Date format:</strong> YYYY-MM-DD</li>
                            <li><strong>Gender values:</strong> M, F, or O</li>
                        </ul>
                        <p><a href="#" onclick="downloadSample()" class="btn btn-sm btn-outline-info">Download Sample CSV</a></p>
                    </div>
                ''')
            ),
            Submit('submit', 'Import Students', css_class='btn btn-primary')
        )
    
    def clean_csv_file(self):
        csv_file = self.cleaned_data['csv_file']
        
        if not csv_file.name.endswith('.csv'):
            raise ValidationError('File must be a CSV file.')
        
        if csv_file.size > 5 * 1024 * 1024:  # 5MB limit
            raise ValidationError('File size must be less than 5MB.')
        
        return csv_file

class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ['name', 'code']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g., Computer Science Engineering'}),
            'code': forms.TextInput(attrs={'placeholder': 'e.g., CSE'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            'name',
            'code',
            Submit('submit', 'Save Department', css_class='btn btn-primary')
        )
    
    def clean_code(self):
        code = self.cleaned_data['code'].upper()
        
        # Check for uniqueness (excluding current instance if updating)
        queryset = Department.objects.filter(code=code)
        if self.instance and self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        
        if queryset.exists():
            raise ValidationError('A department with this code already exists.')
        
        return code

class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ['name', 'code', 'department', 'duration_years']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g., Bachelor of Technology'}),
            'code': forms.TextInput(attrs={'placeholder': 'e.g., BTECH'}),
            'duration_years': forms.NumberInput(attrs={'min': 1, 'max': 6}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Row(
                Column('name', css_class='form-group col-md-6 mb-0'),
                Column('code', css_class='form-group col-md-6 mb-0'),
                css_class='form-row'
            ),
            Row(
                Column('department', css_class='form-group col-md-6 mb-0'),
                Column('duration_years', css_class='form-group col-md-6 mb-0'),
                css_class='form-row'
            ),
            Submit('submit', 'Save Course', css_class='btn btn-primary')
        )
    
    def clean_code(self):
        code = self.cleaned_data['code'].upper()
        
        # Check for uniqueness (excluding current instance if updating)
        queryset = Course.objects.filter(code=code)
        if self.instance and self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        
        if queryset.exists():
            raise ValidationError('A course with this code already exists.')
        
        return code

class StudentBatchForm(forms.ModelForm):
    students = forms.ModelMultipleChoiceField(
        queryset=Student.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False
    )
    
    class Meta:
        model = StudentBatch
        fields = ['name', 'department', 'academic_year', 'students']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Row(
                Column('name', css_class='form-group col-md-4 mb-0'),
                Column('department', css_class='form-group col-md-4 mb-0'),
                Column('academic_year', css_class='form-group col-md-4 mb-0'),
                css_class='form-row'
            ),
            Fieldset(
                'Select Students',
                'students'
            ),
            Submit('submit', 'Save Batch', css_class='btn btn-primary')
        )
        
        # Filter students based on department if instance exists
        if self.instance and self.instance.pk and self.instance.department:
            self.fields['students'].queryset = Student.objects.filter(
                department=self.instance.department,
                is_active=True
            )

class BulkStudentActionForm(forms.Form):
    ACTION_CHOICES = [
        ('', 'Select Action'),
        ('activate', 'Activate Students'),
        ('deactivate', 'Deactivate Students'),
        ('change_year', 'Change Academic Year'),
        ('export', 'Export Selected'),
    ]
    
    action = forms.ChoiceField(choices=ACTION_CHOICES, required=True)
    selected_students = forms.CharField(widget=forms.HiddenInput())
    
    # Additional fields for specific actions
    new_year = forms.ModelChoiceField(
        queryset=AcademicYear.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.layout = Layout(
            Row(
                Column('action', css_class='form-group col-md-6 mb-0'),
                Column('new_year', css_class='form-group col-md-6 mb-0'),
                css_class='form-row'
            ),
            'selected_students',
            Submit('submit', 'Apply Action', css_class='btn btn-warning')
        )

class AcademicYearForm(forms.ModelForm):
    class Meta:
        model = AcademicYear
        fields = ['year', 'start_date', 'end_date', 'is_current']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'year': forms.TextInput(attrs={'placeholder': 'e.g., 2023-2024'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            'year',
            Row(
                Column('start_date', css_class='form-group col-md-6 mb-0'),
                Column('end_date', css_class='form-group col-md-6 mb-0'),
                css_class='form-row'
            ),
            'is_current',
            Submit('submit', 'Save Academic Year', css_class='btn btn-primary')
        )
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        
        if start_date and end_date and start_date >= end_date:
            raise ValidationError('End date must be after start date.')
        
        return cleaned_data