<<<<<<< HEAD
# 📄 QPGen — Syllabus-Based Question Paper Generator

A Django-based web application that automatically generates structured examination question papers from uploaded syllabus PDFs. Built as a major project for Computer Science & Engineering at Dhanalakshmi Srinivasan University.

---

## 🚀 Features

- 📤 **Syllabus Upload** — Upload syllabus in PDF format (text-based or scanned/image-based)
- 🔍 **Auto Extraction** — Automatically extracts unit names and topics from syllabus
- ⚖️ **Unit Weightage Modes**
  - Auto Weightage (proportional to topic count)
  - Equal Weightage (all units equal)
  - Custom Weightage (manually set percentages)
- 🧠 **Bloom's Taxonomy** — Distributes questions across all 6 cognitive levels
  - Remember, Understand, Apply, Analyze, Evaluate, Create
- 📝 **Dynamic Section Builder** — Configure Part A, Part B, etc. with custom marks
- 📄 **PDF Export** — Download print-ready question paper as PDF
- 🔐 **User Authentication** — Login, register, and manage your own papers
- 📊 **Dashboard** — View all uploaded syllabi and generated papers

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.x, Django 6.x |
| Database | SQLite3 |
| PDF Extraction | PyMuPDF (fitz) |
| OCR (image PDFs) | Tesseract + pytesseract |
| PDF Generation | ReportLab |
| Frontend | Bootstrap 5, Bootstrap Icons |

---

## 📁 Project Structure
```
qpgen/
├── qpgen/                        # Django project settings
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── generator/                    # Main app
│   ├── models.py                 # Syllabus, Unit, QuestionPaper models
│   ├── views.py                  # All view logic
│   ├── urls.py                   # URL routing
│   ├── forms.py                  # Django forms
│   ├── syllabus_extractor.py     # PDF text extraction + unit/topic parsing
│   ├── paper_generator.py        # Question generation engine
│   ├── bloom_controller.py       # Bloom's Taxonomy distribution
│   ├── weightage_engine.py       # Unit mark distribution
│   ├── pdf_export.py             # ReportLab PDF generation
│   ├── admin.py                  # Django admin config
│   ├── templates/generator/      # HTML templates
│   └── static/generator/        # CSS and JS files
├── media/                        # Uploaded syllabi and generated PDFs
├── manage.py
├── requirements.txt
└── README.md
```

---

## ⚙️ Installation & Setup

### 1. Clone the repository
```bash
git clone https://github.com/rahulpidikiti/qpgen.git
cd qpgen
```

### 2. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 3. Install Tesseract OCR (for scanned/image-based PDFs)
- Download from: https://github.com/UB-Mannheim/tesseract/wiki
- Install to default path: `C:\Program Files\Tesseract-OCR\`

### 4. Run database migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Create admin user
```bash
python manage.py createsuperuser
```

### 6. Start the development server
```bash
python manage.py runserver
```

### 7. Open in browser
```
http://127.0.0.1:8000/
```

---

## 📦 Requirements
```
django>=4.2
PyMuPDF
reportlab
Pillow
pytesseract
anthropic
```

Install all at once:
```bash
pip install django PyMuPDF reportlab Pillow pytesseract anthropic
```

---

## 🔄 Workflow
```
Upload Syllabus PDF
        ↓
Extract Text (PyMuPDF / Tesseract OCR)
        ↓
Detect Format (dash-separated / comma-separated)
        ↓
Extract Units & Topics
        ↓
Set Exam Pattern (marks, sections, weightage, Bloom's)
        ↓
Generate Question Paper
        ↓
Preview & Download PDF
```

---

## 📸 Screenshots

> Dashboard, Syllabus Detail, Generate Paper, and Paper Preview pages.

---

## 👨‍💻 Authors

| Name | Role |
|---|---|
| P. Rahul Kumar | Developer |
| S. Venkata Siva Reddy | Developer |
| M. Venkata Bhanu Prakash | Developer |
| Dr. J. Mercy Geraldine | Project Guide |

**Institution:** Dhanalakshmi Srinivasan University, Trichy, India
**Department:** Computer Science & Engineering

---

## 📜 License

This project is developed for academic purposes at Dhanalakshmi Srinivasan University.

---

## 🙏 Acknowledgements

- Django Framework — https://www.djangoproject.com
- PyMuPDF — https://pymupdf.readthedocs.io
- ReportLab — https://www.reportlab.com
- Tesseract OCR — https://github.com/tesseract-ocr/tesseract
- Bootstrap 5 — https://getbootstrap.com
=======
# Design-And-Implementation-Of-A-Syllabus-Driven-Examination-Paper-Framework
Syllabus-Based Question Paper Generator
>>>>>>> 5945d4c96519f8d1b7b5f6a289f0ee259fda6e15
