from django import forms
from .models import Exam, Subject, ExamSubject
from students.models import Student

class ExamForm(forms.ModelForm):
    class Meta:
        model = Exam
        fields = '__all__'
        exclude = ('created_at', 'updated_at', 'created_by')


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = '__all__'


class ExamSubjectForm(forms.ModelForm):
    class Meta:
        model = ExamSubject
        fields = '__all__'
        exclude = ('exam',)


class BulkStudentRegistrationForm(forms.Form):
    students = forms.ModelMultipleChoiceField(
        queryset=Student.objects.all(),
        widget=forms.CheckboxSelectMultiple
    )
