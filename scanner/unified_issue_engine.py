"""Merge axe-core and custom findings while avoiding duplicate rule families."""

from scanner.issue_analyzer import analyze_issues
from scanner.score_calculator import calculate_accessibility_score
from scanner.wcag_mapper import map_wcag


def analyze_unified_issues(scan_results):
    axe_report = analyze_issues(scan_results)
    unified_issues = []
    axe_families = set()

    priority_order = {"critical": 1, "serious": 2, "moderate": 3, "minor": 4, "unknown": 5}
    family_aliases = {
        "custom-image-alt": "image-alt",
        "custom-missing-label": "label",
        "custom-missing-language": "html-has-lang",
        "custom-no-main-landmark": "landmark-one-main",
        "custom-missing-title": "document-title",
        "custom-button-name": "button-name",
        "custom-link-name": "link-name",
    }

    for issue in axe_report.get("issues", []):
        family = family_aliases.get(issue.get("id", "unknown"), issue.get("id", "unknown"))
        issue["source"] = "axe-core"
        issue["family"] = family
        axe_families.add(family)
        unified_issues.append(issue)

    for custom_issue in scan_results.get("custom_issues", []):
        issue_id = custom_issue.get("id", "unknown")
        family = family_aliases.get(issue_id, issue_id)
        if family in axe_families:
            continue

        severity = custom_issue.get("severity", "unknown")
        if severity not in priority_order:
            severity = "unknown"
        element = custom_issue.get("element", "")
        wcag_info = map_wcag(family, [])

        unified_issues.append({
            "id": issue_id,
            "family": family,
            "title": custom_issue.get("title", "Accessibility issue"),
            "description": custom_issue.get("details", ""),
            "severity": severity,
            "priority": priority_order[severity],
            "affected_elements": 1,
            "elements": [{
                "html": element,
                "target": [element] if element else [],
                "failure_summary": custom_issue.get("details", ""),
                "any": [], "all": [], "none": []
            }],
            "recommendation": custom_issue.get("recommendation", ""),
            "tags": [],
            "wcag_reference": wcag_info["criteria"],
            "wcag_level": wcag_info["level"],
            "wcag_name": wcag_info["name"],
            "wcag_guidance": wcag_info["guidance"],
            "wcag_confidence": wcag_info["confidence"],
            "wcag_source": wcag_info["source"],
            "source": "custom"
        })

    unified_issues.sort(key=lambda item: item.get("priority", 5))
    severity_summary = {key: 0 for key in ("critical", "serious", "moderate", "minor", "unknown")}
    for issue in unified_issues:
        severity = issue.get("severity", "unknown")
        severity_summary[severity if severity in severity_summary else "unknown"] += 1

    total_issues = len(unified_issues)
    score_result = calculate_accessibility_score(total_issues, severity_summary)
    return {
        "total_issues": total_issues,
        "severity_summary": severity_summary,
        "issues": unified_issues,
        "score": score_result["score"],
        "status": score_result["status"],
        "score_type": "heuristic"
    }
