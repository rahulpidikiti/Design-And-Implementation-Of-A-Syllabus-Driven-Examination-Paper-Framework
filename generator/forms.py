from django import forms
from .models import Syllabus, QuestionPaper


class SyllabusUploadForm(forms.ModelForm):
    class Meta:
        model = Syllabus
        fields = ['title', 'subject_code', 'file']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Data Structures'}),
            'subject_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. CS301'}),
            'file': forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf'}),
        }


class ExamPatternForm(forms.Form):
    WEIGHTAGE_CHOICES = [
        ('equal', 'Equal Weightage'),
        ('auto', 'Auto Weightage (by topic count)'),
        ('custom', 'Custom Weightage'),
    ]
    EXAM_TYPES = [
        ('End Semester Exam', 'End Semester Exam'),
        ('Mid Semester Exam', 'Mid Semester Exam'),
        ('Internal Assessment', 'Internal Assessment'),
        ('Unit Test', 'Unit Test'),
    ]

    title = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Data Structures - Nov 2025'})
    )
    exam_type = forms.ChoiceField(
        choices=EXAM_TYPES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    total_marks = forms.IntegerField(
        min_value=10, max_value=500, initial=100,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    duration_hours = forms.IntegerField(
        min_value=1, max_value=6, initial=3,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    weightage_mode = forms.ChoiceField(
        choices=WEIGHTAGE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_weightage_mode'})
    )
    bloom_remember = forms.IntegerField(
        initial=20, min_value=0, max_value=100,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    bloom_understand = forms.IntegerField(
        initial=20, min_value=0, max_value=100,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    bloom_apply = forms.IntegerField(
        initial=20, min_value=0, max_value=100,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    bloom_analyze = forms.IntegerField(
        initial=15, min_value=0, max_value=100,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    bloom_evaluate = forms.IntegerField(
        initial=15, min_value=0, max_value=100,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    bloom_create = forms.IntegerField(
        initial=10, min_value=0, max_value=100,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )