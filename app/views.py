"""Views for PDF splitter, PowerPoint builder, and PDF mixer."""

import io
import os
from django.http import HttpResponse
from django.conf import settings


def sitemap(request):
    """Serve sitemap.xml dynamically with lastmod dates."""
    from datetime import date
    today = date.today().isoformat()
    sitemap_content = f'''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://ihatepdf.cc/</loc><lastmod>{today}</lastmod><priority>1.0</priority><changefreq>weekly</changefreq></url>
  <url><loc>https://ihatepdf.cc/pdf-splitter/</loc><lastmod>{today}</lastmod><priority>0.9</priority><changefreq>monthly</changefreq></url>
  <url><loc>https://ihatepdf.cc/pdf-mixer/</loc><lastmod>{today}</lastmod><priority>0.9</priority><changefreq>monthly</changefreq></url>
  <url><loc>https://ihatepdf.cc/pdf-password-remover/</loc><lastmod>{today}</lastmod><priority>0.9</priority><changefreq>monthly</changefreq></url>
  <url><loc>https://ihatepdf.cc/pdf-to-text/</loc><lastmod>{today}</lastmod><priority>0.9</priority><changefreq>monthly</changefreq></url>
  <url><loc>https://ihatepdf.cc/pdf-to-word/</loc><lastmod>{today}</lastmod><priority>0.9</priority><changefreq>monthly</changefreq></url>
  <url><loc>https://ihatepdf.cc/markdown-to-pdf/</loc><lastmod>{today}</lastmod><priority>0.9</priority><changefreq>monthly</changefreq></url>
  <url><loc>https://ihatepdf.cc/powerpoint-builder/</loc><lastmod>{today}</lastmod><priority>0.9</priority><changefreq>monthly</changefreq></url>
  <url><loc>https://ihatepdf.cc/about/</loc><lastmod>{today}</lastmod><priority>0.5</priority><changefreq>monthly</changefreq></url>
  <url><loc>https://ihatepdf.cc/privacy-policy/</loc><lastmod>{today}</lastmod><priority>0.3</priority><changefreq>yearly</changefreq></url>
</urlset>'''
    return HttpResponse(sitemap_content, content_type='application/xml; charset=utf-8')


def robots(request):
    """Serve robots.txt."""
    robots_content = '''User-agent: *
Allow: /
Disallow: /sessions/

Sitemap: https://ihatepdf.cc/sitemap.xml
'''
    return HttpResponse(robots_content, content_type='text/plain')
import json
import zipfile
import tempfile
import base64
import os
import uuid
from pathlib import Path

from django.shortcuts import render
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt

import fitz  # PyMuPDF
from pptx import Presentation
from pptx.util import Inches
import markdown
from weasyprint import HTML
from pdf2docx import Converter


def index(request):
    """Home page with links to tools."""
    return render(request, 'index.html')


def about(request):
    """About page."""
    return render(request, 'about.html')


def privacy_policy(request):
    """Privacy policy page."""
    return render(request, 'privacy_policy.html')


def pdf_splitter(request):
    """PDF splitter page."""
    return render(request, 'pdf_splitter.html')


@require_http_methods(["POST"])
def pdf_preview(request):
    """Generate thumbnail previews for PDF pages."""
    pdf_file = request.FILES.get('pdf_file')

    if not pdf_file:
        return JsonResponse({'error': 'No PDF file provided'}, status=400)

    if not pdf_file.name.lower().endswith('.pdf'):
        return JsonResponse({'error': 'File must be a PDF'}, status=400)

    try:
        pdf_bytes = pdf_file.read()
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")

        pages = []
        for page_num in range(len(doc)):
            page = doc[page_num]
            # Create thumbnail (0.3 scale for preview)
            mat = fitz.Matrix(0.3, 0.3)
            pix = page.get_pixmap(matrix=mat)
            img_bytes = pix.tobytes("jpeg")
            img_base64 = base64.b64encode(img_bytes).decode('utf-8')
            pages.append({
                'index': page_num,
                'thumbnail': f'data:image/jpeg;base64,{img_base64}',
                'label': f'Page {page_num + 1}'
            })

        doc.close()

        # Store PDF in session as base64 for later download
        pdf_base64 = base64.b64encode(pdf_bytes).decode('utf-8')
        request.session['pdf_data'] = pdf_base64
        request.session['pdf_name'] = Path(pdf_file.name).stem

        return JsonResponse({'pages': pages, 'total': len(pages)})

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
def pdf_download(request):
    """Download split PDF with custom page order."""
    try:
        data = json.loads(request.body)
        page_order = data.get('page_order', [])
        output_format = data.get('output_format', 'pdf')

        pdf_base64 = request.session.get('pdf_data')
        base_name = request.session.get('pdf_name', 'document')

        if not pdf_base64:
            return JsonResponse({'error': 'No PDF in session. Please upload again.'}, status=400)

        if not page_order:
            return JsonResponse({'error': 'No pages selected'}, status=400)

        pdf_bytes = base64.b64decode(pdf_base64)
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")

        if output_format == 'pptx':
            # Export to PowerPoint
            prs = Presentation()
            prs.slide_width = Inches(13.333)  # 16:9 aspect ratio
            prs.slide_height = Inches(7.5)
            blank_layout = prs.slide_layouts[6]

            slide_width = prs.slide_width
            slide_height = prs.slide_height

            with tempfile.TemporaryDirectory() as temp_dir:
                for i, page_idx in enumerate(page_order):
                    if page_idx < 0 or page_idx >= len(doc):
                        continue

                    page = doc[page_idx]
                    mat = fitz.Matrix(2, 2)  # 2x zoom for quality
                    pix = page.get_pixmap(matrix=mat)
                    img_path = os.path.join(temp_dir, f"page_{i}.jpg")
                    pix.save(img_path)

                    # Calculate dimensions preserving aspect ratio
                    img_width = pix.width
                    img_height = pix.height
                    img_aspect = img_width / img_height
                    slide_aspect = slide_width / slide_height

                    if img_aspect > slide_aspect:
                        # Image is wider than slide - fit to width
                        width = slide_width
                        height = int(slide_width / img_aspect)
                    else:
                        # Image is taller than slide - fit to height
                        height = slide_height
                        width = int(slide_height * img_aspect)

                    # Center the image
                    left = (slide_width - width) / 2
                    top = (slide_height - height) / 2

                    slide = prs.slides.add_slide(blank_layout)
                    slide.shapes.add_picture(
                        img_path,
                        left=left,
                        top=top,
                        width=width,
                        height=height
                    )

                pptx_buffer = io.BytesIO()
                prs.save(pptx_buffer)
                pptx_buffer.seek(0)

            doc.close()

            response = HttpResponse(
                pptx_buffer.read(),
                content_type='application/vnd.openxmlformats-officedocument.presentationml.presentation'
            )
            response['Content-Disposition'] = f'attachment; filename="{base_name}.pptx"'
            return response

        # ZIP output for PDF or JPEG
        zip_buffer = io.BytesIO()

        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for i, page_idx in enumerate(page_order):
                if page_idx < 0 or page_idx >= len(doc):
                    continue

                page = doc[page_idx]

                if output_format == 'jpeg':
                    mat = fitz.Matrix(2, 2)
                    pix = page.get_pixmap(matrix=mat)
                    img_bytes = pix.tobytes("jpeg")
                    filename = f"{base_name}_page_{i + 1}.jpg"
                    zip_file.writestr(filename, img_bytes)
                else:
                    new_doc = fitz.open()
                    new_doc.insert_pdf(doc, from_page=page_idx, to_page=page_idx)
                    pdf_bytes_out = new_doc.tobytes()
                    new_doc.close()
                    filename = f"{base_name}_page_{i + 1}.pdf"
                    zip_file.writestr(filename, pdf_bytes_out)

        doc.close()
        zip_buffer.seek(0)

        response = HttpResponse(zip_buffer.read(), content_type='application/zip')
        response['Content-Disposition'] = f'attachment; filename="{base_name}_split.zip"'
        return response

    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["GET", "POST"])
def powerpoint_builder(request):
    """Build PowerPoint from uploaded images."""
    if request.method == 'GET':
        return render(request, 'powerpoint_builder.html')

    images = request.FILES.getlist('images')
    full_slide = request.POST.get('full_slide', 'true') == 'true'

    if not images:
        return JsonResponse({'error': 'No images provided'}, status=400)

    valid_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff'}
    for img in images:
        ext = Path(img.name).suffix.lower()
        if ext not in valid_extensions:
            return JsonResponse(
                {'error': f'Invalid image format: {img.name}. Supported: JPG, PNG, GIF, BMP, TIFF'},
                status=400
            )

    try:
        prs = Presentation()
        prs.slide_width = Inches(13.333)  # 16:9 aspect ratio
        prs.slide_height = Inches(7.5)

        blank_layout = prs.slide_layouts[6]  # Blank slide

        # Sort images by filename
        sorted_images = sorted(images, key=lambda x: x.name)

        with tempfile.TemporaryDirectory() as temp_dir:
            for img_file in sorted_images:
                # Save to temp file (python-pptx requires file path or file-like object)
                temp_path = os.path.join(temp_dir, img_file.name)
                with open(temp_path, 'wb') as f:
                    for chunk in img_file.chunks():
                        f.write(chunk)

                slide = prs.slides.add_slide(blank_layout)

                if full_slide:
                    slide.shapes.add_picture(
                        temp_path,
                        left=Inches(0),
                        top=Inches(0),
                        width=prs.slide_width,
                        height=prs.slide_height
                    )
                else:
                    # Center image, preserving aspect ratio
                    slide.shapes.add_picture(temp_path, left=Inches(0.5), top=Inches(0.5))

            # Save to bytes
            pptx_buffer = io.BytesIO()
            prs.save(pptx_buffer)
            pptx_buffer.seek(0)

        response = HttpResponse(
            pptx_buffer.read(),
            content_type='application/vnd.openxmlformats-officedocument.presentationml.presentation'
        )
        response['Content-Disposition'] = 'attachment; filename="presentation.pptx"'
        return response

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


# PDF Mixer views

def pdf_mixer(request):
    """PDF mixer page."""
    return render(request, 'pdf_mixer.html')


@require_http_methods(["POST"])
def pdf_mixer_upload(request):
    """Upload a PDF for the mixer and return page thumbnails."""
    pdf_file = request.FILES.get('pdf_file')

    if not pdf_file:
        return JsonResponse({'error': 'No PDF file provided'}, status=400)

    if not pdf_file.name.lower().endswith('.pdf'):
        return JsonResponse({'error': 'File must be a PDF'}, status=400)

    try:
        pdf_bytes = pdf_file.read()
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")

        pages = []
        for page_num in range(len(doc)):
            page = doc[page_num]
            # Create thumbnail (0.25 scale for smaller previews)
            mat = fitz.Matrix(0.25, 0.25)
            pix = page.get_pixmap(matrix=mat)
            img_bytes = pix.tobytes("jpeg")
            img_base64 = base64.b64encode(img_bytes).decode('utf-8')
            pages.append({
                'index': page_num,
                'thumbnail': f'data:image/jpeg;base64,{img_base64}',
            })

        doc.close()

        # Store PDF in session with unique key
        session_key = f'mixer_pdf_{uuid.uuid4().hex[:8]}'
        pdf_base64 = base64.b64encode(pdf_bytes).decode('utf-8')
        request.session[session_key] = pdf_base64

        return JsonResponse({
            'pages': pages,
            'total': len(pages),
            'session_key': session_key
        })

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
def pdf_mixer_preview_page(request):
    """Get a higher resolution preview of a specific page."""
    try:
        data = json.loads(request.body)
        session_key = data.get('session_key')
        page_index = data.get('page_index')

        if not session_key or page_index is None:
            return JsonResponse({'error': 'Missing parameters'}, status=400)

        pdf_base64 = request.session.get(session_key)
        if not pdf_base64:
            return JsonResponse({'error': 'PDF not found in session'}, status=400)

        pdf_bytes = base64.b64decode(pdf_base64)
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")

        if page_index < 0 or page_index >= len(doc):
            doc.close()
            return JsonResponse({'error': 'Invalid page index'}, status=400)

        page = doc[page_index]
        # Higher resolution for preview (1.0 scale instead of 0.25)
        mat = fitz.Matrix(1.0, 1.0)
        pix = page.get_pixmap(matrix=mat)
        img_bytes = pix.tobytes("jpeg")
        img_base64 = base64.b64encode(img_bytes).decode('utf-8')

        doc.close()

        return JsonResponse({
            'thumbnail': f'data:image/jpeg;base64,{img_base64}'
        })

    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
def pdf_mixer_merge(request):
    """Merge selected pages from multiple PDFs into a single PDF."""
    try:
        data = json.loads(request.body)
        pages_to_merge = data.get('pages', [])

        if not pages_to_merge:
            return JsonResponse({'error': 'No pages selected'}, status=400)

        # Create new PDF document
        output_doc = fitz.open()

        for page_info in pages_to_merge:
            session_key = page_info.get('session_key')
            page_index = page_info.get('page_index')

            if not session_key or page_index is None:
                continue

            pdf_base64 = request.session.get(session_key)
            if not pdf_base64:
                continue

            pdf_bytes = base64.b64decode(pdf_base64)
            source_doc = fitz.open(stream=pdf_bytes, filetype="pdf")

            if 0 <= page_index < len(source_doc):
                output_doc.insert_pdf(source_doc, from_page=page_index, to_page=page_index)

            source_doc.close()

        if len(output_doc) == 0:
            output_doc.close()
            return JsonResponse({'error': 'No valid pages to merge'}, status=400)

        # Save to bytes
        pdf_output = output_doc.tobytes()
        output_doc.close()

        response = HttpResponse(pdf_output, content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="mixed_document.pdf"'
        return response

    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


# PDF Password Remover views

def pdf_password_remover(request):
    """PDF password remover page."""
    return render(request, 'pdf_password_remover.html')


@require_http_methods(["POST"])
def pdf_password_upload(request):
    """Upload a PDF and check if it's password protected."""
    pdf_file = request.FILES.get('pdf_file')

    if not pdf_file:
        return JsonResponse({'error': 'No PDF file provided'}, status=400)

    if not pdf_file.name.lower().endswith('.pdf'):
        return JsonResponse({'error': 'File must be a PDF'}, status=400)

    try:
        pdf_bytes = pdf_file.read()
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")

        is_encrypted = doc.is_encrypted
        needs_password = doc.needs_pass

        doc.close()

        # Store PDF in session
        pdf_base64 = base64.b64encode(pdf_bytes).decode('utf-8')
        request.session['password_pdf_data'] = pdf_base64
        request.session['password_pdf_name'] = Path(pdf_file.name).stem

        return JsonResponse({
            'is_encrypted': is_encrypted,
            'needs_password': needs_password,
            'filename': pdf_file.name
        })

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
def pdf_password_remove(request):
    """Remove password from PDF and return unprotected version."""
    try:
        data = json.loads(request.body)
        password = data.get('password', '')

        pdf_base64 = request.session.get('password_pdf_data')
        base_name = request.session.get('password_pdf_name', 'document')

        if not pdf_base64:
            return JsonResponse({'error': 'No PDF in session. Please upload again.'}, status=400)

        pdf_bytes = base64.b64decode(pdf_base64)
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")

        # Try to authenticate with password
        if doc.needs_pass:
            auth_result = doc.authenticate(password)
            if auth_result == 0:
                doc.close()
                return JsonResponse({'error': 'Incorrect password'}, status=400)

        # Create a new unprotected PDF
        # We need to save it without encryption
        output_bytes = doc.tobytes(garbage=4, deflate=True)
        doc.close()

        response = HttpResponse(output_bytes, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{base_name}_unlocked.pdf"'
        return response

    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


# PDF to Text views

def pdf_to_text(request):
    """PDF to text converter page."""
    return render(request, 'pdf_to_text.html')


@require_http_methods(["POST"])
def pdf_text_extract(request):
    """Extract text from uploaded PDF."""
    pdf_file = request.FILES.get('pdf_file')

    if not pdf_file:
        return JsonResponse({'error': 'No PDF file provided'}, status=400)

    if not pdf_file.name.lower().endswith('.pdf'):
        return JsonResponse({'error': 'File must be a PDF'}, status=400)

    try:
        pdf_bytes = pdf_file.read()
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")

        # Extract text from each page
        pages_text = []
        full_text = ""
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text()
            pages_text.append({
                'page': page_num,
                'text': text,
                'char_count': len(text)
            })
            full_text += text + "\n\n"

        doc.close()

        # Store text in session
        request.session['pdf_text_data'] = full_text
        request.session['pdf_text_name'] = Path(pdf_file.name).stem

        return JsonResponse({
            'pages': pages_text,
            'total_pages': len(pages_text),
            'total_chars': len(full_text),
            'filename': pdf_file.name
        })

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
def pdf_text_download(request):
    """Download extracted text as .txt file."""
    try:
        data = json.loads(request.body)
        edited_text = data.get('text', '')

        text_data = request.session.get('pdf_text_data')
        base_name = request.session.get('pdf_text_name', 'document')

        if not text_data:
            return JsonResponse({'error': 'No extracted text in session. Please upload again.'}, status=400)

        # Use edited text if provided, otherwise stored text
        text_to_download = edited_text if edited_text else text_data

        response = HttpResponse(text_to_download, content_type='text/plain; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="{base_name}.txt"'
        return response

    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


# PDF to Word views

def pdf_to_word(request):
    """PDF to Word converter page."""
    return render(request, 'pdf_to_word.html')


@require_http_methods(["POST"])
def pdf_to_word_convert(request):
    """Convert uploaded PDF to Word (.docx)."""
    pdf_file = request.FILES.get('pdf_file')

    if not pdf_file:
        return JsonResponse({'error': 'No PDF file provided'}, status=400)

    if not pdf_file.name.lower().endswith('.pdf'):
        return JsonResponse({'error': 'File must be a PDF'}, status=400)

    try:
        pdf_bytes = pdf_file.read()
        base_name = Path(pdf_file.name).stem

        with tempfile.TemporaryDirectory() as temp_dir:
            pdf_path = os.path.join(temp_dir, 'input.pdf')
            docx_path = os.path.join(temp_dir, 'output.docx')

            with open(pdf_path, 'wb') as f:
                f.write(pdf_bytes)

            cv = Converter(pdf_path)
            cv.convert(docx_path)
            cv.close()

            with open(docx_path, 'rb') as f:
                docx_bytes = f.read()

        response = HttpResponse(
            docx_bytes,
            content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        )
        response['Content-Disposition'] = f'attachment; filename="{base_name}.docx"'
        return response

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


# Markdown to PDF views

def markdown_to_pdf(request):
    """Markdown to PDF converter page."""
    return render(request, 'markdown_to_pdf.html')


@require_http_methods(["POST"])
def markdown_render(request):
    """Render markdown to HTML for preview."""
    try:
        data = json.loads(request.body)
        markdown_text = data.get('markdown', '')

        if not markdown_text:
            return JsonResponse({'error': 'No markdown provided'}, status=400)

        # Convert markdown to HTML with extensions for tables, code highlighting, etc.
        html_content = markdown.markdown(
            markdown_text,
            extensions=[
                'extra',
                'codehilite',
                'tables',
                'fenced_code',
                'toc',
                'sane_lists'
            ]
        )

        return JsonResponse({'html': html_content})

    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
def markdown_generate_pdf(request):
    """Generate PDF from markdown."""
    try:
        data = json.loads(request.body)
        markdown_text = data.get('markdown', '')
        filename = data.get('filename', 'document')

        if not markdown_text:
            return JsonResponse({'error': 'No markdown provided'}, status=400)

        # Convert markdown to HTML with extensions
        html_content = markdown.markdown(
            markdown_text,
            extensions=[
                'extra',
                'codehilite',
                'tables',
                'fenced_code',
                'toc',
                'sane_lists'
            ]
        )

        # Create full HTML document with nice styling
        full_html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            line-height: 1.6;
            max-width: 800px;
            margin: 0 auto;
            padding: 40px;
            color: #1a1a1a;
            background: white;
        }}
        h1, h2, h3, h4, h5, h6 {{
            color: #2d3748;
            margin-top: 1.5em;
            margin-bottom: 0.5em;
            font-weight: 600;
        }}
        h1 {{ font-size: 2em; border-bottom: 2px solid #e2e8f0; padding-bottom: 0.3em; }}
        h2 {{ font-size: 1.5em; border-bottom: 1px solid #e2e8f0; padding-bottom: 0.2em; }}
        h3 {{ font-size: 1.25em; }}
        p {{ margin-bottom: 1em; }}
        a {{ color: #2563eb; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
        code {{
            background: #f1f5f9;
            padding: 0.2em 0.4em;
            border-radius: 3px;
            font-family: 'Courier New', monospace;
            font-size: 0.9em;
        }}
        pre {{
            background: #1e293b;
            color: #e2e8f0;
            padding: 1em;
            border-radius: 6px;
            overflow-x: auto;
            margin: 1em 0;
        }}
        pre code {{
            background: none;
            padding: 0;
            color: inherit;
        }}
        blockquote {{
            border-left: 4px solid #cbd5e1;
            margin: 1em 0;
            padding-left: 1em;
            color: #64748b;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 1em 0;
        }}
        th, td {{
            border: 1px solid #e2e8f0;
            padding: 0.75em;
            text-align: left;
        }}
        th {{
            background: #f8fafc;
            font-weight: 600;
        }}
        tr:nth-child(even) {{
            background: #f8fafc;
        }}
        ul, ol {{
            margin: 1em 0;
            padding-left: 2em;
        }}
        li {{ margin: 0.5em 0; }}
        hr {{
            border: none;
            border-top: 2px solid #e2e8f0;
            margin: 2em 0;
        }}
        img {{
            max-width: 100%;
            height: auto;
            border-radius: 6px;
        }}
    </style>
</head>
<body>
    {html_content}
</body>
</html>
        """

        # Generate PDF using weasyprint
        pdf_buffer = io.BytesIO()
        HTML(string=full_html).write_pdf(pdf_buffer)
        pdf_buffer.seek(0)

        response = HttpResponse(pdf_buffer.read(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}.pdf"'
        return response

    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
