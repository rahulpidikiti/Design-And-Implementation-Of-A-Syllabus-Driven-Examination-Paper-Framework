import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer,
    Table, TableStyle, HRFlowable
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from django.conf import settings


BLOOM_COLORS = {
    'Remember':   '#4CAF50',
    'Understand': '#2196F3',
    'Apply':      '#FF9800',
    'Analyze':    '#9C27B0',
    'Evaluate':   '#F44336',
    'Create':     '#009688',
}


def export_paper_to_pdf(question_paper, paper_data, output_filename):
    """
    Generate a formatted A4 PDF question paper.
    Supports both normal and Either/Or (or_format) sections.
    Returns the relative path to the saved PDF.
    """
    output_dir  = os.path.join(settings.MEDIA_ROOT, 'generated_papers')
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, output_filename)

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=2.0 * cm,
        leftMargin=2.0 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )

    # ── Styles ────────────────────────────────────────────────────────
    styles = getSampleStyleSheet()

    inst_style = ParagraphStyle(
        'InstName',
        fontSize=13,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold',
        spaceAfter=2,
        spaceBefore=0,
    )
    title_style = ParagraphStyle(
        'PaperTitle',
        fontSize=11,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold',
        spaceAfter=2,
        spaceBefore=0,
    )
    meta_style = ParagraphStyle(
        'Meta',
        fontSize=9,
        alignment=TA_CENTER,
        fontName='Helvetica',
        spaceAfter=2,
        spaceBefore=0,
    )
    note_style = ParagraphStyle(
        'Note',
        fontSize=8,
        alignment=TA_CENTER,
        fontName='Helvetica-Oblique',
        spaceAfter=2,
        spaceBefore=0,
        textColor=colors.HexColor('#555555'),
    )
    section_style = ParagraphStyle(
        'Section',
        fontSize=10,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold',
        spaceBefore=6,
        spaceAfter=3,
        textColor=colors.HexColor('#1a1a2e'),
    )
    question_style = ParagraphStyle(
        'Question',
        fontSize=9,
        fontName='Helvetica',
        spaceAfter=1,
        spaceBefore=0,
        leading=12,
    )
    or_divider_style = ParagraphStyle(
        'OrDivider',
        fontSize=9,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold',
        spaceBefore=1,
        spaceAfter=1,
        textColor=colors.HexColor('#1a1a2e'),
    )

    # ── Helper: right side marks/bloom/unit cell ──────────────────────
    def right_cell(marks, bloom_level, unit_no):
        bloom_color = BLOOM_COLORS.get(bloom_level, '#888888')
        return Paragraph(
            f"<b>[{marks} M]</b><br/>"
            f"<font size='7' color='{bloom_color}'>[{bloom_level}]</font><br/>"
            f"<font size='6' color='grey'>Unit {unit_no}</font>",
            ParagraphStyle(
                'RightCell',
                fontSize=9,
                alignment=TA_RIGHT,
                leading=11,
                spaceAfter=0,
                spaceBefore=0,
            )
        )

    # ── Helper: wrap question into 2-column table ─────────────────────
    def make_question_table(left_para, right_para):
        t = Table(
            [[left_para, right_para]],
            colWidths=[13.5 * cm, 3.0 * cm],
        )
        t.setStyle(TableStyle([
            ('VALIGN',        (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING',    (0, 0), (-1, -1), 1),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('LEFTPADDING',   (0, 0), (-1, -1), 0),
            ('RIGHTPADDING',  (0, 0), (-1, -1), 0),
        ]))
        return t

    story = []

    # ── Header ────────────────────────────────────────────────────────
    story.append(Paragraph(
        "Dhanalakshmi Srinivasan University", inst_style
    ))

    subject_line = paper_data.get('title', 'Question Paper')
    if paper_data.get('subject_code'):
        subject_line += f"  |  {paper_data['subject_code']}"
    story.append(Paragraph(subject_line, title_style))

    story.append(Paragraph(
        f"{question_paper.exam_type} &nbsp;|&nbsp; "
        f"Duration: {question_paper.duration_hours} Hours &nbsp;|&nbsp; "
        f"Max Marks: {question_paper.total_marks}",
        meta_style
    ))

    story.append(HRFlowable(
        width="100%",
        thickness=1.2,
        color=colors.HexColor('#1a1a2e'),
        spaceAfter=2,
        spaceBefore=1,
    ))

    story.append(Paragraph(
        "Answer ALL questions. Each question carries marks as indicated.",
        note_style
    ))

    story.append(Spacer(1, 0.15 * cm))

    # ── Sections ──────────────────────────────────────────────────────
    for section in paper_data.get('sections', []):
        sec_name  = section.get('name', 'Section')
        sec_total = section.get('total_marks', 0)
        or_format = section.get('or_format', False)

        # Section header
        story.append(Paragraph(
            f"{sec_name}  ({sec_total} Marks)",
            section_style
        ))
        story.append(HRFlowable(
            width="100%",
            thickness=0.5,
            color=colors.grey,
            spaceAfter=3,
            spaceBefore=0,
        ))

        # ── Either/Or format ──────────────────────────────────────────
        if or_format:
            or_groups = section.get('or_groups', [])

            for i, group in enumerate(or_groups, 1):
                q_a     = group.get('question_a', {})
                q_b     = group.get('question_b', {})
                marks   = group.get('marks', 0)
                unit_no = group.get('unit_number', '')

                # Question (a)
                left_a = Paragraph(
                    f"<b>{i}.</b> (a) &nbsp;{q_a.get('question_text', '')}",
                    question_style
                )
                right_a = right_cell(marks, q_a.get('bloom_level', ''), unit_no)
                story.append(make_question_table(left_a, right_a))

                # (OR) divider
                story.append(Paragraph("(OR)", or_divider_style))

                # Question (b)
                left_b = Paragraph(
                    f"&nbsp;&nbsp;&nbsp;&nbsp;(b) &nbsp;{q_b.get('question_text', '')}",
                    question_style
                )
                right_b = right_cell(marks, q_b.get('bloom_level', ''), unit_no)
                story.append(make_question_table(left_b, right_b))

                # Thin dashed separator between OR groups
                if i < len(or_groups):
                    story.append(HRFlowable(
                        width="100%",
                        thickness=0.3,
                        color=colors.HexColor('#cccccc'),
                        dash=(2, 3),
                        spaceAfter=2,
                        spaceBefore=2,
                    ))

        # ── Normal format ─────────────────────────────────────────────
        else:
            questions = section.get('questions', [])

            for i, q in enumerate(questions, 1):
                bloom_level = q.get('bloom_level', '')
                marks       = q.get('marks', 0)
                q_text      = q.get('question_text', '').strip()
                unit_no     = q.get('unit_number', '')

                left  = Paragraph(
                    f"<b>{i}.</b> &nbsp;{q_text}",
                    question_style
                )
                right = right_cell(marks, bloom_level, unit_no)
                story.append(make_question_table(left, right))

        story.append(Spacer(1, 0.2 * cm))

    # ── Build PDF ─────────────────────────────────────────────────────
    doc.build(story)
    return os.path.join('generated_papers', output_filename)