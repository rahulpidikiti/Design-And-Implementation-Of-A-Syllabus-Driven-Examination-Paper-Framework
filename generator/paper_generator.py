import random
from .bloom_controller import (
    assign_bloom_levels_to_questions,
    get_bloom_verb,
    DEFAULT_DISTRIBUTION
)
from .weightage_engine import compute_weightage


SHORT_TEMPLATES = [
    "Define {topic}.",
    "What is {topic}?",
    "What do you mean by {topic}?",
    "State the concept of {topic}.",
    "List any two features of {topic}.",
    "Mention any two advantages of {topic}.",
    "Write a short note on {topic}.",
    "Give the definition of {topic}.",
    "What are the types of {topic}?",
    "Name any two components of {topic}.",
]

MEDIUM_TEMPLATES = [
    "Explain {topic} with a neat diagram.",
    "Describe {topic} with suitable examples.",
    "Discuss the significance of {topic} in detail.",
    "What are the key components of {topic}? Explain briefly.",
    "How does {topic} work? Explain with an example.",
    "What are the advantages and disadvantages of {topic}?",
    "Illustrate the concept of {topic} with a diagram.",
    "Compare {topic} with related concepts and highlight the differences.",
    "Explain the working of {topic} with a block diagram.",
    "Describe the types of {topic} with examples.",
]

LONG_TEMPLATES = [
    "Explain {topic} in detail with architecture diagram and examples.",
    "Discuss the working principles of {topic} comprehensively with a neat diagram.",
    "Analyze {topic} and explain its real-world applications in detail.",
    "Describe the architecture and advantages of {topic} with suitable diagrams.",
    "What is {topic}? Explain its types, features, and working with neat diagrams.",
    "Discuss {topic} in detail. How is it used in modern systems? Explain with examples.",
    "Explain the concept of {topic}. Describe its components, working, and applications.",
    "With the help of a neat diagram, explain the architecture of {topic} in detail.",
    "Describe {topic} comprehensively. What are its advantages, limitations, and use cases?",
    "Explain {topic} and compare it with alternative approaches. Support with diagrams.",
]

BLOOM_VERB_TEMPLATES = {
    'Remember':   "Define {topic} and list its key characteristics.",
    'Understand': "Explain {topic} in your own words with suitable examples.",
    'Apply':      "Demonstrate how {topic} is applied in a real-world scenario.",
    'Analyze':    "Analyze the components of {topic} and explain how they interact.",
    'Evaluate':   "Evaluate the advantages and limitations of {topic} with justification.",
    'Create':     "Design a system or solution using {topic} and explain your approach.",
}


def pick_template(topic, bloom_level, marks, used_set):
    topic = topic.strip()

    if marks <= 2:
        pool = SHORT_TEMPLATES
    elif marks <= 8:
        pool = MEDIUM_TEMPLATES
    else:
        pool = LONG_TEMPLATES

    bloom_template = BLOOM_VERB_TEMPLATES.get(bloom_level, '')
    candidates = []
    if bloom_template and marks > 2:
        candidates.append(bloom_template.format(topic=topic))

    shuffled_pool = pool.copy()
    random.shuffle(shuffled_pool)
    for t in shuffled_pool:
        candidates.append(t.format(topic=topic))

    for candidate in candidates:
        key = candidate.lower().strip()
        if key not in used_set:
            used_set.add(key)
            return candidate

    verb = get_bloom_verb(bloom_level)
    forced = f"{verb} {topic} and explain its relevance with examples."
    used_set.add(forced.lower().strip())
    return forced


def generate_paper(syllabus, units, sections_config, weightage_mode,
                   total_marks, bloom_distribution, custom_weights=None):

    if not bloom_distribution:
        bloom_distribution = DEFAULT_DISTRIBUTION

    units = list(units)

    if not units:
        from .models import Unit
        dummy = Unit()
        dummy.unit_number = 1
        dummy.unit_name = syllabus.title
        dummy.topic_count = 1
        dummy.topics_json = f'["{syllabus.title}"]'
        units = [dummy]

    unit_marks = compute_weightage(units, weightage_mode, total_marks, custom_weights)
    total_unit_marks = sum(unit_marks.values()) or 1

    paper = {
        'title': syllabus.title,
        'subject_code': syllabus.subject_code,
        'total_marks': total_marks,
        'sections': [],
    }

    global_used = set()

    for section in sections_config:
        sec_name    = section.get('name', 'Section')
        marks_per_q = int(section.get('marks_per_q', 2))
        num_q       = int(section.get('num_questions', 5))
        or_format   = section.get('or_format', False)  # ← NEW
        sec_total   = marks_per_q * num_q

        # ── OR format: 2 questions per unit, answer any one ──────────
        if or_format:
            or_groups = []

            for unit in units:
                topics = unit.get_topics() if hasattr(unit, 'get_topics') else []
                if not topics:
                    topics = [unit.unit_name]

                # Pick 2 different topics for this unit
                shuffled = topics.copy()
                random.shuffle(shuffled)
                if len(shuffled) < 2:
                    shuffled = shuffled * 2
                topic_a = shuffled[0]
                topic_b = shuffled[1]

                # Assign bloom levels
                bloom_levels = list(bloom_distribution.keys())
                bloom_a = random.choice(bloom_levels)
                bloom_b = random.choice(bloom_levels)

                q_a = {
                    'unit_number':  unit.unit_number,
                    'unit_name':    unit.unit_name,
                    'topic':        topic_a,
                    'marks':        marks_per_q,
                    'bloom_level':  bloom_a,
                    'bloom_verb':   get_bloom_verb(bloom_a),
                    'question_text': pick_template(topic_a, bloom_a, marks_per_q, global_used),
                }
                q_b = {
                    'unit_number':  unit.unit_number,
                    'unit_name':    unit.unit_name,
                    'topic':        topic_b,
                    'marks':        marks_per_q,
                    'bloom_level':  bloom_b,
                    'bloom_verb':   get_bloom_verb(bloom_b),
                    'question_text': pick_template(topic_b, bloom_b, marks_per_q, global_used),
                }

                or_groups.append({
                    'unit_number': unit.unit_number,
                    'unit_name':   unit.unit_name,
                    'question_a':  q_a,
                    'question_b':  q_b,
                    'marks':       marks_per_q,
                })

            paper['sections'].append({
                'name':             sec_name,
                'marks_per_question': marks_per_q,
                'total_marks':      marks_per_q * len(units),
                'or_format':        True,
                'or_groups':        or_groups,
            })

        # ── Normal format ─────────────────────────────────────────────
        else:
            questions = []
            assigned  = 0

            for idx, unit in enumerate(units):
                topics = unit.get_topics() if hasattr(unit, 'get_topics') else []
                if not topics:
                    topics = [unit.unit_name]

                proportion = unit_marks.get(unit.unit_number, 0) / total_unit_marks
                if idx == len(units) - 1:
                    unit_q_count = num_q - assigned
                else:
                    unit_q_count = max(1, round(proportion * num_q))

                unit_q_count = min(unit_q_count, num_q - assigned)
                if unit_q_count <= 0:
                    continue
                assigned += unit_q_count

                shuffled = topics.copy()
                random.shuffle(shuffled)
                topic_pool = []
                while len(topic_pool) < unit_q_count:
                    topic_pool.extend(shuffled)
                topic_pool = topic_pool[:unit_q_count]

                for j in range(unit_q_count):
                    questions.append({
                        'unit_number':   unit.unit_number,
                        'unit_name':     unit.unit_name,
                        'topic':         topic_pool[j],
                        'marks':         marks_per_q,
                        'bloom_level':   '',
                        'bloom_verb':    '',
                        'question_text': '',
                    })

            while len(questions) < num_q:
                last  = units[-1]
                topics = last.get_topics() if hasattr(last, 'get_topics') else [last.unit_name]
                questions.append({
                    'unit_number':   last.unit_number,
                    'unit_name':     last.unit_name,
                    'topic':         random.choice(topics),
                    'marks':         marks_per_q,
                    'bloom_level':   '',
                    'bloom_verb':    '',
                    'question_text': '',
                })

            questions = assign_bloom_levels_to_questions(questions, bloom_distribution)

            for q in questions:
                q['bloom_verb']    = get_bloom_verb(q['bloom_level'])
                q['question_text'] = pick_template(
                    q['topic'], q['bloom_level'], q['marks'], global_used
                )

            paper['sections'].append({
                'name':               sec_name,
                'marks_per_question': marks_per_q,
                'total_marks':        sec_total,
                'or_format':          False,
                'questions':          questions,
            })

    return paper