
def get_luminance(rgb):
    """Calculate relative luminance of an RGB color."""

    values = []

    for value in rgb:
        value = value / 255

        if value <= 0.04045:
            value = value / 12.92
        else:
            value = ((value + 0.055) / 1.055) ** 2.4

        values.append(value)

    return (
        0.2126 * values[0]
        + 0.7152 * values[1]
        + 0.0722 * values[2]
    )


def calculate_contrast(foreground, background):
    """Calculate contrast ratio between two RGB colors."""

    luminance1 = get_luminance(foreground)
    luminance2 = get_luminance(background)

    lighter = max(luminance1, luminance2)
    darker = min(luminance1, luminance2)

    return round((lighter + 0.05) / (darker + 0.05), 2)


def check_contrast(foreground, background):
    """Check whether color contrast meets WCAG AA thresholds."""

    ratio = calculate_contrast(foreground, background)

    return {
        "contrast_ratio": ratio,
        "normal_text_pass": ratio >= 4.5,
        "large_text_pass": ratio >= 3.0,
        "wcag_aa_pass": ratio >= 4.5
    }
