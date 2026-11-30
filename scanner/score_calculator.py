
def calculate_accessibility_score(total_issues, severity_summary):
    """
    Calculates a heuristic accessibility score out of 100.
    This is an estimated project score, not an official WCAG score.
    """

    deductions = {
        "critical": 15,
        "serious": 8,
        "moderate": 4,
        "minor": 1
    }

    total_deduction = 0

    for severity, points in deductions.items():
        issue_count = severity_summary.get(severity, 0)
        total_deduction += issue_count * points

    score = max(0, 100 - total_deduction)

    if score >= 90:
        status = "Excellent"
    elif score >= 75:
        status = "Good"
    elif score >= 50:
        status = "Needs Improvement"
    else:
        status = "Poor"

    return {
        "score": score,
        "status": status,
        "total_issues": total_issues
    }
