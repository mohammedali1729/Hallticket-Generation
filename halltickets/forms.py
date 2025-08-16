#halltickets/forms.py
from django import forms
from django.core.exceptions import ValidationError
from students.models import Student
from exams.models import Exam, StudentExamRegistration
from .models import HallTicketTemplate, HallTicketSettings
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Fieldset, Submit, Row, Column, HTML

class HallTicketGenerationForm(forms.Form):
    exam = forms.ModelChoiceField(
        queryset=Exam.objects.filter(status__in=['scheduled', 'ongoing']),
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    generation_type = forms.ChoiceField(
        choices=[
            ('single', 'Single Student'),
            ('bulk', 'Multiple Students'),
            ('department', 'By Department'),
            ('course', 'By Course'),
            ('year', 'By Year'),
        ],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.form_id = 'hall-ticket-generation-form'

class HallTicketTemplateForm(forms.ModelForm):
    class Meta:
        model = HallTicketTemplate
        fields = ['name', 'html_template', 'css_styles', 'is_default']
        widgets = {
            'html_template': forms.Textarea(attrs={
                'rows': 20, 
                'class': 'form-control font-monospace',
                'placeholder': 'Enter HTML template...'
            }),
            'css_styles': forms.Textarea(attrs={
                'rows': 10,
                'class': 'form-control font-monospace',
                'placeholder': 'Enter CSS styles...'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Row(
                Column('name', css_class='form-group col-md-8 mb-0'),
                Column('is_default', css_class='form-group col-md-4 mb-0'),
                css_class='form-row'
            ),
            Fieldset(
                'HTML Template',
                'html_template',
                HTML('''
                    <div class="alert alert-info">
                        <strong>Available Variables:</strong>
                        <ul>
                            <li>{{ student }} - Student object</li>
                            <li>{{ exam }} - Exam object</li>
                            <li>{{ hall_ticket }} - Hall ticket object</li>
                            <li>{{ settings }} - Hall ticket settings</li>
                            <li>{{ exam_subjects }} - List of exam subjects</li>
                        </ul>
                    </div>
                ''')
            ),
            Fieldset(
                'CSS Styles',
                'css_styles'
            ),
            Submit('submit', 'Save Template', css_class='btn btn-primary')
        )

class HallTicketSettingsForm(forms.ModelForm):
    class Meta:
        model = HallTicketSettings
        fields = [
            'college_name', 'college_logo', 'college_address',
            'enable_email_notifications', 'email_subject_template', 'email_body_template',
            'enable_download_limit', 'max_download_count',
            'show_student_photo', 'show_barcode', 'show_instructions'
        ]
        widgets = {
            'college_address': forms.Textarea(attrs={'rows': 3}),
            'email_subject_template': forms.TextInput(attrs={
                'placeholder': 'Hall Ticket for {exam_title}'
            }),
            'email_body_template': forms.Textarea(attrs={
                'rows': 5,
                'placeholder': 'Dear {student_name},\n\nYour hall ticket for {exam_title} is attached.'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Fieldset(
                'College Information',
                'college_name',
                'college_logo',
                'college_address',
            ),
            Fieldset(
                'Email Settings',
                'enable_email_notifications',
                'email_subject_template',
                'email_body_template',
            ),
            Fieldset(
                'Security & Display Settings',
                Row(
                    Column('enable_download_limit', css_class='form-group col-md-6 mb-0'),
                    Column('max_download_count', css_class='form-group col-md-6 mb-0'),
                    css_class='form-row'
                ),
                Row(
                    Column('show_student_photo', css_class='form-group col-md-4 mb-0'),
                    Column('show_barcode', css_class='form-group col-md-4 mb-0'),
                    Column('show_instructions', css_class='form-group col-md-4 mb-0'),
                    css_class='form-row'
                ),
            ),
            Submit('submit', 'Save Settings', css_class='btn btn-primary')
        )