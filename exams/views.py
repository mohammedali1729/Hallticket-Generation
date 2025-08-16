from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import (
    ListView, DetailView, CreateView, UpdateView, DeleteView
)
from django.views.generic.edit import FormView
from .models import Exam, Subject, ExamSubject, StudentExamRegistration
from .forms import ExamForm, SubjectForm, ExamSubjectForm, BulkStudentRegistrationForm
from students.models import Student


# 1. List all exams
class ExamListView(ListView):
    model = Exam
    template_name = 'exams/exam_list.html'
    context_object_name = 'exams'


# 2. Create a new exam
class ExamCreateView(CreateView):
    model = Exam
    form_class = ExamForm
    template_name = 'exams/exam_form.html'
    success_url = reverse_lazy('exams:exam_list')


# 3. View exam details
class ExamDetailView(DetailView):
    model = Exam
    template_name = 'exams/exam_detail.html'
    context_object_name = 'exam'


# 4. Update an exam
class ExamUpdateView(UpdateView):
    model = Exam
    form_class = ExamForm
    template_name = 'exams/exam_form.html'
    success_url = reverse_lazy('exams:exam_list')


# 5. Delete an exam
class ExamDeleteView(DeleteView):
    model = Exam
    template_name = 'exams/exam_confirm_delete.html'
    success_url = reverse_lazy('exams:exam_list')


# 6. List subjects for a specific exam
class ExamSubjectListView(ListView):
    model = ExamSubject
    template_name = 'exams/exam_subject_list.html'
    context_object_name = 'exam_subjects'

    def get_queryset(self):
        return ExamSubject.objects.filter(exam_id=self.kwargs['pk'])


# 7. Add a subject to an exam
class ExamSubjectCreateView(CreateView):
    model = ExamSubject
    form_class = ExamSubjectForm
    template_name = 'exams/exam_subject_form.html'

    def form_valid(self, form):
        exam = get_object_or_404(Exam, pk=self.kwargs['pk'])
        exam_subject = form.save(commit=False)
        exam_subject.exam = exam
        exam_subject.save()
        return redirect('exam_subjects', pk=exam.pk)


# 8. List student registrations for an exam
class ExamRegistrationListView(ListView):
    model = StudentExamRegistration
    template_name = 'exams/exam_registration_list.html'
    context_object_name = 'registrations'

    def get_queryset(self):
        return StudentExamRegistration.objects.filter(exam_id=self.kwargs['pk'])


# 9. Bulk register students for an exam
class BulkStudentRegistrationView(FormView):
    form_class = BulkStudentRegistrationForm
    template_name = 'exams/bulk_student_registration.html'

    def form_valid(self, form):
        exam = get_object_or_404(Exam, pk=self.kwargs['pk'])
        students = form.cleaned_data['students']
        for student in students:
            StudentExamRegistration.objects.get_or_create(student=student, exam=exam)
        return redirect('exam_registrations', pk=exam.pk)


# 10. List all subjects
class SubjectListView(ListView):
    model = Subject
    template_name = 'exams/subject_list.html'
    context_object_name = 'subjects'


# 11. Create a new subject
class SubjectCreateView(CreateView):
    model = Subject
    form_class = SubjectForm
    template_name = 'exams/subject_form.html'
    success_url = reverse_lazy('subject_list')
