from pathlib import Path
import pandas as pd
from docx import Document
from pypdf import PdfReader


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".xlsx", ".csv", ".txt"}


def load_document(file_path: str | Path) -> list[dict]:
    """Extract text blocks with source metadata from a supported file."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    ext = path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext}'. Supported: {sorted(SUPPORTED_EXTENSIONS)}")

    if ext == ".pdf":
        return _load_pdf(path)
    if ext == ".docx":
        return _load_docx(path)
    if ext == ".xlsx":
        return _load_excel(path)
    if ext == ".csv":
        return _load_csv(path)
    return _load_txt(path)


def _load_pdf(path: Path) -> list[dict]:
    reader = PdfReader(str(path))
    blocks = []
    for i, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            blocks.append({
                "text": text,
                "metadata": {"source": path.name, "file_type": "pdf", "page": i},
            })
    return blocks


def _load_docx(path: Path) -> list[dict]:
    doc = Document(str(path))
    lines = [p.text for p in doc.paragraphs if p.text.strip()]
    # Include table rows so pricing/schedules aren't lost
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells)
            if row_text.strip(" |"):
                lines.append(row_text)
    full_text = "\n".join(lines)
    if not full_text.strip():
        return []
    return [{
        "text": full_text,
        "metadata": {"source": path.name, "file_type": "docx", "page": 1},
    }]


def _load_excel(path: Path) -> list[dict]:
    sheets = pd.read_excel(path, sheet_name=None)
    blocks = []
    for sheet_name, df in sheets.items():
        if df.empty:
            continue
        rows_text = df.fillna("").astype(str).agg(" | ".join, axis=1).tolist()
        header = " | ".join(str(c) for c in df.columns)
        blocks.append({
            "text": header + "\n" + "\n".join(rows_text),
            "metadata": {"source": path.name, "file_type": "xlsx", "sheet": str(sheet_name)},
        })
    return blocks


def _load_csv(path: Path) -> list[dict]:
    df = pd.read_csv(path)
    if df.empty:
        return []
    rows_text = df.fillna("").astype(str).agg(" | ".join, axis=1).tolist()
    header = " | ".join(str(c) for c in df.columns)
    return [{
        "text": header + "\n" + "\n".join(rows_text),
        "metadata": {"source": path.name, "file_type": "csv", "page": 1},
    }]


def _load_txt(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    if not text.strip():
        return []
    return [{
        "text": text,
        "metadata": {"source": path.name, "file_type": "txt", "page": 1},
    }]