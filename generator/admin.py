from django.contrib import admin
from django.utils.html import mark_safe
from .models import Syllabus, Unit, QuestionPaper


# ── Inline: show Units inside Syllabus page ───────────────────────────
class UnitInline(admin.TabularInline):
    model = Unit
    extra = 0
    readonly_fields = ['unit_number', 'unit_name', 'topic_count', 'get_topics_display']
    fields = ['unit_number', 'unit_name', 'topic_count', 'get_topics_display']

    def get_topics_display(self, obj):
        topics = obj.get_topics()
        if not topics:
            return "No topics"
        items = ''.join(f'<li>{t}</li>' for t in topics)
        return mark_safe(f'<ul style="margin:0; padding-left:16px;">{items}</ul>')
    get_topics_display.short_description = 'Topics'


# ── Syllabus Admin ────────────────────────────────────────────────────
@admin.register(Syllabus)
class SyllabusAdmin(admin.ModelAdmin):

    list_display = [
        'title', 'subject_code', 'uploaded_by',
        'unit_count', 'is_processed', 'uploaded_at'
    ]
    list_filter = ['is_processed', 'uploaded_at']
    search_fields = ['title', 'subject_code', 'user__username']
    readonly_fields = ['uploaded_at', 'extracted_text_preview']

    fieldsets = [
        ('Basic Info', {
            'fields': ['user', 'title', 'subject_code', 'file']
        }),
        ('Status', {
            'fields': ['is_processed', 'uploaded_at']
        }),
        ('Extracted Text Preview', {
            'fields': ['extracted_text_preview'],
            'classes': ['collapse'],
        }),
    ]

    inlines = [UnitInline]

    def uploaded_by(self, obj):
        return obj.user.username
    uploaded_by.short_description = 'Uploaded By'

    def unit_count(self, obj):
        count = obj.units.count()
        color = 'green' if count > 0 else 'red'
        return mark_safe(
            f'<span style="color:{color}; font-weight:bold;">{count} units</span>'
        )
    unit_count.short_description = 'Units'

    def extracted_text_preview(self, obj):
        text = obj.extracted_text[:500] if obj.extracted_text else 'No text extracted'
        return mark_safe(f'<pre style="white-space:pre-wrap;">{text}</pre>')
    extracted_text_preview.short_description = 'Extracted Text (first 500 chars)'

    actions = ['mark_processed', 'mark_unprocessed']

    def mark_processed(self, request, queryset):
        updated = queryset.update(is_processed=True)
        self.message_user(request, f'{updated} syllabus marked as processed.')
    mark_processed.short_description = 'Mark selected as Processed'

    def mark_unprocessed(self, request, queryset):
        updated = queryset.update(is_processed=False)
        self.message_user(request, f'{updated} syllabus marked as unprocessed.')
    mark_unprocessed.short_description = 'Mark selected as Unprocessed'


# ── Unit Admin ────────────────────────────────────────────────────────
@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):

    list_display = [
        'unit_number', 'unit_name', 'syllabus_title',
        'topic_count', 'topics_preview'
    ]
    list_filter = ['syllabus__title']
    search_fields = ['unit_name', 'syllabus__title']
    ordering = ['syllabus', 'unit_number']
    readonly_fields = ['topics_full_display']

    fieldsets = [
        ('Unit Info', {
            'fields': ['syllabus', 'unit_number', 'unit_name', 'topic_count']
        }),
        ('Topics (JSON) — Edit directly to fix wrong topics', {
            'fields': ['topics_json'],
        }),
        ('Topics Preview', {
            'fields': ['topics_full_display'],
        }),
    ]

    def syllabus_title(self, obj):
        return obj.syllabus.title
    syllabus_title.short_description = 'Syllabus'

    def topics_preview(self, obj):
        topics = obj.get_topics()
        if not topics:
            return mark_safe('<span style="color:red;">No topics</span>')
        preview = ', '.join(topics[:3])
        if len(topics) > 3:
            preview += f' ... (+{len(topics) - 3} more)'
        return preview
    topics_preview.short_description = 'Topics Preview'

    def topics_full_display(self, obj):
        topics = obj.get_topics()
        if not topics:
            return 'No topics extracted'
        items = ''.join(f'<li>{t}</li>' for t in topics)
        return mark_safe(
            f'<ol style="margin:0; padding-left:18px;">{items}</ol>'
        )
    topics_full_display.short_description = 'All Topics'


# ── Question Paper Admin ──────────────────────────────────────────────
@admin.register(QuestionPaper)
class QuestionPaperAdmin(admin.ModelAdmin):

    list_display = [
        'title', 'exam_type', 'total_marks',
        'weightage_mode', 'syllabus_name',
        'generated_by', 'question_count', 'created_at'
    ]
    list_filter = ['exam_type', 'weightage_mode', 'created_at']
    search_fields = ['title', 'user__username', 'syllabus__title']
    readonly_fields = [
        'created_at', 'bloom_distribution_preview',
        'sections_preview', 'paper_summary'
    ]
    ordering = ['-created_at']

    fieldsets = [
        ('Basic Info', {
            'fields': ['user', 'syllabus', 'title', 'exam_type']
        }),
        ('Exam Config', {
            'fields': ['total_marks', 'duration_hours', 'weightage_mode']
        }),
        ("Bloom's Distribution", {
            'fields': ['bloom_distribution_preview'],
        }),
        ('Sections Config', {
            'fields': ['sections_preview'],
        }),
        ('Full Paper Preview', {
            'fields': ['paper_summary'],
            'classes': ['collapse'],
        }),
        ('Files & Dates', {
            'fields': ['pdf_file', 'created_at'],
        }),
    ]

    def syllabus_name(self, obj):
        return obj.syllabus.title
    syllabus_name.short_description = 'Syllabus'

    def generated_by(self, obj):
        return obj.user.username
    generated_by.short_description = 'Generated By'

    def question_count(self, obj):
        paper = obj.get_generated_paper()
        total = sum(
            len(s.get('questions', []))
            for s in paper.get('sections', [])
        )
        return mark_safe(f'<b>{total}</b> questions')
    question_count.short_description = 'Questions'

    def bloom_distribution_preview(self, obj):
        dist = obj.get_bloom_distribution()
        if not dist:
            return 'Not set'
        colors = {
            'Remember':   '#4CAF50',
            'Understand': '#2196F3',
            'Apply':      '#FF9800',
            'Analyze':    '#9C27B0',
            'Evaluate':   '#F44336',
            'Create':     '#009688',
        }
        rows = ''
        for level, pct in dist.items():
            color = colors.get(level, '#888')
            rows += (
                f'<tr>'
                f'<td style="padding:3px 8px;">'
                f'<span style="background:{color}; color:#fff; padding:2px 8px;'
                f'border-radius:10px; font-size:12px;">{level}</span></td>'
                f'<td style="padding:3px 8px;"><b>{pct}%</b></td>'
                f'</tr>'
            )
        return mark_safe(f'<table>{rows}</table>')
    bloom_distribution_preview.short_description = "Bloom's Distribution"

    def sections_preview(self, obj):
        sections = obj.get_sections()
        if not sections:
            return 'No sections configured'
        rows = ''
        for s in sections:
            rows += (
                f'<tr>'
                f'<td style="padding:4px 10px; border:1px solid #ddd;">'
                f'<b>{s.get("name", "")}</b></td>'
                f'<td style="padding:4px 10px; border:1px solid #ddd;">'
                f'{s.get("marks_per_q", "")} marks/q</td>'
                f'<td style="padding:4px 10px; border:1px solid #ddd;">'
                f'{s.get("num_questions", "")} questions</td>'
                f'</tr>'
            )
        return mark_safe(
            f'<table style="border-collapse:collapse;">{rows}</table>'
        )
    sections_preview.short_description = 'Sections'

    def paper_summary(self, obj):
        paper = obj.get_generated_paper()
        sections = paper.get('sections', [])
        if not sections:
            return 'No questions generated yet'
        html = ''
        for sec in sections:
            html += (
                f'<h4 style="margin:10px 0 4px;">'
                f'{sec["name"]} ({sec["total_marks"]} Marks)</h4><ol>'
            )
            for q in sec.get('questions', []):
                bloom = q.get('bloom_level', '')
                marks = q.get('marks', '')
                unit = q.get('unit_number', '')
                text = q.get('question_text', '')
                html += (
                    f'<li style="margin-bottom:6px;">{text} '
                    f'<span style="color:#888; font-size:11px;">'
                    f'[{marks}M | {bloom} | Unit {unit}]</span></li>'
                )
            html += '</ol>'
        return mark_safe(html)
    paper_summary.short_description = 'Full Paper Preview'

    actions = ['delete_pdf_files']

    def delete_pdf_files(self, request, queryset):
        import os
        from django.conf import settings
        deleted = 0
        for paper in queryset:
            if paper.pdf_file:
                path = os.path.join(settings.MEDIA_ROOT, str(paper.pdf_file))
                if os.path.exists(path):
                    os.remove(path)
                    paper.pdf_file = None
                    paper.save()
                    deleted += 1
        self.message_user(request, f'{deleted} PDF file(s) deleted.')
    delete_pdf_files.short_description = 'Delete PDF files for selected papers'


# ── Admin Site Branding ───────────────────────────────────────────────
admin.site.site_header  = 'QPGen Administration'
admin.site.site_title   = 'QPGen Admin'
admin.site.index_title  = 'Question Paper Generator — Admin Panel'