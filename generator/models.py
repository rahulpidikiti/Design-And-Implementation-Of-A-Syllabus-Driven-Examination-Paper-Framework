from django.db import models
from django.contrib.auth.models import User
import json


class Syllabus(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    subject_code = models.CharField(max_length=50, blank=True)
    file = models.FileField(upload_to='syllabi/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    extracted_text = models.TextField(blank=True)
    is_processed = models.BooleanField(default=False)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ['-uploaded_at']
        verbose_name = 'Syllabus'
        verbose_name_plural = 'Syllabus'


class Unit(models.Model):
    syllabus = models.ForeignKey(
        Syllabus,
        on_delete=models.CASCADE,
        related_name='units'
    )
    unit_number = models.IntegerField()
    unit_name = models.CharField(max_length=255)
    topics_json = models.TextField(default='[]')
    topic_count = models.IntegerField(default=0)

    def get_topics(self):
        try:
            return json.loads(self.topics_json)
        except Exception:
            return []

    def set_topics(self, topics_list):
        self.topics_json = json.dumps(topics_list)
        self.topic_count = len(topics_list)

    def __str__(self):
        return f"Unit {self.unit_number}: {self.unit_name}"

    class Meta:
        ordering = ['unit_number']
        verbose_name = 'Unit'
        verbose_name_plural = 'Units'


class QuestionPaper(models.Model):
    WEIGHTAGE_CHOICES = [
        ('auto',   'Auto Weightage (Topic Count)'),
        ('equal',  'Equal Weightage'),
        ('custom', 'Custom Weightage'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    syllabus = models.ForeignKey(
        Syllabus,
        on_delete=models.CASCADE,
        related_name='papers'
    )
    title = models.CharField(max_length=255)
    exam_type = models.CharField(max_length=100, default='End Semester Exam')
    total_marks = models.IntegerField(default=100)
    duration_hours = models.IntegerField(default=3)
    weightage_mode = models.CharField(
        max_length=10,
        choices=WEIGHTAGE_CHOICES,
        default='equal'
    )
    custom_weightage_json = models.TextField(default='{}')
    bloom_distribution_json = models.TextField(default='{}')
    sections_json = models.TextField(default='[]')
    generated_paper_json = models.TextField(default='{}')
    pdf_file = models.FileField(
        upload_to='generated_papers/',
        blank=True,
        null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    BLOOM_LEVELS = [
        'Remember', 'Understand', 'Apply',
        'Analyze', 'Evaluate', 'Create'
    ]

    def get_bloom_distribution(self):
        try:
            return json.loads(self.bloom_distribution_json)
        except Exception:
            return {}

    def set_bloom_distribution(self, dist):
        self.bloom_distribution_json = json.dumps(dist)

    def get_sections(self):
        try:
            return json.loads(self.sections_json)
        except Exception:
            return []

    def set_sections(self, sections):
        self.sections_json = json.dumps(sections)

    def get_generated_paper(self):
        try:
            return json.loads(self.generated_paper_json)
        except Exception:
            return {}

    def set_generated_paper(self, paper):
        self.generated_paper_json = json.dumps(paper)

    def get_custom_weightage(self):
        try:
            return json.loads(self.custom_weightage_json)
        except Exception:
            return {}

    def set_custom_weightage(self, w):
        self.custom_weightage_json = json.dumps(w)

    def __str__(self):
        return f"{self.title} ({self.created_at.strftime('%d %b %Y')})"

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Question Paper'
        verbose_name_plural = 'Question Papers'