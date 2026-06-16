import io


def parse_resume(uploaded_file) -> str:
    """Parse resume content from an uploaded Streamlit file object (PDF, DOCX, TXT)."""
    name = uploaded_file.name.lower()
    content = uploaded_file.read()

    if name.endswith(".pdf"):
        return _parse_pdf(content)
    elif name.endswith(".docx"):
        return _parse_docx(content)
    elif name.endswith(".txt"):
        return content.decode("utf-8", errors="ignore").strip()
    else:
        raise ValueError(f"Unsupported file type: {name}")


def _parse_pdf(content: bytes) -> str:
    try:
        import fitz  # PyMuPDF — fastest, best quality
        doc = fitz.open(stream=content, filetype="pdf")
        pages = [page.get_text() for page in doc]
        doc.close()
        return "\n".join(pages).strip()
    except ImportError:
        pass

    # Fallback to pdfminer
    try:
        from pdfminer.high_level import extract_text
        return extract_text(io.BytesIO(content)).strip()
    except ImportError:
        raise ImportError(
            "No PDF library found. Install one:\n"
            "  pip install PyMuPDF\n"
            "  or\n"
            "  pip install pdfminer.six"
        )


def _parse_docx(content: bytes) -> str:
    try:
        from docx import Document
    except ImportError:
        raise ImportError("Install python-docx:  pip install python-docx")

    doc = Document(io.BytesIO(content))
    lines: list[str] = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            lines.append(text)

    # Also pull text from tables
    for table in doc.tables:
        for row in table.rows:
            row_text = "  ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                lines.append(row_text)

    return "\n".join(lines).strip()
