import os
import re
import sys
import shutil
import tempfile
import subprocess
from pathlib import Path
from markdown_it import MarkdownIt
from pygments import highlight
from pygments.lexers import get_lexer_by_name, guess_lexer
from pygments.formatters import HtmlFormatter
import pymupdf

BASE_DIR = Path(__file__).resolve().parent
CHAPTERS_DIR = BASE_DIR / "book" / "chapters"
OUTPUT_DIR = BASE_DIR / "pdf"
COVER_IMAGE = BASE_DIR / "book" / "Claude-Certified-Developer-Foundations-Cover.jpg"
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

# Generate Pygments CSS
pygments_formatter = HtmlFormatter(style='friendly', nowrap=False)
pygments_css = pygments_formatter.get_style_defs('.highlight')

def highlight_code(code, lang, attrs):
    try:
        if lang:
            lexer = get_lexer_by_name(lang, stripall=True)
        else:
            lexer = guess_lexer(code)
    except Exception:
        return None
    formatter = HtmlFormatter(style='friendly', nowrap=False)
    return highlight(code, lexer, formatter)

md_parser = MarkdownIt('gfm-like', {'highlight': highlight_code, 'html': True}).enable('table')

CSS_TEMPLATE = f"""
@page {{
    size: A4;
    margin: 20mm 18mm 20mm 18mm;
}}

body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    font-size: 10pt;
    line-height: 1.55;
    color: #1e293b;
    background: #ffffff;
    margin: 0;
    padding: 0;
}}

/* Typography */
h1 {{
    font-size: 20pt;
    font-weight: 700;
    color: #0f172a;
    margin-top: 0;
    margin-bottom: 12pt;
    padding-bottom: 6pt;
    border-bottom: 2px solid #e2e8f0;
    line-height: 1.25;
}}

h2 {{
    font-size: 13.5pt;
    font-weight: 600;
    color: #1e293b;
    margin-top: 18pt;
    margin-bottom: 8pt;
    padding-bottom: 4pt;
    border-bottom: 1px solid #f1f5f9;
    break-after: avoid;
    page-break-after: avoid;
}}

h3 {{
    font-size: 11.5pt;
    font-weight: 600;
    color: #334155;
    margin-top: 14pt;
    margin-bottom: 6pt;
    break-after: avoid;
    page-break-after: avoid;
}}

h4 {{
    font-size: 10.5pt;
    font-weight: 600;
    color: #475569;
    margin-top: 10pt;
    margin-bottom: 4pt;
}}

p {{
    margin: 0 0 10pt 0;
}}

strong {{
    font-weight: 600;
    color: #0f172a;
}}

em {{
    font-style: italic;
}}

/* Summary Box */
.summary-box {{
    background: #f0f7ff;
    border: 1px solid #bfdbfe;
    border-left: 4px solid #2563eb;
    border-radius: 6px;
    padding: 10pt 14pt;
    margin-bottom: 16pt;
    font-size: 9.8pt;
    color: #1e3a8a;
    line-height: 1.5;
}}

.summary-box p {{
    margin: 0;
}}

.summary-box strong {{
    color: #1d4ed8;
}}

/* Tables */
table {{
    border-collapse: collapse;
    width: 100%;
    margin: 14pt 0;
    font-size: 9pt;
    page-break-inside: avoid;
    break-inside: avoid;
}}

th {{
    background: #f1f5f9;
    font-weight: 600;
    color: #0f172a;
    padding: 7pt 9pt;
    border: 1px solid #cbd5e1;
    text-align: left;
}}

td {{
    padding: 6pt 9pt;
    border: 1px solid #e2e8f0;
    vertical-align: top;
    line-height: 1.45;
}}

tr:nth-child(even) {{
    background: #f8fafc;
}}

/* Lists */
ul, ol {{
    margin: 4pt 0 10pt 0;
    padding-left: 18pt;
}}

li {{
    margin-bottom: 4pt;
}}

/* Blockquotes */
blockquote {{
    border-left: 3.5px solid #3b82f6;
    background: #f8fafc;
    padding: 8pt 14pt;
    margin: 12pt 0;
    color: #334155;
    font-style: italic;
    border-radius: 0 4px 4px 0;
}}

blockquote p:last-child {{
    margin-bottom: 0;
}}

/* Code Blocks & Inline Code */
pre {{
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    padding: 10pt 12pt;
    margin: 12pt 0;
    font-size: 8.8pt;
    line-height: 1.45;
    overflow-x: auto;
    page-break-inside: avoid;
    break-inside: avoid;
}}

code {{
    font-family: "Cascadia Code", Consolas, Monaco, "Courier New", monospace;
}}

p code, li code, td code {{
    background: #f1f5f9;
    padding: 1.5pt 4pt;
    border-radius: 4px;
    border: 1px solid #e2e8f0;
    font-size: 8.8pt;
    color: #0f172a;
}}

/* Links */
a {{
    color: #2563eb;
    text-decoration: none;
}}

sup {{
    font-size: 7.5pt;
    line-height: 0;
}}

/* Book Cover Page */
.cover-page {{
    page-break-after: always;
    break-after: page;
    text-align: center;
    padding: 0;
    margin: 0;
    height: 100vh;
    display: flex;
    justify-content: center;
    align-items: center;
}}

.cover-image {{
    max-width: 95%;
    max-height: 95%;
    object-fit: contain;
    border-radius: 4px;
    box-shadow: 0 4px 20px rgba(0,0,0,0.15);
}}

/* Title Page */
.title-page {{
    page-break-after: always;
    break-after: page;
    text-align: center;
    padding-top: 60pt;
    padding-bottom: 40pt;
}}

.title-page h1 {{
    font-size: 26pt;
    font-weight: 800;
    color: #0f172a;
    border: none;
    margin-bottom: 8pt;
}}

.title-page h2 {{
    font-size: 15pt;
    font-weight: 500;
    color: #475569;
    border: none;
    margin-top: 0;
    margin-bottom: 30pt;
}}

.title-page .badge {{
    display: inline-block;
    background: #eff6ff;
    color: #1d4ed8;
    border: 1px solid #bfdbfe;
    font-weight: 600;
    font-size: 10pt;
    padding: 4pt 12pt;
    border-radius: 20px;
    margin-bottom: 40pt;
}}

.title-page .details {{
    margin-top: 60pt;
    font-size: 9.5pt;
    color: #64748b;
    line-height: 1.8;
}}

/* TOC Page */
.toc-page {{
    page-break-after: always;
    break-after: page;
}}

.toc-page h2 {{
    font-size: 18pt;
    color: #0f172a;
    border-bottom: 2px solid #e2e8f0;
    padding-bottom: 6pt;
    margin-bottom: 16pt;
}}

.toc-item {{
    display: flex;
    justify-content: space-between;
    margin-bottom: 6pt;
    font-size: 9.5pt;
    line-height: 1.4;
}}

.toc-part {{
    font-weight: 700;
    color: #0f172a;
    margin-top: 12pt;
    margin-bottom: 6pt;
    font-size: 10.5pt;
    border-bottom: 1px solid #e2e8f0;
    padding-bottom: 2pt;
}}

/* Chapter break for combined book */
.chapter-container {{
    page-break-before: always;
    break-before: page;
}}

{pygments_css}
"""

def extract_title(md_text):
    for line in md_text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return "Chapter"

def render_markdown(md_text):
    html = md_parser.render(md_text)
    pattern = r'<p>(<strong>Summary:?</strong>.*?)</p>'
    html = re.sub(pattern, r'<div class="summary-box"><p>\1</p></div>', html, flags=re.DOTALL | re.IGNORECASE)
    return html

def stamp_header_footer(src_pdf_path, dst_pdf_path, header_title=None, is_full_book=False, cover_pages=0, chapter_files=None):
    doc = pymupdf.open(src_pdf_path)
    total_pages = len(doc)
    fontname = "helv"
    header_fontsize = 8.0
    footer_fontsize = 8.5
    text_color = (0.42, 0.46, 0.52)
    line_color = (0.88, 0.90, 0.93)
    
    width = 595.28
    height = 841.89
    margin_l = 51.0
    margin_r = 544.28
    
    for i, page in enumerate(doc):
        if i < cover_pages:
            continue
            
        page_num_str = f"{i + 1 - cover_pages}" if is_full_book else f"Page {i + 1} of {total_pages}"
        
        # Draw header (skip on page 1 of individual chapters)
        if (is_full_book and i >= cover_pages + 1) or (not is_full_book and i > 0):
            if header_title:
                page.insert_text(pymupdf.Point(margin_l, 35), header_title, fontname=fontname, fontsize=header_fontsize, color=text_color)
                page.draw_line(pymupdf.Point(margin_l, 40), pymupdf.Point(margin_r, 40), color=line_color, width=0.5)
                
        # Draw footer
        page.draw_line(pymupdf.Point(margin_l, 810), pymupdf.Point(margin_r, 810), color=line_color, width=0.5)
        tw = pymupdf.get_text_length(page_num_str, fontname=fontname, fontsize=footer_fontsize)
        page.insert_text(pymupdf.Point((width - tw) / 2, 824), page_num_str, fontname=fontname, fontsize=footer_fontsize, color=text_color)
        
        if is_full_book:
            book_label = "Claude Certified Developer – Foundations"
            page.insert_text(pymupdf.Point(margin_l, 824), book_label, fontname=fontname, fontsize=7.5, color=text_color)

    # Clean TOC for the full book if chapter_files provided
    if is_full_book and chapter_files:
        title_map = {}
        for ch in chapter_files:
            t = extract_title(ch.read_text(encoding='utf-8'))
            title_map[t.lower().replace(' ', '')] = t
            m = re.match(r'^(Chapter \d+:)(.*)', t)
            if m:
                title_map[m.group(1).lower().replace(' ', '')] = t

        toc = doc.get_toc()
        new_toc = []
        for lvl, t, p in toc:
            if lvl == 1:
                matched = False
                m = re.match(r'^(chapter\d+:)', t.lower().replace(' ', ''))
                if m and m.group(1) in title_map:
                    new_toc.append([lvl, title_map[m.group(1)], p])
                    matched = True
                else:
                    for k, real_title in title_map.items():
                        if k in t.lower().replace(' ', '') or t.lower().replace(' ', '') in k:
                            new_toc.append([lvl, real_title, p])
                            matched = True
                            break
                if not matched:
                    new_toc.append([lvl, t, p])
            else:
                new_toc.append([lvl, t, p])
        doc.set_toc(new_toc)

    try:
        doc.save(dst_pdf_path)
    except Exception as e:
        alt_path = dst_pdf_path.replace(".pdf", ".updated.pdf")
        doc.save(alt_path)
        print(f"Note: {Path(dst_pdf_path).name} is currently open in a viewer. Saved updated version to {Path(alt_path).name}")
    doc.close()

def convert_html_to_final_pdf(html_content, output_pdf_path, header_title=None, is_full_book=False, cover_pages=0, chapter_files=None):
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(html_content)
        temp_html = f.name
    temp_raw_pdf = temp_html + ".raw.pdf"
    
    try:
        cmd = [
            CHROME_PATH,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-software-rasterizer",
            "--generate-pdf-document-outline",
            f"--print-to-pdf={temp_raw_pdf}",
            temp_html
        ]
        subprocess.run(cmd, capture_output=True, text=True, check=True)
        stamp_header_footer(temp_raw_pdf, str(output_pdf_path), header_title, is_full_book, cover_pages, chapter_files)
    finally:
        for p in [temp_html, temp_raw_pdf]:
            if os.path.exists(p):
                try:
                    os.remove(p)
                except Exception:
                    pass

def build_individual_chapter_pdf(md_path, out_pdf_path):
    with open(md_path, "r", encoding="utf-8") as f:
        md_text = f.read()
        
    title = extract_title(md_text)
    body_html = render_markdown(md_text)
    
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
{CSS_TEMPLATE}
</style>
</head>
<body>
{body_html}
</body>
</html>
"""
    convert_html_to_final_pdf(html, out_pdf_path, header_title=title, is_full_book=False, cover_pages=0)
    print(f"Generated: {out_pdf_path.name}")

def build_complete_book_pdf(chapter_files, out_pdf_path):
    print("Building consolidated book PDF...")
    
    cover_uri = COVER_IMAGE.as_uri()
    
    rendered_chapters = []
    toc_entries = []
    
    for ch_path in chapter_files:
        with open(ch_path, "r", encoding="utf-8") as f:
            md_text = f.read()
        title = extract_title(md_text)
        rendered_html = render_markdown(md_text)
        rendered_chapters.append((title, rendered_html, ch_path.stem))
        toc_entries.append((title, ch_path.stem))
        
    toc_html = """
<div class="toc-page">
<h2>Table of Contents</h2>
"""
    for title, stem in toc_entries:
        toc_html += f'<div class="toc-item"><span>{title}</span></div>\n'
    toc_html += "</div>"
    
    book_body = f"""
<div class="cover-page">
    <img src="{cover_uri}" class="cover-image" alt="Claude Certified Developer Foundations" />
</div>

<div class="title-page">
    <div class="badge">ANTHROPIC CERTIFICATION STUDY GUIDE</div>
    <h1>Claude Certified Developer – Foundations</h1>
    <h2>What the Exam Actually Asks You to Build</h2>
    <div class="details">
        <p><strong>A Practitioner Guide for CCDV-F</strong></p>
        <p>23 Chapters · 24 Objectives · 8 Exam Domains · Exam Guide v1.1 (Dec 2026)</p>
        <p>Comprehensive coverage of Claude API, MCP, Workflows & Agents, Security, Context & Production Engineering</p>
        <p style="margin-top: 30pt; font-size: 8.5pt;">Licensed under Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)</p>
    </div>
</div>

{toc_html}
"""
    for title, ch_html, stem in rendered_chapters:
        book_body += f"""
<div class="chapter-container" id="{stem}">
{ch_html}
</div>
"""

    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Claude Certified Developer – Foundations (CCDV-F)</title>
<style>
{CSS_TEMPLATE}
</style>
</head>
<body>
{book_body}
</body>
</html>
"""
    convert_html_to_final_pdf(full_html, out_pdf_path, header_title="Claude Certified Developer – Foundations (CCDV-F)", is_full_book=True, cover_pages=2, chapter_files=chapter_files)
    print(f"Generated complete book PDF: {out_pdf_path.name}")

def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # 1. Collect all chapters
    chapter_files = sorted(list(CHAPTERS_DIR.glob("*.md")))
    print(f"Found {len(chapter_files)} chapter files in {CHAPTERS_DIR}")
    
    # 2. Build individual chapter PDFs
    for ch_path in chapter_files:
        pdf_name = ch_path.stem + ".pdf"
        out_pdf = OUTPUT_DIR / pdf_name
        build_individual_chapter_pdf(ch_path, out_pdf)
        
    # 3. Build README PDF
    readme_path = BASE_DIR / "README.md"
    if readme_path.exists():
        build_individual_chapter_pdf(readme_path, OUTPUT_DIR / "README.pdf")
        
    # 4. Build complete book PDF
    book_pdf_in_pdf = OUTPUT_DIR / "Claude-Certified-Developer-Foundations.pdf"
    build_complete_book_pdf(chapter_files, book_pdf_in_pdf)
    
    # 5. Copy complete book PDF to root and book directory
    root_pdf = BASE_DIR / "Claude-Certified-Developer-Foundations.pdf"
    book_dir_pdf = BASE_DIR / "book" / "Claude-Certified-Developer-Foundations.pdf"
    shutil.copyfile(book_pdf_in_pdf, root_pdf)
    shutil.copyfile(book_pdf_in_pdf, book_dir_pdf)
    print(f"Copied book PDF to root: {root_pdf}")
    print(f"Copied book PDF to book directory: {book_dir_pdf}")

if __name__ == "__main__":
    main()
