"""
parser.py — Resume text extraction
Supports PDF (PyMuPDF / pdfplumber / pypdf fallback), DOCX, and plain TXT files.
"""

import io
import zipfile

MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB per uploaded resume
MAX_DOCX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024  # Zip-bomb guard


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF bytes. Tries PyMuPDF first, then pdfplumber, then pypdf."""
    if not file_bytes or len(file_bytes) > MAX_FILE_BYTES:
        return ""

    # Validate PDF magic header within first 1024 bytes per PDF specification
    if b"%PDF" not in file_bytes[:1024]:
        return ""

    text = ""

    # Try PyMuPDF — fastest
    try:
        try:
            import pymupdf as fitz  # PyMuPDF >= 1.24
        except ImportError:
            import fitz
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        try:
            for page in doc:
                text += page.get_text()
        finally:
            doc.close()
        if text.strip():
            return text.strip()
    except ImportError:
        pass
    except Exception:
        pass

    # Fallback: pdfplumber
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        if text.strip():
            return text.strip()
    except ImportError:
        pass
    except Exception:
        pass

    # Fallback: pypdf
    try:
        import pypdf
        reader = pypdf.PdfReader(io.BytesIO(file_bytes))
        for page in reader.pages:
            text += page.extract_text() or ""
        if text.strip():
            return text.strip()
    except ImportError:
        pass
    except Exception:
        pass

    return text.strip()


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract text from DOCX bytes (paragraphs and tables) with zip-bomb checks."""
    if not file_bytes or len(file_bytes) > MAX_FILE_BYTES:
        return ""

    try:
        buf = io.BytesIO(file_bytes)
        if not zipfile.is_zipfile(buf):
            return ""
        buf.seek(0)
        with zipfile.ZipFile(buf) as zf:
            names = set(zf.namelist())
            if "word/document.xml" not in names:
                return ""
            total_uncompressed = sum(info.file_size for info in zf.infolist())
            if total_uncompressed > MAX_DOCX_UNCOMPRESSED_BYTES:
                return ""

        import docx
        document = docx.Document(io.BytesIO(file_bytes))
        parts = []
        for para in document.paragraphs:
            if para.text and para.text.strip():
                parts.append(para.text.strip())
        seen_cells = set()
        for table in document.tables:
            for row in table.rows:
                row_values = []
                for cell in row.cells:
                    cell_id = id(cell._tc)
                    if cell_id in seen_cells:
                        continue
                    seen_cells.add(cell_id)
                    cell_text = cell.text.strip()
                    if cell_text:
                        row_values.append(cell_text)
                if row_values:
                    parts.append(" | ".join(row_values))
        return "\n".join(parts).strip()
    except ImportError:
        pass
    except Exception:
        pass

    return ""


def extract_text_from_txt(file_bytes: bytes) -> str:
    """Decode TXT file bytes to string, rejecting oversized or binary payloads."""
    if not file_bytes or len(file_bytes) > MAX_FILE_BYTES:
        return ""
    if b"\x00" in file_bytes[:1024]:
        return ""
    for encoding in ["utf-8", "latin-1", "cp1252"]:
        try:
            return file_bytes.decode(encoding).strip()
        except (UnicodeDecodeError, AttributeError):
            continue
    return ""
