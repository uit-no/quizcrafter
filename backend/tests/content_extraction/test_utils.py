"""Tests for content extraction utilities."""

from src.content_extraction.utils import clean_html_content, extract_pdf_text


def _build_pdf(pages: list[str]) -> bytes:
    """Build a minimal, valid PDF with one line of Helvetica text per page."""
    font_id = 3 + 2 * len(pages)
    objects: list[bytes] = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        (
            "<< /Type /Pages /Kids ["
            + " ".join(f"{3 + 2 * i} 0 R" for i in range(len(pages)))
            + f"] /Count {len(pages)} >>"
        ).encode(),
    ]
    for i, text in enumerate(pages):
        content_id = 4 + 2 * i
        stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                f"/Resources << /Font << /F1 {font_id} 0 R >> >> "
                f"/Contents {content_id} 0 R >>"
            ).encode()
        )
        objects.append(
            f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream"
        )
    assert len(objects) + 1 == font_id
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    xref_offset = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n"
    ).encode()
    return bytes(out)


def test_extract_pdf_text_reads_all_pages() -> None:
    pdf = _build_pdf(["Photosynthesis converts light", "Mitochondria produce ATP"])

    text = extract_pdf_text(pdf)

    assert "Photosynthesis converts light" in text
    assert "Mitochondria produce ATP" in text
    assert text.index("Photosynthesis") < text.index("Mitochondria")


def test_extract_pdf_text_empty_input_returns_empty_string() -> None:
    assert extract_pdf_text(b"") == ""


def test_extract_pdf_text_invalid_pdf_returns_empty_string() -> None:
    assert extract_pdf_text(b"this is not a pdf") == ""


def test_clean_html_separates_block_elements() -> None:
    html = (
        "<h1>Cell biology</h1><p>Mitochondria produce ATP.</p>"
        "<ul><li>Nucleus</li><li>Ribosome</li></ul>"
        "<table><tr><td>Organelle</td><td>Function</td></tr></table>"
        "<div>Line one<br>Line two</div>"
    )

    text = clean_html_content(html)

    assert text == (
        "Cell biology Mitochondria produce ATP. Nucleus Ribosome "
        "Organelle Function Line one Line two"
    )


def test_clean_html_keeps_inline_elements_joined() -> None:
    html = "<p>Mitochondria produce <b>ATP</b>, the <a href='#'>energy</a> unit.</p>"

    assert clean_html_content(html) == "Mitochondria produce ATP, the energy unit."


def test_clean_html_removes_scripts_comments_and_canvas_ui() -> None:
    html = (
        "<div class='ic-app-header'>Canvas header</div>"
        "<script>track()</script><!-- hidden -->"
        "<p>Course text</p>"
        "<div role='navigation'>Menu</div>"
    )

    assert clean_html_content(html) == "Course text"
