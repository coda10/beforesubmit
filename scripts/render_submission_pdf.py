"""Render the controlled report DOCX content to a reviewed, portable PDF.

Fallback for a stalled native Office export. This reads native paragraphs,
tables, links and the embedded diagram; Word's pagination can differ.
"""
from pathlib import Path
import html
from io import BytesIO
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tmp/report-deps"))
from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph as DocxParagraph
from docx.table import Table as DocxTable
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Image, PageBreak, Spacer

for name, file in [("TNR", "times.ttf"), ("TNR-Bold", "timesbd.ttf"), ("TNR-Italic", "timesi.ttf"), ("TNR-BoldItalic", "timesbi.ttf")]:
    pdfmetrics.registerFont(TTFont(name, str(Path(r"C:\Windows\Fonts") / file)))
pdfmetrics.registerFontFamily("TNR", normal="TNR", bold="TNR-Bold", italic="TNR-Italic", boldItalic="TNR-BoldItalic")
styles = {
    "Normal": ParagraphStyle("Body", fontName="TNR", fontSize=12, leading=13.2, spaceAfter=6, allowWidows=0, allowOrphans=0),
    "Title": ParagraphStyle("Title", fontName="TNR-Bold", fontSize=18, leading=21, spaceAfter=7, keepWithNext=True),
    "Subtitle": ParagraphStyle("Subtitle", fontName="TNR", fontSize=14, leading=17, spaceAfter=8, keepWithNext=True),
    "Heading 1": ParagraphStyle("H1", fontName="TNR-Bold", fontSize=15, leading=18, spaceBefore=12, spaceAfter=6, keepWithNext=True),
    "Heading 2": ParagraphStyle("H2", fontName="TNR-Bold", fontSize=12, leading=14, spaceBefore=8, spaceAfter=6, keepWithNext=True),
    "Caption": ParagraphStyle("Caption", fontName="TNR-Italic", fontSize=10.5, leading=12, spaceAfter=7, keepWithNext=True),
}
doc = Document(ROOT / "output/documents/DA510_BeforeSubmit_Final_Report.docx")


def rich_text(p):
    pieces = []
    for child in p._p:
        text = "".join(node.text or "" for node in child.iter(qn("w:t")))
        if not text and child.tag == qn("w:r"):
            if child.find(qn("w:br")) is not None:
                pieces.append("<br/>")
            continue
        text = html.escape(text)
        if child.tag == qn("w:hyperlink"):
            rel = doc.part.rels[child.get(qn("r:id"))]
            text = f'<link href="{html.escape(rel.target_ref, quote=True)}" color="#16537E">{text}</link>'
        pieces.append(text)
    # Metadata line breaks can occur inside a single run.
    if "\n" in p.text and not p._p.findall(qn("w:hyperlink")):
        return html.escape(p.text).replace("\n", "<br/>")
    return "".join(pieces)


story = []
for child in doc.element.body:
    if child.tag == qn("w:p"):
        p = DocxParagraph(child, doc)
        if child.xpath('.//w:br[@w:type="page"]'):
            story.append(PageBreak())
            continue
        drawing = child.xpath('.//a:blip')
        if drawing:
            blob = doc.part.related_parts[drawing[0].get(qn("r:embed"))].blob
            shape = child.xpath('.//wp:extent')[0]
            w, h = int(shape.get("cx")) / 12700, int(shape.get("cy")) / 12700
            story.append(Image(BytesIO(blob), width=w, height=h))
            story.append(Spacer(1, 6))
            continue
        if not p.text.strip():
            continue
        style = styles.get(p.style.name, styles["Normal"])
        if p.runs and p.runs[0].font.size:
            size = p.runs[0].font.size.pt
            style = ParagraphStyle("direct", parent=style, fontSize=size, leading=size * 1.1)
        if p.paragraph_format.space_after is not None:
            style = ParagraphStyle("spacing", parent=style, spaceAfter=p.paragraph_format.space_after.pt)
        if p.paragraph_format.keep_with_next:
            style = ParagraphStyle("keep", parent=style, keepWithNext=True)
        story.append(Paragraph(rich_text(p), style))
    elif child.tag == qn("w:tbl"):
        source = DocxTable(child, doc)
        widths = [cell.width / 12700 for cell in source.rows[0].cells]
        values = []
        for row_number, row in enumerate(source.rows):
            line = []
            for cell in row.cells:
                size = cell.paragraphs[0].runs[0].font.size.pt if cell.paragraphs[0].runs and cell.paragraphs[0].runs[0].font.size else 11
                style = ParagraphStyle("cell", fontName="TNR-Bold" if row_number == 0 else "TNR", fontSize=size, leading=size * 1.03, alignment=TA_RIGHT if cell.paragraphs[0].alignment == 2 else TA_LEFT)
                line.append(Paragraph(html.escape(cell.text).replace("\n", "<br/>"), style))
            values.append(line)
        t = Table(values, colWidths=widths, repeatRows=1, hAlign="CENTER")
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E9ECEF")),
            ("GRID", (0, 0), (-1, -1), .5, colors.HexColor("#D9D9D9")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.extend([t, Spacer(1, 6)])


class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.states = []

    def showPage(self):
        self.states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        count = len(self.states)
        for state in self.states:
            self.__dict__.update(state)
            self.setFillColor(colors.black)
            self.setFont("TNR", 10)
            self.drawString(72, 758, "DA510 Cloud Computing - BeforeSubmit")
            self.drawCentredString(306, 33, f"Page {self._pageNumber} of {count}")
            super().showPage()
        super().save()


destination = ROOT / "output/pdf/DA510_BeforeSubmit_Final_Report.pdf"
destination.parent.mkdir(parents=True, exist_ok=True)
pdf = SimpleDocTemplate(str(destination), pagesize=letter, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=72,
                        title="BeforeSubmit - Cloud Application Final Report", author="Daniel Dake", subject="DA510 final project submission")
pdf.build(story, canvasmaker=NumberedCanvas)
print(destination)
