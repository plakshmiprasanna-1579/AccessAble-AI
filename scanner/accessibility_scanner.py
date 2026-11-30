"""Browser-based accessibility scan using axe-core plus custom DOM checks."""

from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

from scanner.url_validator import is_safe_url
from scanner.custom_checks import extract_page_data, analyze_custom_checks

PROJECT_ROOT = Path(__file__).resolve().parent.parent
AXE_PATH = PROJECT_ROOT / "node_modules" / "axe-core" / "axe.min.js"


def scan_website(url):
    if not is_safe_url(url):
        raise ValueError("Invalid or unsafe public website URL.")
    if not AXE_PATH.is_file():
        raise FileNotFoundError("axe-core was not found. Run npm install in the project folder.")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page(
                viewport={"width": 1440, "height": 1000},
                ignore_https_errors=False,
            )
            page.set_default_timeout(15000)

            def guard_request(route):
                request_url = route.request.url
                scheme = urlparse(request_url).scheme.lower()
                if scheme not in ("http", "https") or not is_safe_url(request_url):
                    route.abort("blockedbyclient")
                    return
                route.continue_()

            page.route("**/*", guard_request)
            page.goto(url, wait_until="domcontentloaded", timeout=45000)

            # Revalidate the final destination after redirects.
            if not is_safe_url(page.url):
                raise ValueError("An unsafe redirect destination was blocked.")

            page.add_script_tag(path=str(AXE_PATH))
            axe_results = page.evaluate("""
                async () => {
                    const result = await axe.run(document, {
                        runOnly: {
                            type: 'tag',
                            values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']
                        }
                    });
                    return {
                        violations: result.violations.map(rule => ({
                            id: rule.id,
                            impact: rule.impact,
                            description: rule.description,
                            help: rule.help,
                            helpUrl: rule.helpUrl,
                            tags: rule.tags,
                            nodes: rule.nodes.map(node => ({
                                html: node.html,
                                target: node.target,
                                failureSummary: node.failureSummary,
                                any: node.any.map(check => ({
                                    id: check.id, message: check.message,
                                    data: check.data, impact: check.impact
                                })),
                                all: node.all.map(check => ({
                                    id: check.id, message: check.message,
                                    data: check.data, impact: check.impact
                                })),
                                none: node.none.map(check => ({
                                    id: check.id, message: check.message,
                                    data: check.data, impact: check.impact
                                }))
                            }))
                        })),
                        passes: result.passes.length,
                        incomplete: result.incomplete.length,
                        inapplicable: result.inapplicable.length
                    };
                }
            """)

            page_data = extract_page_data(page)
            custom_results = analyze_custom_checks(page_data)
            axe_results["custom_issues"] = custom_results["issues"]
            axe_results["total_custom_issues"] = custom_results["total_custom_issues"]
            axe_results["url"] = page.url
            axe_results["page_title"] = page.title()
            axe_results["total_violations"] = len(axe_results.get("violations", []))
            return axe_results
        finally:
            browser.close()
