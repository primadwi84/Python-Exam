import json, os, re, urllib.request, urllib.parse, urllib.error, unittest, sys
from collections import Counter
from datetime import datetime
from typing import Any

# 1. CONFIGURATION
API_ENDPOINT = "https://api.languagetool.org/v2/check"
SOURCE_LANGUAGE = "en"
TARGET_LANGUAGE = "fr"
SOURCE_FILE = input("Enter the name of the English source file: ")
TARGET_FILE = input("Enter the name of the French target file: ")

try:
    REQUEST_TIMEOUT = int(os.getenv("LQA_TIMEOUT", "15"))
    if REQUEST_TIMEOUT <= 0:
        REQUEST_TIMEOUT = 15
except ValueError:
    REQUEST_TIMEOUT = 15

REPORT_DIR = os.getenv("LQA_REPORT_DIR", "reports")

# A small example glossary.
# Keys are English terms and values are French equivalents.
GLOSSARY = {
    "customer": "client",
    "website": "site web",
    "account": "compte",
    "password": "mot de passe",
    "order": "commande"
}

# 2. USER INPUT
def get_user_input() -> tuple[str, str]:
    try:
        with open(SOURCE_FILE, "r", encoding="utf-8") as file:
            source_text = file.read().strip()

        with open(TARGET_FILE, "r", encoding="utf-8") as file:
            target_text = file.read().strip()

    except FileNotFoundError as error:
        raise FileNotFoundError(
            f"Required input file not found: {error.filename}"
        ) from error

    except OSError as error:
        raise OSError(
            f"Could not read input files: {error}"
        ) from error

    if not source_text:
        raise ValueError(f"{SOURCE_FILE} cannot be empty.")

    if not target_text:
        raise ValueError(f"{TARGET_FILE} cannot be empty.")

    return source_text, target_text

# 3. PLACEHOLDER CHECKER
def check_placeholders(source_text: str, target_text: str) -> list[dict[str, Any]]:
    pattern = r"\{[^{}]+\}|%[sdif]"

    source_placeholders = Counter(
        re.findall(pattern, source_text)
    )

    target_placeholders = Counter(
        re.findall(pattern, target_text)
    )

    issues = []

    if source_placeholders != target_placeholders:

        missing = source_placeholders - target_placeholders
        unexpected = target_placeholders - source_placeholders

        if missing:
            issues.append({
                "severity": "ERROR",
                "check": "Placeholder consistency",
                "message": f"Missing placeholders: {dict(missing)}"
            })

        if unexpected:
            issues.append({
                "severity": "ERROR",
                "check": "Placeholder consistency",
                "message": f"Unexpected placeholders: {dict(unexpected)}"
            })

    return issues

# 4. TERMINOLOGY CHECKER
def check_terminology(source_text: str, target_text: str, glossary: dict[str, str]) -> list[dict[str, Any]]:
    issues = []

    for english_term, french_term in glossary.items():
        source_pattern = (
            r"(?<!\w)" + re.escape(english_term) + r"(?!\w)"
        )

        if re.search(source_pattern, source_text, re.IGNORECASE):

            target_pattern = (
                r"(?<!\w)" + re.escape(french_term) + r"(?!\w)"
            )

            if not re.search(
                target_pattern, target_text, re.IGNORECASE
            ):
                issues.append({
                    "severity": "WARNING",
                    "check": "Terminology consistency",
                    "source_term": english_term,
                    "expected_translation": french_term,
                    "message": (
                        f"The expected French term '{french_term}' "
                        f"was not found in the translation."
                    ),
                    "explanation": (
                        f"The English source contains '{english_term}', "
                        f"but the glossary requires it to be translated "
                        f"as '{french_term}'. Check whether the chosen "
                        f"French wording is appropriate and consistent "
                        f"with the glossary."
                    )
                })

    return issues

# 5. HTML/XML TAG CHECKER
def check_tags(source_text: str, target_text: str) -> list[dict[str, Any]]:
    pattern = r"<\s*(/?)\s*([A-Za-z][\w:.-]*)\b[^>]*?(/?)\s*>"

    def extract_tags(text: str) -> Counter[tuple[str, str]]:

        tags = []

        for match in re.finditer(pattern, text):
            closing_slash = match.group(1)
            tag_name = match.group(2).lower()
            self_closing_slash = match.group(3)

            if closing_slash:
                tag_type = "closing"

            elif self_closing_slash:
                tag_type = "self-closing"

            else:
                tag_type = "opening"

            tags.append((tag_name, tag_type))

        return Counter(tags)

    source_tags = extract_tags(source_text)
    target_tags = extract_tags(target_text)

    issues = []

    if source_tags != target_tags:

        missing = source_tags - target_tags
        unexpected = target_tags - source_tags

        issues.append({
            "severity": "ERROR",
            "check": "HTML/XML tag consistency",
            "message": (
                f"Tag mismatch. Missing: {dict(missing)}; "
                f"Unexpected: {dict(unexpected)}"
            )
        })

    return issues

# 6. GRAMMAR AND SPELLING CHECKER
def check_grammar(target_text: str) -> tuple[list[dict[str, Any]], str | None]:
    data = urllib.parse.urlencode({
        "text": target_text,
        "language": TARGET_LANGUAGE
    }).encode("utf-8")

    request = urllib.request.Request(
        API_ENDPOINT,
        data=data,
        headers={
            "Content-Type": "application/x-www-form-urlencoded"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=REQUEST_TIMEOUT
        ) as response:

            result = json.loads(
                response.read().decode("utf-8")
            )

        issues = []

        for match in result.get("matches", []):
            replacements = [
                item.get("value", "")
                for item in match.get("replacements", [])[:3]
            ]

            context = match.get("context", {})
            offset = context.get("offset", 0)
            length = context.get("length", 0)
            context_text = context.get("text", "")
            flagged_text = context_text[offset:offset + length]

            rule = match.get("rule", {})

            issues.append({
                "severity": "WARNING",
                "check": "Grammar and spelling",
                "message": match.get("message", "No description"),
                "context": context_text,
                "flagged_text": flagged_text,
                "suggestions": replacements,
                "rule_description": rule.get("description", "")
            })

        return issues, None

    except urllib.error.HTTPError as error:
        return [], f"LanguageTool HTTP error: {error.code}"

    except urllib.error.URLError as error:
        return [], f"Could not connect to LanguageTool: {error.reason}"

    except (TimeoutError, OSError):
        return [], "LanguageTool request timed out or failed."

    except (json.JSONDecodeError, UnicodeDecodeError):
        return [], "Could not read the LanguageTool response."

# 7. REPORT GENERATOR
def generate_report(source_text: str, target_text: str, results: list[dict[str, Any]], api_error: str | None = None) -> dict[str, Any]:
    errors = [
        issue for issue in results
        if issue["severity"] == "ERROR"
    ]

    warnings = [
        issue for issue in results
        if issue["severity"] == "WARNING"
    ]

    if errors:
        status = "FAILED"

    elif warnings or api_error:
        status = "REVIEW REQUIRED"

    else:
        status = "PASSED"

    report = {
        "project": "Localization Quality Assurance Assistant",
        "date": datetime.now().isoformat(timespec="seconds"),
        "language_pair": f"{SOURCE_LANGUAGE}-{TARGET_LANGUAGE}",
        "source_file": SOURCE_FILE,
        "target_file": TARGET_FILE,
        "source_text": source_text,
        "target_text": target_text,
        "status": status,
        "total_errors": len(errors),
        "total_warnings": len(warnings),
        "api_error": api_error,
        "issues": results
    }

    return report

# 8. SAVE REPORT AS JSON
def save_report(report: dict[str, Any]) -> str | None:
    try:
        os.makedirs(REPORT_DIR, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"lqa_report_{timestamp}.json"

        file_path = os.path.join(REPORT_DIR, filename)

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(
                report,
                file,
                indent=4,
                ensure_ascii=False
            )

        return file_path

    except OSError as error:

        print(f"ERROR: Could not save report: {error}")
        return None

# 9. DISPLAY REPORT
def display_report(report: dict[str, Any]) -> None:
    print("\n" + "=" * 55)
    print("LOCALIZATION QUALITY ASSURANCE REPORT")
    print("=" * 55)

    print(f"Language pair: {report['language_pair']}")
    print(f"Overall status: {report['status']}")
    print(f"Total errors: {report['total_errors']}")
    print(f"Total warnings: {report['total_warnings']}")

    if report["issues"]:
        print("\n--- ISSUES FOUND ---")
        for number, issue in enumerate(report["issues"], start=1):

            print(
                f"\n{number}. [{issue['severity']}] "
                f"{issue['check']}"
            )

            if issue["check"] == "Terminology consistency":
                print(f"   Source term: {issue['source_term']}")
                print(
                    "   Expected French translation: "
                    f"{issue['expected_translation']}"
                )
                print(f"   Issue: {issue['message']}")
                print(f"   Explanation: {issue['explanation']}")

            elif issue["check"] == "Grammar and spelling":
                print(f"   LanguageTool message: {issue['message']}")

                if issue.get("flagged_text"):
                    print(f"   Text to review: {issue['flagged_text']}")

                if issue.get("context"):
                    print(f"   Full context: {issue['context']}")

                if issue.get("suggestions"):
                    print(
                        "   Suggested correction(s): "
                        + ", ".join(issue["suggestions"])
                    )
                else:
                    print(
                        "   Suggested correction(s): "
                        "LanguageTool did not provide any."
                    )

                if issue.get("rule_description"):
                    print(
                        "   Rule: "
                        f"{issue['rule_description']}"
                    )

            else:
                print(f"   {issue['message']}")

                if issue.get("context"):
                    print(f"   Context: {issue['context']}")
    else:
        print("\nNo issues found by the available checks.")

    if report["api_error"]:
        print("\nAPI STATUS: " + report["api_error"])

    print("=" * 55)

# 10. MAIN PROGRAM
def main() -> None: # Coordinates the entire localization QA workflow.
    print("=" * 55)
    print("WELCOME TO THE LQA ASSISTANT")
    print("English to French Translation Quality Checker")
    print("=" * 55)

    try:
        # Step 1: Read source and translation files.
        print(f"\nReading {SOURCE_FILE} and {TARGET_FILE}...")

        source_text, target_text = get_user_input()

        print("Input files loaded successfully.")

        # Step 2: Run local quality checks.
        results = []

        results.extend(
            check_placeholders(source_text, target_text)
        )

        results.extend(
            check_terminology(source_text, target_text, GLOSSARY)
        )

        results.extend(
            check_tags(source_text, target_text)
        )

        # Step 3: Run the external grammar and spelling check.
        print("\nChecking French grammar and spelling...")

        grammar_issues, api_error = check_grammar(target_text)

        results.extend(grammar_issues)

        # Step 4: Generate the QA report.
        report = generate_report(
            source_text,
            target_text,
            results,
            api_error
        )

        # Step 5: Display and save the report.
        display_report(report)

        saved_path = save_report(report)

        if saved_path:
            print(f"\nReport saved successfully: {saved_path}")

    except (FileNotFoundError, ValueError, OSError) as error:
        print(f"\nINPUT ERROR: {error}")
        print(
            f"Please make sure {SOURCE_FILE} and "
            f"{TARGET_FILE} exist and contain text."
        )

# 11. UNIT TESTS
class TestLQAAssistant(unittest.TestCase):
    def test_placeholder_match(self) -> None:
        result = check_placeholders(
            "Hello {username}",
            "Bonjour {username}"
        )
        self.assertEqual(result, [])

    def test_placeholder_missing(self) -> None:
        result = check_placeholders(
            "Hello {username}",
            "Bonjour {user}"
        )
        self.assertTrue(len(result) > 0)

    def test_terminology_match(self) -> None:
        result = check_terminology(
            "Welcome, customer!",
            "Bienvenue, client !",
            GLOSSARY
        )
        self.assertEqual(result, [])

    def test_terminology_mismatch(self) -> None:
        result = check_terminology(
            "Welcome, customer!",
            "Bienvenue, acheteur !",
            GLOSSARY
        )
        self.assertTrue(len(result) > 0)

    def test_tags_match(self) -> None:
        result = check_tags(
            "<b>Hello</b>",
            "<b>Bonjour</b>"
        )
        self.assertEqual(result, [])
        
    def test_tags_mismatch(self) -> None:
        result = check_tags(
            "<b>Hello</b>",
            "Bonjour"
        )
        self.assertTrue(len(result) > 0)

    def test_report_generation(self) -> None:
        report = generate_report(
            "Hello",
            "Bonjour",
            []
        )
        self.assertEqual(report["status"], "PASSED")
        self.assertEqual(report["total_errors"], 0)

# 12. PROGRAM EXECUTION
if __name__ == "__main__":

    if "--test" in sys.argv:
        unittest.main(argv=[sys.argv[0]])

    else:
        main()
