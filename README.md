# RedactX – Document Privacy & Sensitive Data Redaction

**Protect sensitive information before sharing documents.**

RedactX is a document privacy application designed to identify and redact personally identifiable information (PII) and sensitive credentials from uploaded documents.

It supports TXT, CSV, and PDF files, helping users reduce accidental exposure of confidential information through document sharing.

## Key Features

- **Multi-format support:** Process TXT, CSV, and PDF documents.
- **PII detection:** Identify email addresses and phone numbers.
- **Network information detection:** Detect IP addresses.
- **Credential detection:** Identify sensitive patterns such as AWS access keys, GitHub tokens, and credential assignments.
- **Automated redaction:** Replace detected sensitive information with appropriate redaction labels.
- **PDF processing:** Extract document text and apply redactions.
- **File validation:** Enforce file size and format restrictions.
- **Test coverage:** Automated tests for detection, processing, and redaction components.

## Tech Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| PDF Processing | PyMuPDF |
| Testing | Pytest |
| Frontend | HTML, CSS, JavaScript |
| Infrastructure | Terraform, AWS |
| Version Control | Git, GitHub |

## Project Structure

```text
RedactX/
│
├── app/
│   ├── engine/
│   ├── rules/
│   ├── services/
│   └── main.py
│
├── tests/
│
├── infrastructure/
│
├── Dockerfile
├── .dockerignore
├── .gitignore
├── requirements.txt
└── README.md
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/mjtr03/RedactX.git
cd RedactX
```

### 2. Create a virtual environment

**Windows:**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Start the application

```powershell
uvicorn app.main:app --reload
```

### 5. Access the application

- Application: http://127.0.0.1:8000
- API documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

## Running Tests

Run the automated test suite using:

```powershell
python -m pytest
```

## Security Considerations

- Do not upload real confidential documents when testing.
- Never commit API keys, credentials, or environment secrets.
- Generated files and Terraform provider binaries should remain outside version control.
- Always verify redacted output before sharing sensitive documents.

## Project Status

RedactX is an actively developed document privacy project. The current implementation focuses on document processing, sensitive data detection, and automated redaction.

## Future Improvements

- Enhanced detection accuracy.
- Additional document formats.
- Improved redaction reporting and audit logs.
- Cloud deployment and scalable document processing.
- Expanded security validation.

## Author

**mjtr03**

GitHub: https://github.com/mjtr03

---

*RedactX – Because sensitive information should stay sensitive.*