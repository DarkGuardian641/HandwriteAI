import os
from io import BytesIO
from typing import BinaryIO, Union
import docx
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Register handwriting font
FONT_DIR = os.path.join(os.path.dirname(__file__), "fonts")
FONT_PATH = os.path.join(FONT_DIR, "Caveat.ttf")

if os.path.exists(FONT_PATH):
    try:
        pdfmetrics.registerFont(TTFont("Caveat", FONT_PATH))
        DEFAULT_FONT = "Caveat"
    except Exception:
        DEFAULT_FONT = "Helvetica"
else:
    DEFAULT_FONT = "Helvetica"


def extract_text_from_file(file_obj: Union[BinaryIO, bytes, str], filename: str) -> str:
    """
    Extract raw text from TXT, DOCX, text-based PDF files, or images (via OCR).
    """
    ext = os.path.splitext(filename)[1].lower()

    if isinstance(file_obj, bytes):
        raw_bytes = file_obj
        stream = BytesIO(file_obj)
    elif isinstance(file_obj, str):
        with open(file_obj, "rb") as f:
            raw_bytes = f.read()
            stream = BytesIO(raw_bytes)
    else:
        raw_bytes = file_obj.read()
        stream = BytesIO(raw_bytes)

    if ext == ".txt":
        try:
            return raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            return raw_bytes.decode("latin-1", errors="ignore")

    elif ext == ".docx":
        doc = docx.Document(stream)
        paragraphs = [p.text for p in doc.paragraphs]
        return "\n".join(paragraphs)

    elif ext == ".pdf":
        reader = PdfReader(stream)
        extracted = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                extracted.append(text)
        return "\n".join(extracted)

    elif ext in (".png", ".jpg", ".jpeg"):
        from ocr import recognize_handwriting
        return recognize_handwriting(raw_bytes)

    else:
        raise ValueError(f"Unsupported file format: {ext}. Supported: .txt, .docx, .pdf, .png, .jpg, .jpeg")


def generate_standard_pdf(text: str, output_stream: Union[BinaryIO, str]) -> None:
    """
    Generate a clean, professional digital text PDF document.
    """
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.pagesizes import letter

    doc = SimpleDocTemplate(
        output_stream,
        pagesize=letter,
        rightMargin=54,
        leftMargin=54,
        topMargin=54,
        bottomMargin=54
    )
    styles = getSampleStyleSheet()
    body_style = ParagraphStyle(
        'DigitalBody',
        parent=styles['Normal'],
        fontSize=11,
        leading=16,
        spaceAfter=10,
        textColor=colors.HexColor('#222222')
    )

    story = []
    for line in text.splitlines():
        if line.strip():
            story.append(Paragraph(line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), body_style))
        else:
            story.append(Spacer(1, 10))

    if not story:
        story.append(Paragraph("(Empty document)", body_style))

    doc.build(story)


def generate_docx_document(text: str, output_stream: Union[BinaryIO, str]) -> None:
    """
    Generate a clean Microsoft Word (.docx) document from digital text.
    """
    doc = docx.Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    doc.save(output_stream)


def draw_lined_page(c: canvas.Canvas, width: float, height: float, line_spacing: float = 24.0, margin_top: float = 72.0, margin_bottom: float = 48.0, margin_left: float = 54.0):
    """
    Draw notebook-style ruled lines and a left red margin on the canvas.
    """
    c.saveState()
    # Realistic ivory/notebook paper background
    c.setFillColor(colors.HexColor("#FCFBF7"))
    c.rect(0, 0, width, height, fill=True, stroke=False)

    # Left vertical margin line (red/rose)
    c.setStrokeColor(colors.HexColor("#EE9999"))
    c.setLineWidth(1.0)
    margin_x = margin_left + 16.0
    c.line(margin_x, 0, margin_x, height)

    # Horizontal ruled lines (classic ruled notebook blue/grey)
    c.setStrokeColor(colors.HexColor("#C5D5E4"))
    c.setLineWidth(0.65)
    y = height - margin_top
    while y >= margin_bottom:
        c.line(0, y, width, y)
        y -= line_spacing

    c.restoreState()


def generate_handwritten_pdf(
    text: str,
    output_stream: Union[BinaryIO, str],
    draw_lines: bool = True,
    font_name: str = DEFAULT_FONT,
    font_size: int = 17,
    ink_color: str = "#1A2556",  # Notebook blue ink
) -> None:
    """
    Render extracted text into a realistic handwritten notebook-style PDF.
    Every line of text has its baseline resting directly on top of the horizontal ruled lines.
    """
    width, height = letter
    line_spacing = 26.0
    margin_top = 72.0
    margin_bottom = 48.0
    margin_left = 76.0  # Just inside the red vertical margin line
    margin_right = 50.0
    usable_width = width - margin_left - margin_right

    c = canvas.Canvas(output_stream, pagesize=letter)

    def start_new_page():
        if draw_lines:
            draw_lined_page(
                c, width, height,
                line_spacing=line_spacing,
                margin_top=margin_top,
                margin_bottom=margin_bottom,
                margin_left=54.0
            )
        c.setFont(font_name, font_size)
        c.setFillColor(colors.HexColor(ink_color))

    start_new_page()

    # In a lined notebook, each row is bounded by a top line and a bottom line:
    # Row k (0-indexed) has its top boundary at:
    #   y_top = (height - margin_top) - (k * line_spacing)
    # and its bottom line (the line you write on) at:
    #   y_bottom = (height - margin_top) - ((k + 1) * line_spacing)
    #
    # When writing by hand in a notebook, text rests directly ON TOP of the bottom line (y_bottom),
    # with the letters filling the space up toward y_top, and descenders (g, j, p, q, y) dipping
    # just slightly below y_bottom.
    # Therefore, the text baseline must be set to: y_bottom + 1.8pt.
    # 1 cm offset down = 28.35 points
    offset_down_1cm = 28.35

    current_line_idx = 0

    def get_text_y(line_idx: int) -> float:
        # The ruled line directly underneath this row of handwriting, shifted 1cm down
        ruled_line_under_text = (height - margin_top - offset_down_1cm) - ((line_idx + 1) * line_spacing)
        return ruled_line_under_text + 1.8  # Rests naturally on top of the notebook line

    for paragraph in text.splitlines():
        if not paragraph.strip():
            # Empty paragraph = leave one single ruled row blank
            current_line_idx += 1
            if get_text_y(current_line_idx) < margin_bottom:
                c.showPage()
                start_new_page()
                current_line_idx = 0
            continue

        words = paragraph.split(" ")
        line = ""
        for word in words:
            test_line = f"{line} {word}".strip()
            text_width = c.stringWidth(test_line, font_name, font_size)

            if text_width <= usable_width:
                line = test_line
            else:
                # Flush current line directly onto the ruled line
                c.drawString(margin_left, get_text_y(current_line_idx), line)
                current_line_idx += 1

                if get_text_y(current_line_idx) < margin_bottom:
                    c.showPage()
                    start_new_page()
                    current_line_idx = 0

                line = word

        if line:
            c.drawString(margin_left, get_text_y(current_line_idx), line)
            current_line_idx += 1

            if get_text_y(current_line_idx) < margin_bottom:
                c.showPage()
                start_new_page()
                current_line_idx = 0

    c.save()
