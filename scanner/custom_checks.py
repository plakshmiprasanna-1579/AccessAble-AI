"""Additional DOM checks that complement (not replace) axe-core."""


def extract_page_data(page):
    return page.evaluate("""
        () => {
            const textOf = (element) => (element.innerText || element.textContent || '').trim();
            const hasAccessibleName = (element) => {
                const ariaLabel = (element.getAttribute('aria-label') || '').trim();
                const labelledBy = (element.getAttribute('aria-labelledby') || '')
                    .split(/\\s+/).filter(Boolean)
                    .map(id => document.getElementById(id))
                    .filter(Boolean).map(textOf).join(' ').trim();
                const title = (element.getAttribute('title') || '').trim();
                const imageText = Array.from(element.querySelectorAll('img[alt]'))
                    .map(image => (image.getAttribute('alt') || '').trim())
                    .filter(Boolean).join(' ');
                const svgTitle = Array.from(element.querySelectorAll('svg title'))
                    .map(textOf).filter(Boolean).join(' ');
                const content = textOf(element);
                return Boolean(ariaLabel || labelledBy || title || content || imageText || svgTitle);
            };

            const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6'))
                .map(element => ({
                    level: Number(element.tagName.substring(1)),
                    text: textOf(element)
                }));

            const formFields = Array.from(document.querySelectorAll('input,select,textarea'))
                .filter(element => !['hidden', 'submit', 'button', 'reset', 'image'].includes((element.type || '').toLowerCase()) && !element.disabled)
                .map(element => ({
                    html: element.outerHTML,
                    has_label: Boolean(element.labels && element.labels.length),
                    aria_label: Boolean((element.getAttribute('aria-label') || '').trim()),
                    aria_labelledby: Boolean(
                        (element.getAttribute('aria-labelledby') || '').split(/\\s+/)
                            .filter(id => id && document.getElementById(id) && textOf(document.getElementById(id))).length
                    ),
                    type: element.type || element.tagName.toLowerCase()
                }));

            const images = Array.from(document.querySelectorAll('img')).map(image => ({
                src: image.getAttribute('src') || '',
                has_alt: image.hasAttribute('alt'),
                alt: image.getAttribute('alt') || ''
            }));

            const buttons = Array.from(document.querySelectorAll('button,[role="button"]'))
                .filter(element => !element.disabled)
                .map(element => ({ html: element.outerHTML, has_name: hasAccessibleName(element) }));

            const links = Array.from(document.querySelectorAll('a[href]'))
                .map(element => ({ html: element.outerHTML, has_name: hasAccessibleName(element) }));

            return {
                headings,
                form_fields: formFields,
                images,
                buttons,
                links,
                language: document.documentElement.getAttribute('lang'),
                title: document.title,
                has_main: document.querySelectorAll('main,[role="main"]').length > 0
            };
        }
    """)


def analyze_custom_checks(page_data):
    issues = []

    headings = page_data.get("headings", [])
    previous_level = 0
    for heading in headings:
        level = heading.get("level", 0)
        if previous_level and level > previous_level + 1:
            issues.append({
                "id": "heading-order",
                "title": "Heading hierarchy skips a level",
                "severity": "moderate",
                "element": heading.get("text", ""),
                "details": f"Heading H{level} follows H{previous_level}.",
                "recommendation": "Use heading levels in a logical sequence without skipping levels."
            })
        previous_level = level

    for field in page_data.get("form_fields", []):
        if not (field.get("has_label") or field.get("aria_label") or field.get("aria_labelledby")):
            issues.append({
                "id": "custom-missing-label",
                "title": "Form field may be missing an accessible label",
                "severity": "serious",
                "element": field.get("html", ""),
                "details": "No associated label or accessible naming attribute was detected.",
                "recommendation": "Add a visible label associated with the form control, or provide a valid accessible name."
            })

    if not page_data.get("language"):
        issues.append({
            "id": "custom-missing-language",
            "title": "Document language is missing",
            "severity": "serious",
            "element": "html",
            "details": "The HTML document does not declare its default language.",
            "recommendation": "Add an appropriate lang attribute to the html element."
        })

    for image in page_data.get("images", []):
        if not image.get("has_alt"):
            issues.append({
                "id": "custom-image-alt",
                "title": "Image is missing an alt attribute",
                "severity": "serious",
                "element": image.get("src", "") or "img element",
                "details": "The image has no alt attribute. Informative images need meaningful text; decorative images should use alt=\"\".",
                "recommendation": "Add meaningful alt text for informative images or an empty alt attribute for decorative images."
            })

    if not page_data.get("has_main"):
        issues.append({
            "id": "custom-no-main-landmark",
            "title": "Document does not contain a main landmark",
            "severity": "moderate",
            "element": "body",
            "details": "No main element or role=main landmark was detected.",
            "recommendation": "Place the primary page content inside one main landmark."
        })

    if not (page_data.get("title") or "").strip():
        issues.append({
            "id": "custom-missing-title",
            "title": "Document title is missing",
            "severity": "moderate",
            "element": "head > title",
            "details": "The document title is empty.",
            "recommendation": "Provide a concise title that describes the page."
        })

    for button in page_data.get("buttons", []):
        if not button.get("has_name"):
            issues.append({
                "id": "custom-button-name",
                "title": "Button may not have an accessible name",
                "severity": "serious",
                "element": button.get("html", "button"),
                "details": "No text or accessible naming attribute was detected.",
                "recommendation": "Give the button a clear text label or accessible name."
            })

    for link in page_data.get("links", []):
        if not link.get("has_name"):
            issues.append({
                "id": "custom-link-name",
                "title": "Link may not have an accessible name",
                "severity": "serious",
                "element": link.get("html", "a"),
                "details": "No text or accessible naming attribute was detected.",
                "recommendation": "Give the link descriptive text or an accessible name."
            })

    return {"total_custom_issues": len(issues), "issues": issues}
