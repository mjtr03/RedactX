
from dataclasses import asdict
from pathlib import Path
import re

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.services.txt_processor import (
    MAX_TEXT_FILE_SIZE,
    process_txt_file,
)
from app.services.csv_processor import process_csv_file
from app.services.pdf_processor import process_pdf_file


app = FastAPI(
    title="RedactX",
    description="A secure document privacy and redaction platform.",
    version="0.1.0"
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
OUTPUT_DIR = BASE_DIR.parent / "outputs"

app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static"
)


@app.get("/")
def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "RedactX"
    }


@app.post("/api/process")
async def process_document(file: UploadFile = File(...)):

    filename = file.filename or ""
    extension = Path(filename).suffix.lower()

    if extension not in [".txt", ".csv", ".pdf"]:
        raise HTTPException(
            status_code=415,
            detail="Unsupported file type. Upload TXT, CSV, or PDF."
        )

    file_content = await file.read(MAX_TEXT_FILE_SIZE + 1)

    if not file_content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty."
        )

    if len(file_content) > MAX_TEXT_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the 5 MB size limit."
        )

    try:
        if extension == ".txt":
            report = process_txt_file(
                filename=filename,
                file_content=file_content,
                output_dir=OUTPUT_DIR
            )

        elif extension == ".csv":
            report = process_csv_file(
                filename=filename,
                file_content=file_content,
                output_dir=OUTPUT_DIR
            )

        elif extension == ".pdf":
            report = process_pdf_file(
                filename=filename,
                file_content=file_content,
                output_dir=OUTPUT_DIR
            )

    except (ValueError, TypeError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from None

    response = asdict(report)

    response["download_url"] = (
        f"/api/download/{report.output_filename}"
    )

    return response


@app.get("/api/download/{filename}")
def download_document(filename: str):

    if not re.fullmatch(
        r"[0-9a-f]{32}_redacted\.(txt|csv|pdf)",
        filename
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid download filename."
        )

    output_path = OUTPUT_DIR / filename

    if not output_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Redacted document not found."
        )

    return FileResponse(
        path=output_path,
        filename=filename,
        media_type="application/octet-stream"
    )
