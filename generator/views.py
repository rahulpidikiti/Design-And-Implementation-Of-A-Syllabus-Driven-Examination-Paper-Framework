from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.http import FileResponse, Http404
from django.utils.text import slugify
import json
import os

from .models import Syllabus, Unit, QuestionPaper
from .syllabus_extractor import extract_text_from_pdf, extract_units_and_topics
from .paper_generator import generate_paper
from .pdf_export import export_paper_to_pdf


# ── Auth Views ────────────────────────────────────────────────────────

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'generator/login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Account created! Welcome, {user.username}.')
            return redirect('dashboard')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{error}')
    else:
        form = UserCreationForm()
    return render(request, 'generator/register.html', {'form': form})


# ── Dashboard ─────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    syllabi       = Syllabus.objects.filter(user=request.user)
    recent_papers = QuestionPaper.objects.filter(user=request.user)[:5]
    return render(request, 'generator/dashboard.html', {
        'syllabi':       syllabi,
        'recent_papers': recent_papers,
    })


# ── Syllabus Views ────────────────────────────────────────────────────

@login_required
def upload_syllabus(request):
    if request.method == 'POST':
        title        = request.POST.get('title', '').strip()
        subject_code = request.POST.get('subject_code', '').strip()
        file         = request.FILES.get('file')

        if not title:
            messages.error(request, 'Subject name is required.')
            return render(request, 'generator/upload_syllabus.html')

        if not file:
            messages.error(request, 'Please upload a PDF file.')
            return render(request, 'generator/upload_syllabus.html')

        if not file.name.endswith('.pdf'):
            messages.error(request, 'Only PDF files are accepted.')
            return render(request, 'generator/upload_syllabus.html')

        # Save syllabus record
        syllabus = Syllabus.objects.create(
            user=request.user,
            title=title,
            subject_code=subject_code,
            file=file,
            is_processed=False,
        )

        # Extract text from PDF
        text = extract_text_from_pdf(syllabus.file.path)
        syllabus.extracted_text = text

        # Extract units and topics
        units_data = extract_units_and_topics(text)

        # Save units to DB
        Unit.objects.filter(syllabus=syllabus).delete()
        for u in units_data:
            unit = Unit(
                syllabus=syllabus,
                unit_number=u['unit_number'],
                unit_name=u['unit_name'],
            )
            unit.set_topics(u['topics'])
            unit.save()

        syllabus.is_processed = True
        syllabus.save()

        messages.success(
            request,
            f'Syllabus "{title}" uploaded successfully! '
            f'Found {len(units_data)} units.'
        )
        return redirect('syllabus_detail', pk=syllabus.pk)

    return render(request, 'generator/upload_syllabus.html')


@login_required
def syllabus_detail(request, pk):
    syllabus = get_object_or_404(Syllabus, pk=pk, user=request.user)
    units    = syllabus.units.all()
    return render(request, 'generator/syllabus_detail.html', {
        'syllabus': syllabus,
        'units':    units,
    })


@login_required
def delete_syllabus(request, pk):
    syllabus = get_object_or_404(Syllabus, pk=pk, user=request.user)
    if request.method == 'POST':
        title = syllabus.title
        # Delete uploaded PDF file from disk
        if syllabus.file:
            full_path = syllabus.file.path
            if os.path.exists(full_path):
                os.remove(full_path)
        syllabus.delete()  # cascades to Units and QuestionPapers
        messages.success(
            request,
            f'Syllabus "{title}" and all its papers deleted.'
        )
    return redirect('dashboard')


# ── Edit Unit Topics ──────────────────────────────────────────────────

@login_required
def edit_unit_topics(request, unit_pk):
    unit     = get_object_or_404(Unit, pk=unit_pk)
    syllabus = get_object_or_404(Syllabus, pk=unit.syllabus.pk, user=request.user)

    if request.method == 'POST':
        action = request.POST.get('action', '')

        # ── Delete a topic ────────────────────────────────────────────
        if action == 'delete':
            topic_index = int(request.POST.get('topic_index', -1))
            topics = unit.get_topics()
            if 0 <= topic_index < len(topics):
                removed = topics.pop(topic_index)
                unit.set_topics(topics)
                unit.save()
                messages.success(request, f'Topic "{removed}" removed.')
            return redirect('edit_unit_topics', unit_pk=unit.pk)

        # ── Add a new topic ───────────────────────────────────────────
        elif action == 'add':
            new_topic = request.POST.get('new_topic', '').strip()
            if new_topic:
                topics = unit.get_topics()
                if new_topic not in topics:
                    topics.append(new_topic)
                    unit.set_topics(topics)
                    unit.save()
                    messages.success(request, f'Topic "{new_topic}" added.')
                else:
                    messages.warning(
                        request,
                        f'Topic "{new_topic}" already exists.'
                    )
            else:
                messages.error(request, 'Topic name cannot be empty.')
            return redirect('edit_unit_topics', unit_pk=unit.pk)

        # ── Edit an existing topic ────────────────────────────────────
        elif action == 'edit':
            topic_index  = int(request.POST.get('topic_index', -1))
            edited_topic = request.POST.get('edited_topic', '').strip()
            topics = unit.get_topics()
            if 0 <= topic_index < len(topics) and edited_topic:
                old = topics[topic_index]
                topics[topic_index] = edited_topic
                unit.set_topics(topics)
                unit.save()
                messages.success(
                    request,
                    f'Topic updated: "{old}" → "{edited_topic}".'
                )
            else:
                messages.error(request, 'Invalid topic or empty value.')
            return redirect('edit_unit_topics', unit_pk=unit.pk)

        # ── Save all topics at once ───────────────────────────────────
        elif action == 'save_all':
            all_topics = request.POST.getlist('topics[]')
            cleaned    = [t.strip() for t in all_topics if t.strip()]
            unit.set_topics(cleaned)
            unit.save()
            messages.success(
                request,
                f'All topics saved for Unit {unit.unit_number}: {unit.unit_name}.'
            )
            return redirect('syllabus_detail', pk=syllabus.pk)

    topics = unit.get_topics()
    return render(request, 'generator/edit_unit_topics.html', {
        'unit':     unit,
        'syllabus': syllabus,
        'topics':   topics,
    })


# ── Paper Generation Views ────────────────────────────────────────────

@login_required
def generate_paper_view(request, syllabus_pk):
    syllabus = get_object_or_404(Syllabus, pk=syllabus_pk, user=request.user)
    units    = syllabus.units.all()

    if request.method == 'POST':
        title          = request.POST.get('title', '').strip()
        exam_type      = request.POST.get('exam_type', 'End Semester Exam').strip()
        total_marks    = int(request.POST.get('total_marks', 100))
        duration_hours = int(request.POST.get('duration_hours', 3))
        weightage_mode = request.POST.get('weightage_mode', 'equal')

        if not title:
            messages.error(request, 'Paper title is required.')
            return render(request, 'generator/generate_paper.html', {
                'syllabus': syllabus,
                'units':    units,
            })

        # ── Build sections from dynamic POST fields ───────────────────
        sections = []
        i = 0
        while f'section_name_{i}' in request.POST:
            name      = request.POST.get(f'section_name_{i}', '').strip()
            marks     = request.POST.get(f'marks_per_q_{i}', '2').strip()
            num_q     = request.POST.get(f'num_questions_{i}', '5').strip()
            or_format = request.POST.get(f'or_format_{i}', 'off') == 'on'

            if name:
                try:
                    sections.append({
                        'name':          name,
                        'marks_per_q':   int(marks) if marks else 2,
                        'num_questions': int(num_q) if num_q else 5,
                        'or_format':     or_format,
                    })
                except ValueError:
                    pass
            i += 1

        # Default sections if none provided
        if not sections:
            sections = [
                {
                    'name':          'Part A',
                    'marks_per_q':   2,
                    'num_questions': 10,
                    'or_format':     False,
                },
                {
                    'name':          'Part B',
                    'marks_per_q':   13,
                    'num_questions': 5,
                    'or_format':     True,
                },
            ]

        # ── Bloom distribution ────────────────────────────────────────
        bloom_dist = {
            'Remember':   int(request.POST.get('bloom_remember',   20)),
            'Understand': int(request.POST.get('bloom_understand', 20)),
            'Apply':      int(request.POST.get('bloom_apply',      20)),
            'Analyze':    int(request.POST.get('bloom_analyze',    15)),
            'Evaluate':   int(request.POST.get('bloom_evaluate',   15)),
            'Create':     int(request.POST.get('bloom_create',     10)),
        }

        # ── Custom weightage ──────────────────────────────────────────
        custom_weights = {}
        for unit in units:
            key = f'custom_weight_{unit.unit_number}'
            if key in request.POST:
                custom_weights[str(unit.unit_number)] = request.POST[key]

        # ── Generate paper ────────────────────────────────────────────
        paper_data = generate_paper(
            syllabus=syllabus,
            units=units,
            sections_config=sections,
            weightage_mode=weightage_mode,
            total_marks=total_marks,
            bloom_distribution=bloom_dist,
            custom_weights=custom_weights,
        )

        # ── Save QuestionPaper to DB ──────────────────────────────────
        qp = QuestionPaper(
            user=request.user,
            syllabus=syllabus,
            title=title,
            exam_type=exam_type,
            total_marks=total_marks,
            duration_hours=duration_hours,
            weightage_mode=weightage_mode,
        )
        qp.set_sections(sections)
        qp.set_generated_paper(paper_data)
        qp.bloom_distribution_json = json.dumps(bloom_dist)
        qp.custom_weightage_json   = json.dumps(custom_weights)
        qp.save()

        messages.success(
            request,
            f'Question paper "{title}" generated successfully!'
        )
        return redirect('paper_preview', pk=qp.pk)

    return render(request, 'generator/generate_paper.html', {
        'syllabus': syllabus,
        'units':    units,
    })


# ── Paper Preview ─────────────────────────────────────────────────────

@login_required
def paper_preview(request, pk):
    qp         = get_object_or_404(QuestionPaper, pk=pk, user=request.user)
    paper_data = qp.get_generated_paper()
    return render(request, 'generator/paper_preview.html', {
        'qp':         qp,
        'paper_data': paper_data,
    })


# ── Download PDF ──────────────────────────────────────────────────────

@login_required
def download_pdf(request, pk):
    qp         = get_object_or_404(QuestionPaper, pk=pk, user=request.user)
    paper_data = qp.get_generated_paper()

    filename = f'qp_{slugify(qp.title)}_{qp.pk}.pdf'
    rel_path = export_paper_to_pdf(qp, paper_data, filename)

    qp.pdf_file = rel_path
    qp.save()

    from django.conf import settings
    full_path = os.path.join(settings.MEDIA_ROOT, rel_path)
    if os.path.exists(full_path):
        return FileResponse(
            open(full_path, 'rb'),
            as_attachment=True,
            filename=filename
        )
    raise Http404('PDF not found')


# ── Delete Paper ──────────────────────────────────────────────────────

@login_required
def delete_paper(request, pk):
    qp = get_object_or_404(QuestionPaper, pk=pk, user=request.user)
    if request.method == 'POST':
        title = qp.title
        # Delete PDF file from disk if exists
        if qp.pdf_file:
            from django.conf import settings
            full_path = os.path.join(settings.MEDIA_ROOT, str(qp.pdf_file))
            if os.path.exists(full_path):
                os.remove(full_path)
        qp.delete()
        messages.success(request, f'Paper "{title}" deleted successfully.')
    return redirect('dashboard')


# ── All Papers ────────────────────────────────────────────────────────

@login_required
def all_papers(request):
    papers = QuestionPaper.objects.filter(user=request.user)
    return render(request, 'generator/all_papers.html', {'papers': papers})