
from scanner.accessibility_scanner import scan_website

try:
    print("Starting Advanced Accessibility Scan...\n")

    result = scan_website("https://example.com")

    print("=" * 50)
    print("ACCESSIBILITY SCAN SUCCESSFUL!")
    print("=" * 50)

    print("\nWEBSITE INFORMATION")
    print("Website:", result["url"])

    print("\nAXE-CORE RESULTS")
    print("Total violations:", result["total_violations"])
    print("Passed checks:", result["passes"])
    print("Incomplete checks:", result["incomplete"])

    print("\nCUSTOM CHECK RESULTS")
    print("Total custom issues:", result["total_custom_issues"])

    for index, issue in enumerate(result["custom_issues"], start=1):
        print(f"\nCustom Issue {index}")
        print("ID:", issue["id"])
        print("Title:", issue["title"])
        print("Severity:", issue["severity"])
        print("Details:", issue["details"])

    print("\n" + "=" * 50)
    print("ALL SCANNER TESTS COMPLETED!")
    print("=" * 50)

except Exception as error:
    print("Scanner Error:", error)
