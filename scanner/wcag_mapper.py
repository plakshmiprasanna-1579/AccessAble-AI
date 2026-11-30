"""Conservative WCAG mapping: known rules first, axe tags second."""

import re

WCAG_DATABASE = {
    "image-alt": {"criteria": ["1.1.1"], "level": "A", "name": "Non-text Content", "guidance": "Provide meaningful alternative text for informative images."},
    "input-image-alt": {"criteria": ["1.1.1"], "level": "A", "name": "Non-text Content", "guidance": "Provide an accessible name for image buttons."},
    "color-contrast": {"criteria": ["1.4.3"], "level": "AA", "name": "Contrast (Minimum)", "guidance": "Ensure text has sufficient contrast against its background."},
    "label": {"criteria": ["1.3.1", "3.3.2"], "level": "A", "name": "Info and Relationships / Labels or Instructions", "guidance": "Provide clear, programmatically associated form labels."},
    "button-name": {"criteria": ["4.1.2"], "level": "A", "name": "Name, Role, Value", "guidance": "Give buttons an accessible name."},
    "link-name": {"criteria": ["2.4.4"], "level": "A", "name": "Link Purpose (In Context)", "guidance": "Make the purpose of each link understandable."},
    "html-has-lang": {"criteria": ["3.1.1"], "level": "A", "name": "Language of Page", "guidance": "Specify the default language of the page."},
    "html-lang-valid": {"criteria": ["3.1.1"], "level": "A", "name": "Language of Page", "guidance": "Use a valid language identifier for the page."},
    "document-title": {"criteria": ["2.4.2"], "level": "A", "name": "Page Titled", "guidance": "Give each page a descriptive title."},
    "aria-allowed-attr": {"criteria": ["4.1.2"], "level": "A", "name": "Name, Role, Value", "guidance": "Use ARIA attributes only where they are permitted."},
    "aria-required-attr": {"criteria": ["4.1.2"], "level": "A", "name": "Name, Role, Value", "guidance": "Provide required ARIA attributes for the selected role."},
    "aria-valid-attr-value": {"criteria": ["4.1.2"], "level": "A", "name": "Name, Role, Value", "guidance": "Use valid values for ARIA attributes."},
}


def map_wcag(issue_id, tags=None):
    tags = tags or []
    mapping = WCAG_DATABASE.get(issue_id)
    if mapping:
        return {**mapping, "source": "verified_issue_mapping", "confidence": "high", "axe_wcag_tags": [t for t in tags if str(t).startswith("wcag")]}

    # axe-core tags such as wcag111, wcag143, wcag412 identify criteria.
    criteria = []
    for tag in tags:
        match = re.fullmatch(r"wcag(\d)(\d)(\d)", str(tag).lower())
        if match:
            criterion = ".".join(match.groups())
            if criterion not in criteria:
                criteria.append(criterion)

    level = "Not determined"
    lower_tags = [str(tag).lower() for tag in tags]
    if any(tag.endswith("aaa") for tag in lower_tags):
        level = "AAA"
    elif any(tag.endswith("aa") for tag in lower_tags):
        level = "AA"
    elif any(tag.endswith("a") for tag in lower_tags):
        level = "A"

    return {
        "criteria": criteria,
        "level": level,
        "name": "WCAG criteria inferred from axe-core tags" if criteria else "WCAG mapping requires review",
        "guidance": "Review the mapped criterion and affected elements before treating this finding as a compliance conclusion.",
        "source": "axe_tags" if criteria else "unmapped",
        "axe_wcag_tags": [tag for tag in tags if str(tag).startswith("wcag")],
        "confidence": "medium" if criteria else "requires_review"
    }
