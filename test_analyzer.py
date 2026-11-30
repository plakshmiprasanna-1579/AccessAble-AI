
from scanner.issue_analyzer import analyze_issues

sample_results = {
    "violations": [
        {
            "id": "image-alt",
            "impact": "critical",
            "help": "Images must have alternative text",
            "description": "Image accessibility issue",
            "helpUrl": "https://dequeuniversity.com",
            "nodes": [
                {"target": ["img"]}
            ]
        },
        {
            "id": "color-contrast",
            "impact": "serious",
            "help": "Elements must have sufficient color contrast",
            "description": "Contrast issue",
            "helpUrl": "https://dequeuniversity.com",
            "nodes": [
                {"target": ["p"]}
            ]
        }
    ]
}

result = analyze_issues(sample_results)

print(result)
