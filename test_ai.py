from ai_engine.ai_assistant import explain_accessibility_issue

sample_issue = {
    "title": "Images must have alternative text",
    "description": "Some images are missing alternative text.",
    "severity": "critical",
    "affected_elements": 2
}

try:
    result = explain_accessibility_issue(sample_issue)
    print("\nAI EXPLANATION:\n")
    print(result)

except Exception as error:
    print("Error:", error)