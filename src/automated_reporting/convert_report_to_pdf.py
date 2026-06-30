import os
import re
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, PageBreak
)
from reportlab.pdfgen import canvas

# ─── Brand Colors ──────────────────────────────────────────────────────────
C = {
    "cyan":    colors.HexColor("#00BCD4"),
    "navy":    colors.HexColor("#1a2744"),
    "text":    colors.HexColor("#2c3e50"),
    "bg":      colors.HexColor("#f8fafc"),
    "border":  colors.HexColor("#cbd5e1"),
    "white":   colors.HexColor("#ffffff"),
    "code_bg": colors.HexColor("#f1f5f9"),
    "callout": colors.HexColor("#f0fdfa"),
    "gray":    colors.HexColor("#64748b")
}

# ─── Custom Branded Canvas for Header/Footer ─────────────────────────────────
class BrandedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.pages = []

    def showPage(self):
        self.pages.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        page_count = len(self.pages)
        for page in self.pages:
            self.__dict__.update(page)
            self.draw_page_decorations(page_count)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        
        # Draw Header
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(C["cyan"])
        self.drawString(54, 755, "FVJ HEALTH-TECH | HEARTBREAKER(TM)")
        self.setFont("Helvetica", 8)
        self.setFillColor(C["gray"])
        self.drawRightString(612 - 54, 755, "COMPREHENSIVE TECHNICAL AUDIT REPORT")
        
        # Header line
        self.setStrokeColor(C["border"])
        self.setLineWidth(0.5)
        self.line(54, 747, 612 - 54, 747)
        
        # Draw Footer
        self.line(54, 52, 612 - 54, 52)
        self.setFont("Helvetica", 8)
        self.drawString(54, 38, "CONFIDENTIAL - CLINICAL INFERENCE PIPELINE VALIDATION")
        self.drawRightString(612 - 54, 38, f"Page {self._pageNumber} of {page_count}")
        
        self.restoreState()

# ─── Markdown Parser and PDF Compiler ──────────────────────────────────────
def md_to_html(text):
    # Escape HTML special chars first
    text = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    
    # Parse bold (**text**)
    text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
    # Parse italic (*text*)
    text = re.sub(r'\*(.*?)\*', r'<i>\1</i>', text)
    # Parse inline code (`code`)
    text = re.sub(r'`(.*?)`', r'<font face="Courier" size="8.5" color="#00BCD4"><b>\1</b></font>', text)
    
    # Restore specific tags
    text = text.replace('&lt;b&gt;', '<b>').replace('&lt;/b&gt;', '</b>')
    text = text.replace('&lt;i&gt;', '<i>').replace('&lt;/i&gt;', '</i>')
    text = text.replace('&lt;font', '<font').replace('&lt;/font&gt;', '</font>')
    text = text.replace('&quot;', '"')
    return text

def compile_md_to_pdf(md_path, pdf_path):
    if not os.path.exists(md_path):
        print(f"Error: {md_path} not found.")
        return

    # Load file contents
    with open(md_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    # Document templates
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=62,
        bottomMargin=65,
        author="Felipe de Leon",
        title="Heartbreaker Comprehensive Technical Audit & Validation Report"
    )

    styles = getSampleStyleSheet()
    
    # Custom Typography Styles
    style_body = ParagraphStyle(
        name='CustomBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=C["text"],
        spaceAfter=8
    )
    
    style_h1 = ParagraphStyle(
        name='CustomH1',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=C["navy"],
        spaceBefore=16,
        spaceAfter=12,
        keepWithNext=True
    )

    style_h2 = ParagraphStyle(
        name='CustomH2',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=17,
        textColor=C["navy"],
        spaceBefore=14,
        spaceAfter=8,
        keepWithNext=True
    )

    style_h3 = ParagraphStyle(
        name='CustomH3',
        parent=styles['Heading3'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=15,
        textColor=C["cyan"],
        spaceBefore=12,
        spaceAfter=6,
        keepWithNext=True
    )

    style_code = ParagraphStyle(
        name='CustomCode',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=8,
        leading=11,
        textColor=C["text"],
        spaceAfter=0
    )

    style_list = ParagraphStyle(
        name='CustomList',
        parent=style_body,
        leftIndent=15,
        firstLineIndent=-10,
        spaceAfter=4
    )

    style_table_header = ParagraphStyle(
        name='TableHeader',
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=11,
        textColor=C["white"]
    )

    style_table_body = ParagraphStyle(
        name='TableBody',
        fontName='Helvetica',
        fontSize=8.5,
        leading=11,
        textColor=C["text"]
    )

    style_callout = ParagraphStyle(
        name='CustomCallout',
        parent=style_body,
        leftIndent=15,
        textColor=C["navy"]
    )

    story = []
    
    # Parser State Machine
    in_code_block = False
    in_table = False
    in_blockquote = False
    
    code_lines = []
    table_rows = []
    blockquote_lines = []

    for line_idx, line in enumerate(lines):
        stripped = line.strip()
        
        # 1. Code Blocks
        if stripped.startswith("```"):
            if in_code_block:
                # End of code block
                code_text = "".join(code_lines).rstrip()
                # Escape html inside code blocks
                code_text = code_text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                p_code = Paragraph(f"<pre>{code_text}</pre>", style_code)
                
                # Render code in a nice wrapped background box
                t_code = Table([[p_code]], colWidths=[504])
                t_code.setStyle(TableStyle([
                    ('BACKGROUND', (0,0), (-1,-1), C["code_bg"]),
                    ('PADDING', (0,0), (-1,-1), 8),
                    ('BOX', (0,0), (-1,-1), 0.5, C["border"]),
                    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ]))
                story.append(Spacer(1, 4))
                story.append(t_code)
                story.append(Spacer(1, 8))
                
                code_lines = []
                in_code_block = False
            else:
                in_code_block = True
            continue

        if in_code_block:
            code_lines.append(line)
            continue

        # 2. Blockquotes (Callout boxes)
        if stripped.startswith(">"):
            in_blockquote = True
            # Strip > and leading spaces
            content = line.lstrip(">").strip()
            # Remove alert header if present (e.g. [!IMPORTANT], [!WARNING])
            content = re.sub(r'^\[!(IMPORTANT|WARNING|TIP|CAUTION|NOTE)\]', r'<b>\1:</b>', content)
            blockquote_lines.append(content)
            continue
        elif in_blockquote and not stripped.startswith(">") and stripped != "":
            # Append if multiline blockquote
            in_blockquote = True
            content = line.strip()
            blockquote_lines.append(content)
            continue
        elif in_blockquote and (stripped == "" or line_idx == len(lines)-1):
            # End of blockquote
            full_quote = " ".join(blockquote_lines)
            p_quote = Paragraph(md_to_html(full_quote), style_callout)
            t_quote = Table([[p_quote]], colWidths=[504])
            t_quote.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,-1), C["callout"]),
                ('PADDING', (0,0), (-1,-1), 8),
                ('LINELEFT', (0,0), (0,-1), 3.5, C["cyan"]),
                ('BOX', (0,0), (-1,-1), 0.25, C["border"]),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ]))
            story.append(Spacer(1, 6))
            story.append(t_quote)
            story.append(Spacer(1, 8))
            
            blockquote_lines = []
            in_blockquote = False
            if stripped == "":
                continue

        # 3. Tables
        if stripped.startswith("|") and stripped.endswith("|"):
            # Table Row
            in_table = True
            table_rows.append(stripped)
            continue
        elif in_table and not stripped.startswith("|"):
            # End of table
            grid_data = []
            is_header = True
            col_alignments = []
            
            for trow in table_rows:
                # Split columns
                cols = [c.strip() for c in trow.split("|")[1:-1]]
                
                # Check if this is a alignment row: e.g. | :--- | :---: |
                if all(re.match(r'^:?-+:?$', c) for c in cols):
                    continue
                
                # Add data
                row_cells = []
                for cell in cols:
                    style = style_table_header if is_header else style_table_body
                    row_cells.append(Paragraph(md_to_html(cell), style))
                
                grid_data.append(row_cells)
                is_header = False

            if grid_data:
                # Dynamic column width calculation to fill 504 pt
                num_cols = len(grid_data[0])
                col_width = 504 / num_cols
                
                t_data = Table(grid_data, colWidths=[col_width] * num_cols)
                
                t_style = [
                    ('BACKGROUND', (0,0), (-1,0), C["navy"]),
                    ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                    ('VALIGN', (0,0), (-1,-1), 'TOP'),
                    ('INNERGRID', (0,0), (-1,-1), 0.5, C["border"]),
                    ('BOX', (0,0), (-1,-1), 0.5, C["navy"]),
                    ('TOPPADDING', (0,0), (-1,-1), 5),
                    ('BOTTOMPADDING', (0,0), (-1,-1), 5),
                ]
                
                # Alternating rows
                for r_idx in range(1, len(grid_data)):
                    bg = C["white"] if r_idx % 2 != 0 else C["code_bg"]
                    t_style.append(('BACKGROUND', (0, r_idx), (-1, r_idx), bg))
                    
                t_data.setStyle(TableStyle(t_style))
                story.append(Spacer(1, 6))
                story.append(t_data)
                story.append(Spacer(1, 8))

            table_rows = []
            in_table = False
            if stripped == "":
                continue

        # 4. Headings
        if stripped.startswith("#"):
            match = re.match(r'^(#{1,3})\s+(.*)$', stripped)
            if match:
                level = len(match.group(1))
                title = md_to_html(match.group(2))
                if level == 1:
                    # PageBreak before major sections (excluding first)
                    if len(story) > 1:
                        story.append(PageBreak())
                    story.append(Paragraph(title, style_h1))
                    story.append(Spacer(1, 10))
                elif level == 2:
                    story.append(Paragraph(title, style_h2))
                    story.append(Spacer(1, 6))
                elif level == 3:
                    story.append(Paragraph(title, style_h3))
                    story.append(Spacer(1, 4))
                continue

        # 5. Lists (Bullet points)
        if stripped.startswith("*") or stripped.startswith("-"):
            bullet_text = stripped[1:].strip()
            story.append(Paragraph(f"&bull;&nbsp;&nbsp;{md_to_html(bullet_text)}", style_list))
            continue
            
        # 6. Plain Text/Paragraph
        if stripped != "":
            # Check if it represents an image embed
            img_match = re.match(r'^!\[.*?\]\((.*?)\)', stripped)
            if img_match:
                img_src = img_match.group(1)
                # If image is local file path
                if os.path.exists(img_src):
                    from reportlab.platypus import Image
                    try:
                        # Scale image to fit within page bounds (width = 460 pt)
                        story.append(Spacer(1, 5))
                        story.append(Image(img_src, width=460, height=172))
                        story.append(Spacer(1, 5))
                    except Exception as e:
                        print(f"Error loading image {img_src}: {e}")
                continue
                
            story.append(Paragraph(md_to_html(stripped), style_body))
        else:
            story.append(Spacer(1, 6))

    # Compile Doc
    doc.build(story, canvasmaker=BrandedCanvas)
    print(f"Successfully compiled PDF: {pdf_path}")

if __name__ == "__main__":
    src_md = "reports/Heartbreaker_Comprehensive_Audit_Report.md"
    dest_pdf = "reports/Heartbreaker_Comprehensive_Audit_Report.pdf"
    compile_md_to_pdf(src_md, dest_pdf)
