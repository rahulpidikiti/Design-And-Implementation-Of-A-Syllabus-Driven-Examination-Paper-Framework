import re
import io
import fitz  # PyMuPDF

try:
    import pytesseract
    pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
except ImportError:
    pass


def extract_text_from_pdf(file_path):
    """
    Try direct text extraction first.
    If result is too short (image-based PDF), fall back to OCR.
    """
    text = ""
    try:
        doc = fitz.open(file_path)
        for page in doc:
            text += page.get_text()
        doc.close()
    except Exception as e:
        print(f"PDF text extraction error: {e}")

    if len(text.strip()) < 100:
        print("Text too short, switching to OCR...")
        text = extract_text_via_ocr(file_path)

    print("=== EXTRACTED TEXT PREVIEW ===")
    print(text[:3000])
    print("==============================")
    return text


def extract_text_via_ocr(file_path):
    """OCR fallback for image-based PDFs."""
    text = ""
    try:
        import pytesseract
        from PIL import Image

        doc = fitz.open(file_path)
        for page_num, page in enumerate(doc):
            mat = fitz.Matrix(300 / 72, 300 / 72)
            pix = page.get_pixmap(matrix=mat)
            img_data = pix.tobytes("png")
            img = Image.open(io.BytesIO(img_data))
            page_text = pytesseract.image_to_string(img, config='--psm 6')
            text += page_text + "\n"
            print(f"OCR completed for page {page_num + 1}")
        doc.close()
    except ImportError:
        print("ERROR: Run: pip install pytesseract Pillow")
    except Exception as e:
        print(f"OCR error: {e}")
    return text


def detect_syllabus_format(text):
    """
    Auto-detect topic separator format: 'dash', 'comma', or 'mixed'.
    """
    dash_count  = len(re.findall(r'\s[–—]\s', text))
    comma_count = len(re.findall(r',\s+[A-Z][a-z]', text))

    print(f"Format detection — dashes: {dash_count}, commas: {comma_count}")

    if dash_count > comma_count:
        fmt = 'dash'
    elif comma_count > dash_count:
        fmt = 'comma'
    else:
        fmt = 'mixed'

    print(f"Detected syllabus format: {fmt}")
    return fmt


def find_unit_matches(text):
    """
    Find ALL unit headers regardless of whether they have hours or not.

    Handles ALL of these formats:
      UNIT I    INTRODUCTION         9 Hours   ← table style with hours
      UNIT II   CLOUD ENABLING...    9 Hours
      UNIT IV | RESOURCE MGMT...   | 9 Hours   ← pipe separated table
      UNIT VI   RECENT TRENDS                  ← without hours
      UNIT I  : INTRODUCTION                   ← with colon
    """
    roman_map = {
        'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5,
        'VI': 6, 'VII': 7, 'VIII': 8, 'IX': 9, 'X': 10
    }

    def roman_to_int(s):
        return roman_map.get(s.upper().strip(), None)

    # ── Strategy 1: Match "UNIT I  INTRODUCTION  9 Hours" (with hours) ──
    # This is the most reliable pattern for CC syllabus
    pattern_with_hours = re.compile(
        r'UNIT\s+([IVXivx]+|[IVX]+\s+[IVX]+|\d+)\s*\|?\s*([\w\s,&/()\-]+?)\s*\|?\s*\d+\s*Hours?',
        re.IGNORECASE
    )

    # ── Strategy 2: Match any UNIT header line ──
    pattern_any = re.compile(
        r'(?:^|\n)[ \t]*UNIT\s+([IVXivx]+|\d+)[ \t]*[:\|\-–]?[ \t]*([^\n]{2,80})',
        re.IGNORECASE | re.MULTILINE
    )

    # Try pattern with hours first
    matches_with_hours = list(pattern_with_hours.finditer(text))

    # Also try any pattern
    matches_any = list(pattern_any.finditer(text))

    # Use whichever found more units
    raw_matches = matches_with_hours if len(matches_with_hours) >= len(matches_any) else matches_any

    print(f"Strategy 1 found: {len(matches_with_hours)} units")
    print(f"Strategy 2 found: {len(matches_any)} units")
    print(f"Using: {'Strategy 1' if len(matches_with_hours) >= len(matches_any) else 'Strategy 2'}")

    parsed = []
    seen_nums = set()

    for match in raw_matches:
        num_str  = match.group(1).strip()
        name_raw = match.group(2).strip()

        # Clean unit name
        name_clean = re.sub(r'\s*\|.*$', '', name_raw)            # remove pipe and after
        name_clean = re.sub(r'\s+\d+\s*Hrs?\w*\s*$', '', name_clean, flags=re.IGNORECASE)
        name_clean = re.sub(r'[\-–:]+$', '', name_clean).strip()
        name_clean = re.sub(r'\s+\d+\s*$', '', name_clean).strip()
        name_clean = name_clean.strip('|').strip()

        if not name_clean or len(name_clean) < 2:
            continue

        # Convert roman numeral to int
        try:
            num = int(num_str)
        except ValueError:
            num = roman_to_int(num_str) or (len(parsed) + 1)

        # Skip duplicates
        if num in seen_nums:
            continue
        seen_nums.add(num)

        parsed.append({
            'match':       match,
            'unit_number': num,
            'unit_name':   name_clean,
        })

    # Sort by unit number to ensure correct order
    parsed.sort(key=lambda x: x['unit_number'])

    return parsed


def extract_units_and_topics(text):
    """
    Main function: extract all units and their topics from syllabus text.
    """
    units = []
    syllabus_format = detect_syllabus_format(text)
    parsed_units    = find_unit_matches(text)

    if not parsed_units:
        print("WARNING: No UNIT headers found.")
        return []

    print(f"Found {len(parsed_units)} unit(s)")

    for i, unit_info in enumerate(parsed_units):
        match      = unit_info['match']
        num        = unit_info['unit_number']
        unit_name  = unit_info['unit_name']

        # Body = text from end of this header to start of next header
        start = match.end()
        end   = parsed_units[i + 1]['match'].start() \
                if i + 1 < len(parsed_units) else len(text)
        body  = text[start:end].strip()

        # Strip any nested UNIT references from body
        body = re.sub(
            r'UNIT\s+[IVXivx\d]+\s*\|?\s*[^\n]*',
            '',
            body,
            flags=re.IGNORECASE
        )

        topics = parse_topics_auto(body, syllabus_format)

        # Extra safety: filter out noise topics
        topics = [t for t in topics if is_valid_topic(t)]

        print(f"Unit {num} ({unit_name}): {len(topics)} topics")
        for t in topics:
            print(f"   - {t}")

        units.append({
            'unit_number': num,
            'unit_name':   unit_name,
            'topics':      topics if topics else [unit_name],
        })

    return units


def parse_topics_auto(body, fmt):
    """Route to the right parser based on detected format."""
    if fmt == 'dash':
        return parse_topics_dash(body)
    elif fmt == 'comma':
        return parse_topics_comma(body)
    else:
        dash_topics  = parse_topics_dash(body)
        comma_topics = parse_topics_comma(body)
        return dash_topics if len(dash_topics) >= len(comma_topics) else comma_topics


def clean_body(body):
    """Remove noise lines common to all syllabus formats."""
    noise_patterns = [
        r'^\s*\d+\s*Hours?\s*$',
        r'^Course\s+(Objectives?|Outcomes?)',
        r'^On\s+Completion',
        r'^Textbooks?',
        r'^Reference\s*(Books?)?',
        r'^L\s*T\s*P',
        r'^\s*\d+\s*$',
        r'^(Articulate|Learn|Develop|Know|Recall|Identify)',
        r'^(To\s+understand|To\s+appreciate|To\s+have|To\s+be|To\s+correctly)',
        r'^(At\s+the\s+end|Students?\s+(can|should|will))',
        r'^\s*[A-Z]{1,3}\s*$',
        r'^\s*\|',
        r'^\s*\+[-+]+\+',
        r'Text\s*books?:?',
        r'^\d+\.\s+[A-Z][a-z]+\s+[A-Z]',
        r'^[A-Z][a-z]+\s+[A-Z]\.',
        r'^UNIT\s+[IVXivx\d]+',
        r'^■',
        r'^•\s*(Articulate|Learn|Develop|Know|Recall|Explain)',
        r'On Completion of the course',
        r'the students should be able',
    ]

    cleaned = []
    for line in body.split('\n'):
        line = line.strip()
        if not line or len(line) < 5:
            continue
        skip = any(re.search(p, line, re.IGNORECASE) for p in noise_patterns)
        if not skip:
            cleaned.append(line)

    return ' '.join(cleaned)


def parse_topics_dash(body):
    """
    Parse topics separated by en-dash (–) or em-dash (—).
    Used in: CC syllabus (Anna University dash format).

    Example: "Introduction to Cloud – Definition – Evolution of Cloud Computing"
    """
    full_text = clean_body(body)

    # Split on en-dash or em-dash
    raw_parts = re.split(r'\s*[–—]\s*', full_text)

    # Also handle spaced hyphen " - " as separator
    final_parts = []
    for part in raw_parts:
        sub = re.split(r'\s+-\s+', part)
        final_parts.extend(sub)

    topics = []
    for part in final_parts:
        part = re.sub(r'^[\•\-\*\d\.\)\(■]+\s*', '', part).strip()
        part = re.sub(r'\s+', ' ', part)
        if is_valid_topic(part):
            topics.append(part)

    return deduplicate(topics)


def parse_topics_comma(body):
    """
    Parse topics separated by commas in paragraph text.
    Used in: Computer Forensics syllabus (paragraph comma format).
    """
    full_text = clean_body(body)
    raw_parts = re.split(r',\s*', full_text)

    topics = []
    for part in raw_parts:
        part = re.sub(r'^[\•\-\*\d\.\)\(■]+\s*', '', part).strip()
        part = re.sub(r'\s+', ' ', part)

        word_count = len(part.split())
        if word_count < 2:
            continue
        if word_count > 15:
            sub_parts = re.split(r'\s+and\s+', part, flags=re.IGNORECASE)
            for sp in sub_parts:
                sp = sp.strip()
                if is_valid_topic(sp):
                    topics.append(sp)
        else:
            if is_valid_topic(part):
                topics.append(part)

    return deduplicate(topics)


def is_valid_topic(text):
    """Check if a string is a valid topic."""
    text = text.strip()

    if len(text) < 5:
        return False
    if text.isdigit():
        return False
    if re.match(r'^\d+\s*Hours?$', text, re.IGNORECASE):
        return False
    if re.match(r'^[A-Z]{1,3}$', text):
        return False
    if len(text.split()) > 20:
        return False

    skip_starters = [
        'to understand', 'to appreciate', 'to have', 'to be familiar',
        'students can', 'students should', 'at the end', 'on completion',
        'know about', 'recall', 'the students', 'identify the',
        'correctly define', 'recent tools', 'articulate', 'learn the',
        'develop the', 'explain the core',
    ]
    lower = text.lower()
    if any(lower.startswith(s) for s in skip_starters):
        return False

    if re.match(r'^UNIT\s+[IVXivx\d]+', text, re.IGNORECASE):
        return False

    if text.startswith('■') or text.startswith('•'):
        return False

    return True


def deduplicate(topics):
    """Remove duplicates while preserving order."""
    seen   = set()
    result = []
    for t in topics:
        key = t.lower().strip()
        if key not in seen and len(key) > 4:
            seen.add(key)
            result.append(t)
    return result
 