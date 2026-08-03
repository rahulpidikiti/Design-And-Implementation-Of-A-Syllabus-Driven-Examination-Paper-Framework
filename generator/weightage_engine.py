def compute_weightage(units, mode, total_marks, custom_weights=None):
    """
    Compute mark distribution per unit.
    
    modes:
      'equal'  - each unit gets total_marks / num_units
      'auto'   - proportional to topic count
      'custom' - use provided custom_weights dict {unit_number: percentage}
    
    Returns: dict {unit_number: marks}
    """
    num_units = len(units)
    if num_units == 0:
        return {}

    result = {}

    if mode == 'equal':
        marks_each = round(total_marks / num_units)
        for u in units:
            result[u.unit_number] = marks_each

    elif mode == 'auto':
        total_topics = sum(u.topic_count for u in units) or 1
        remaining = total_marks
        sorted_units = sorted(units, key=lambda x: x.unit_number)
        for i, u in enumerate(sorted_units):
            if i == len(sorted_units) - 1:
                result[u.unit_number] = remaining
            else:
                marks = round((u.topic_count / total_topics) * total_marks)
                result[u.unit_number] = marks
                remaining -= marks

    elif mode == 'custom' and custom_weights:
        total_pct = sum(float(v) for v in custom_weights.values()) or 100
        for u in units:
            pct = float(custom_weights.get(str(u.unit_number), 100 / num_units))
            result[u.unit_number] = round((pct / total_pct) * total_marks)

    return result