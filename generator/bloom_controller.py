import random

BLOOM_LEVELS = ['Remember', 'Understand', 'Apply', 'Analyze', 'Evaluate', 'Create']

BLOOM_KEYWORDS = {
    'Remember':   ['Define', 'List', 'State', 'Name', 'Recall', 'Identify', 'Write', 'Mention', 'Give'],
    'Understand': ['Explain', 'Describe', 'Summarize', 'Discuss', 'Interpret', 'Classify', 'Illustrate'],
    'Apply':      ['Solve', 'Demonstrate', 'Use', 'Compute', 'Calculate', 'Implement', 'Apply', 'Show'],
    'Analyze':    ['Analyze', 'Compare', 'Differentiate', 'Examine', 'Break down', 'Contrast', 'Distinguish'],
    'Evaluate':   ['Evaluate', 'Justify', 'Assess', 'Critique', 'Judge', 'Defend', 'Argue', 'Validate'],
    'Create':     ['Design', 'Construct', 'Develop', 'Formulate', 'Propose', 'Create', 'Build', 'Plan'],
}

DEFAULT_DISTRIBUTION = {
    'Remember':   20,
    'Understand': 20,
    'Apply':      20,
    'Analyze':    15,
    'Evaluate':   15,
    'Create':     10,
}


def get_bloom_verb(level):
    verbs = BLOOM_KEYWORDS.get(level, ['Explain'])
    return random.choice(verbs)


def assign_bloom_levels_to_questions(questions, distribution):
    """
    Assign Bloom levels to questions proportionally based on distribution percentages.
    Ensures exact counts are met and levels are spread evenly (not all grouped together).
    """
    import math

    total = len(questions)
    if total == 0:
        return questions

    # Filter only levels with non-zero percentage
    active = {k: v for k, v in distribution.items() if v > 0}
    if not active:
        active = DEFAULT_DISTRIBUTION

    total_pct = sum(active.values()) or 100

    # Calculate counts per level
    counts = {}
    remaining = total
    levels = list(active.keys())

    for i, level in enumerate(levels):
        if i == len(levels) - 1:
            counts[level] = remaining
        else:
            c = math.floor((active[level] / total_pct) * total)
            counts[level] = max(0, c)
            remaining -= counts[level]

    # Ensure remaining is non-negative
    if remaining < 0:
        # Trim from largest count
        largest = max(counts, key=counts.get)
        counts[largest] += remaining

    # Build ordered level list — INTERLEAVE so same bloom levels aren't all bunched
    level_sequence = []
    for level, count in counts.items():
        level_sequence.extend([level] * count)

    # Interleave: instead of [R,R,R,U,U,U] → [R,U,A,R,U,A,R]
    interleaved = []
    buckets = [[] for _ in range(len(levels))]
    for i, level in enumerate(level_sequence):
        bucket_idx = levels.index(level) if level in levels else 0
        buckets[bucket_idx].append(level)

    max_len = max(len(b) for b in buckets) if buckets else 0
    for i in range(max_len):
        for bucket in buckets:
            if i < len(bucket):
                interleaved.append(bucket[i])

    # Pad or trim to exact total
    while len(interleaved) < total:
        interleaved.append(levels[0])
    interleaved = interleaved[:total]

    # Assign to questions
    for i, q in enumerate(questions):
        level = interleaved[i]
        q['bloom_level'] = level
        q['bloom_verb'] = get_bloom_verb(level)

    return questions