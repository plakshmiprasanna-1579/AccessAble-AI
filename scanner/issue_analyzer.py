"""Normalize axe-core violations into AccessAble AI issue records."""

from scanner.wcag_mapper import map_wcag


def analyze_issues(scan_results):
    violations = scan_results.get("violations", [])
    severity_counts = {"critical": 0, "serious": 0, "moderate": 0, "minor": 0, "unknown": 0}
    priority_order = {"critical": 1, "serious": 2, "moderate": 3, "minor": 4, "unknown": 5}
    analyzed_issues = []

    for violation in violations:
        impact = violation.get("impact") or "unknown"
        if impact not in severity_counts:
            impact = "unknown"
        severity_counts[impact] += 1

        affected_elements = []
        for node in violation.get("nodes", []):
            affected_elements.append({
                "html": node.get("html", ""),
                "target": node.get("target", []),
                "failure_summary": node.get("failureSummary", ""),
                "any": node.get("any", []),
                "all": node.get("all", []),
                "none": node.get("none", []),
            })

        issue_id = violation.get("id", "unknown")
        tags = violation.get("tags", [])
        wcag_info = map_wcag(issue_id, tags)
        analyzed_issues.append({
            "id": issue_id,
            "title": violation.get("help", "Accessibility issue"),
            "description": violation.get("description", ""),
            "severity": impact,
            "priority": priority_order[impact],
            "affected_elements": len(affected_elements),
            "elements": affected_elements,
            "recommendation": violation.get("helpUrl", ""),
            "tags": tags,
            "wcag_reference": wcag_info["criteria"],
            "wcag_level": wcag_info["level"],
            "wcag_name": wcag_info["name"],
            "wcag_guidance": wcag_info["guidance"],
            "wcag_confidence": wcag_info["confidence"],
            "wcag_source": wcag_info["source"],
            "axe_wcag_tags": wcag_info.get("axe_wcag_tags", []),
        })

    analyzed_issues.sort(key=lambda issue: issue["priority"])
    return {
        "total_issues": len(analyzed_issues),
        "severity_summary": severity_counts,
        "issues": analyzed_issues,
    }
