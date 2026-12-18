# Localization Quality Assurance Assistant

## 1. Business Problem

Localization involves more than translating text from one language into another. Translators must also ensure that important elements, such as placeholders, terminology, and HTML/XML tags, remain consistent after translation.

Errors in these elements may affect the functionality or meaning of localized content. For example, missing placeholders can prevent dynamic content from displaying correctly, while inconsistent terminology may result in an inconsistent user experience.

Checking these elements manually can be time-consuming, especially when working with technical or software-related content.

## 2. Intended Users

The application is intended for:

- Translation and localization students.
- Professional and independent translators.
- Localization specialists.
- Small localization teams working with software or web content.

It can serve as a supplementary tool during the translation quality assurance process.

## 3. Proposed Solution

The Localization Quality Assurance Assistant is a Python-based application that checks the consistency and basic linguistic quality of English-to-French translations.

The application combines local quality checks with an external grammar-checking service.

Its main functionalities include:

1. **Placeholder checking:** Identifies missing or unexpected placeholders, such as `{username}`, `%s`, and `%d`.
2. **Terminology checking:** Uses a predefined English–French glossary to identify potential terminology inconsistencies.
3. **HTML/XML tag checking:** Compares tags in the source and translated texts to identify missing or unexpected tags.
4. **Grammar and spelling checking:** Uses the LanguageTool API to identify potential grammatical and spelling issues in the French translation.

Users enter the original English text and its French translation directly into the application. The results are displayed in the terminal and saved as a JSON report.

The application also includes unit tests to verify the behaviour of its main quality-checking functions.

## 4. Expected Benefits for the Company

The application is expected to provide several benefits:

- **Time efficiency:** Automates basic checks that would otherwise require manual inspection.
- **Consistency:** Helps identify inconsistencies in placeholders, terminology, and markup tags.
- **Quality awareness:** Highlights potential grammar and spelling issues in the French translation.
- **Documentation:** Generates JSON reports that can be stored and reviewed later.
- **Reliability:** Includes unit tests to verify the behaviour of important checking functions.

The application is designed to support the localization review process, not replace professional translators or human quality assurance.

## 5. Installation Instructions

### Requirements

- Python 3 installed on the computer.
- An internet connection to access the LanguageTool API.

The application uses Python's standard libraries, so no additional Python packages are required.


## 6. Instruction for running the application

### Download the project

Clone or download the project repository and open a terminal in the project directory.

### Run the application

Execute:

```bash
python main.py
```

The application will ask the user to enter the original English text and its French translation.

### Run the unit tests

To execute the built-in unit tests, run:

```bash
python main.py --test
```

## 7. Example of Expected Inputs and Outputs

### Example input

**Source text (English):**

```text
Welcome, {username}! Your order is ready.
```

**Target text (French):**

```text
Bienvenue, {username} ! Votre commande est prête.
```

### Expected output

The application performs the available quality checks and displays a report in the terminal.

For example, if all checks pass and LanguageTool does not identify any issues, the report may display:

```text
=======================================================
LOCALIZATION QUALITY ASSURANCE REPORT
=======================================================
Language pair: en-fr
Overall status: PASSED
Total errors: 0
Total warnings: 0

No issues found by the available checks.
=======================================================
```

The application also saves the report as a JSON file in the `reports` directory.

## 8. Known Limitations

The application has several limitations:

- The application currently supports English-to-French quality checks only.
- The terminology glossary is predefined and relatively small. Users must modify the glossary in the source code to add or change terminology.
- The HTML/XML checker uses regular expressions to compare tag counts. It is not a complete HTML or XML validator and does not verify the full document structure.
- The placeholder checker supports a limited set of placeholder formats.
- Grammar and spelling checks depend on the availability of the external LanguageTool API.
- The application cannot guarantee semantic accuracy or determine whether the translation fully preserves the original meaning.
- The application does not replace professional human proofreading or localization review.

Therefore, the generated report should be treated as an aid for further human evaluation.

## 9. Development Challenge and Resolution

###Challenge 1: Detecting Placeholder Inconsistencies

One challenge was ensuring that placeholders remained consistent between the English source text and the French translation. Initially, checking whether a placeholder existed was not sufficient because the same placeholder could appear multiple times.

To address this, Python's Counter was used to compare both the names and the occurrences of placeholders in the source and target texts. This allows the application to identify missing placeholders, unexpected placeholders, and differences in their occurrences.

###Challenge 2: Improving the Clarity of Quality Reports

Another challenge was making the quality report understandable to users. Initially, terminology warnings only indicated the expected translation, while grammar warnings displayed the message returned by LanguageTool without clearly identifying the suggested corrections.

To improve the report, additional information was included, such as the source term, expected translation, detected text, grammar suggestions, and surrounding context. This makes it easier for users to understand the reported issues and review possible corrections.

## 10. Use of AI During Development

AI tools, including ChatGPT, were used as supplementary assistance during development.

Their main purposes included:

- Explaining Python concepts and unfamiliar code structures.
- Assisting with debugging and identifying potential errors.
- Explaining regular expressions and their use in checking placeholders and HTML/XML tags.
- Helping clarify the implementation of HTTP requests and API responses.
- Reviewing code readability, error handling, and technical documentation.

AI-generated suggestions were reviewed rather than accepted automatically. The implementation was checked against the actual code, tested using the built-in unit tests, and manually executed to verify its behaviour.
