import qrcode
import os
import io
from io import BytesIO
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from docx import Document as DocxDocument
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from django.conf import settings as django_settings

# Register font for Tajik Cyrillic support
FONT_PATH = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'Arial.ttf')
DEFAULT_FONT = 'Helvetica'

if os.path.exists(FONT_PATH):
    try:
        pdfmetrics.registerFont(TTFont('Arial', FONT_PATH))
        DEFAULT_FONT = 'Arial'
    except Exception as e:
        print(f"Warning: Failed to register Arial font: {e}")
else:
    common_fonts = ['arial.ttf', 'times.ttf', 'calibri.ttf']
    for font in common_fonts:
        path = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', font)
        if os.path.exists(path):
            try:
                pdfmetrics.registerFont(TTFont('CyrillicFont', path))
                DEFAULT_FONT = 'CyrillicFont'
                break
            except:
                continue

def generate_qr_code_buffer(data):
    """Generates a QR code image and returns it as a BytesIO buffer (PNG)."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=6,
        border=1, 
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    buf = BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return buf

def generate_signature_stamp_buffer(user_name, role_name):
    """Generates a professional blue ink signature stamp for a user."""
    from PIL import Image, ImageDraw, ImageFont
    import datetime
    
    # Canvas size for the stamp
    width, height = 300, 150
    # Professional blue ink color
    ink_color = (0, 32, 128) # Dark blue
    
    img = Image.new('RGBA', (width, height), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)
    
    # Draw double border
    draw.rectangle([5, 5, width-5, height-5], outline=ink_color, width=3)
    draw.rectangle([10, 10, width-10, height-10], outline=ink_color, width=1)
    
    # Load fonts (fallback to default if necessary)
    font = None
    
    # Potential font paths for Windows and Linux
    font_paths = [
        # Windows
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'arialbd.ttf'),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'arial.ttf'),
        # Linux (Docker)
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "LiberationSans-Bold.ttf", # Might be in current path or system
    ]

    title_font = None
    name_font = None
    detail_font = None

    for path in font_paths:
        try:
            if os.path.exists(path) or not path.startswith(("/", "C:")):
                title_font = ImageFont.truetype(path, 20)
                name_font = ImageFont.truetype(path, 24)
                detail_font = ImageFont.truetype(path, 16)
                print(f"DEBUG: Successfully loaded font from {path}")
                break
        except Exception as e:
            continue

    if not title_font:
        print("DEBUG: Using default font (Warning: Cyrillic might not display correctly)")
        title_font = ImageFont.load_default()
        name_font = ImageFont.load_default()
        detail_font = ImageFont.load_default()
    
    # Draw Text
    draw.text((width/2, 30), "ИМЗОИ ЭЛЕКТРОНИ", font=title_font, fill=ink_color, anchor="mm")
    draw.text((width/2, 65), user_name.upper(), font=name_font, fill=ink_color, anchor="mm")
    draw.text((width/2, 95), role_name, font=detail_font, fill=ink_color, anchor="mm")
    
    date_str = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
    draw.text((width/2, 125), f"Сана: {date_str}", font=detail_font, fill=ink_color, anchor="mm")
    
    # Optional: Add small verification pattern/seal
    draw.ellipse([width-40, 20, width-15, 45], outline=ink_color, width=1)
    draw.text((width-27, 32), "D", font=detail_font, fill=ink_color, anchor="mm")

    buf = BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return buf

def onlyoffice_convert(file_url, from_ext, to_ext='pdf'):
    """Converts a document using OnlyOffice Conversion Service."""
    import requests
    import json
    
    # Internal Docker URL for OnlyOffice
    convert_url = "http://onlyoffice/ConvertService.ashx"
    
    # Payload for OnlyOffice
    payload = {
        "async": False,
        "filetype": from_ext.replace('.', ''),
        "outputtype": to_ext,
        "key": str(__import__('uuid').uuid4())[:8], # Random key for conversion
        "title": f"preview.{to_ext}",
        "url": file_url,
    }
    
    try:
        response = requests.post(convert_url, json=payload, timeout=10)
        if response.status_code == 200:
            content_type = response.headers.get('Content-Type', '')
            
            # Try JSON first
            if 'json' in content_type or response.text.strip().startswith('{'):
                try:
                    data = response.json()
                    if 'fileUrl' in data:
                        return data['fileUrl'].replace('localhost:8080', 'onlyoffice').replace('127.0.0.1:8080', 'onlyoffice')
                except:
                    pass
            
            # Fallback to XML parsing
            if 'xml' in content_type or response.text.strip().startswith('<?xml') or '<FileUrl>' in response.text:
                import re
                match = re.search(r'<FileUrl>(.*?)</FileUrl>', response.text)
                if match:
                    url = match.group(1).replace('&amp;', '&')
                    return url.replace('localhost:8080', 'onlyoffice').replace('127.0.0.1:8080', 'onlyoffice')
                
            print(f"OnlyOffice Convert Unknown Response: {response.text[:200]}")
        else:
            print(f"OnlyOffice Convert HTTP Error: {response.status_code}. Raw: {response.text[:200]}")
    except Exception as e:
        print(f"OnlyOffice Convert Request Error: {e}")
    return None

def get_pdf_page_image(file_stream, page_index=0):
    """Converts a PDF page to a PNG image buffer using PyMuPDF."""
    import fitz
    try:
        # Ensure we have bytes
        if hasattr(file_stream, 'read'):
            file_stream.seek(0)
            content = file_stream.read()
        else:
            content = file_stream
            
        if not content:
            print("Error: PDF content is empty")
            return None
            
        doc = fitz.open(stream=content, filetype="pdf")
        if len(doc) == 0:
            print("Error: PDF has no pages")
            return None
            
        if page_index >= len(doc):
            page_index = 0 # Fallback to first page
            
        page = doc.load_page(page_index)
        # Higher resolution for clarity
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
        buf = BytesIO()
        buf.write(pix.tobytes("png"))
        buf.seek(0)
        return buf
    except Exception as e:
        print(f"CRITICAL Error generating PDF preview: {e}")
        import traceback
        traceback.print_exc()
        return None

def get_pdf_page_count(file_stream):
    """Returns the total number of pages in a PDF."""
    import fitz
    try:
        if hasattr(file_stream, 'read'):
            file_stream.seek(0)
            content = file_stream.read()
        else:
            content = file_stream
        if not content: return 0
        doc = fitz.open(stream=content, filetype="pdf")
        return len(doc)
    except:
        return 0

def insert_qr_pdf(file_stream, image_buffer, x_px, y_px, size_px, canvas_width, canvas_height, page_index=0):
    """
    Inserts an image (QR or Stamp) into PDF at precise coordinates.
    x_px, y_px are relative to the UI canvas (e.g. 595x842).
    """
    try:
        file_stream.seek(0)
        reader = PdfReader(file_stream)
        writer = PdfWriter()
        
        for i, page in enumerate(reader.pages):
            page_width = float(page.mediabox.width)
            page_height = float(page.mediabox.height)
            
            if i == page_index:
                overlay_buffer = BytesIO()
                c = canvas.Canvas(overlay_buffer, pagesize=(page_width, page_height))
                
                pdf_x = (x_px / canvas_width) * page_width
                pdf_y = page_height - ((y_px + size_px) / canvas_height) * page_height
                pdf_size_w = (size_px / canvas_width) * page_width
                # Calculate height proportional to original image if needed, or just use square for QR
                # For stamp we might want different aspect ratio, but size_px is the bounding box
                pdf_size_h = (size_px / canvas_width) * page_width 
                
                # Check image ratio
                from PIL import Image
                image_buffer.seek(0)
                img = Image.open(image_buffer)
                ratio = img.height / img.width
                pdf_size_h = pdf_size_w * ratio
                image_buffer.seek(0)
                
                c.drawImage(ImageReader(image_buffer), pdf_x, pdf_y, width=pdf_size_w, height=pdf_size_h)
                c.save()
                overlay_buffer.seek(0)
                
                overlay_reader = PdfReader(overlay_buffer)
                page.merge_page(overlay_reader.pages[0])
                
            writer.add_page(page)
        
        output = BytesIO()
        writer.write(output)
        output.seek(0)
        return output
    except Exception as e:
        print(f"DEBUG insert_qr_pdf ERROR: {e}")
        raise

def insert_qr_docx(file_stream, image_buffer, x_px, y_px, size_px, canvas_width, canvas_height, page_index=0):
    """
    Inserts a floating image (Stamp or QR) into DOCX using OOXML.
    """
    from docx.oxml import parse_xml
    from docx.oxml.ns import nsdecls
    from docx.shared import Inches
    from PIL import Image
    
    try:
        file_stream.seek(0)
        doc = DocxDocument(file_stream)
        
        # 1. Add image to document package
        temp_p = doc.add_paragraph()
        run = temp_p.add_run()
        picture = run.add_picture(image_buffer)
        r_id = picture._inline.graphic.graphicData.pic.blipFill.blip.embed
        
        # Remove the temporary paragraph
        p_element = temp_p._p
        p_element.getparent().remove(p_element)
        
        # 2. Coordinate conversion
        PAGE_WIDTH_EMU = 210 * 36000
        PAGE_HEIGHT_EMU = 297 * 36000
        
        emu_x = int((x_px / canvas_width) * PAGE_WIDTH_EMU)
        emu_y = int((y_px / canvas_height) * PAGE_HEIGHT_EMU)
        emu_w = int((size_px / canvas_width) * PAGE_WIDTH_EMU)
        
        # Aspect ratio aware height
        image_buffer.seek(0)
        img = Image.open(image_buffer)
        ratio = img.height / img.width
        emu_h = int(emu_w * ratio)

        # 3. Create Floating Image XML
        import random
        unique_id = random.randint(1000, 9999)
        
        xml = f"""
        <w:drawing {nsdecls('w', 'wp', 'a', 'pic', 'r')}>
          <wp:anchor distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="251658240" behindDoc="0" locked="0" layoutInCell="1" allowOverlap="1">
            <wp:simplePos x="0" y="0"/>
            <wp:positionH relativeFrom="page"><wp:posOffset>{emu_x}</wp:posOffset></wp:positionH>
            <wp:positionV relativeFrom="page"><wp:posOffset>{emu_y}</wp:posOffset></wp:positionV>
            <wp:extent cx="{emu_w}" cy="{emu_h}"/>
            <wp:wrapNone/>
            <wp:docPr id="{unique_id}" name="Signature Image"/>
            <wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noMove="1" noResize="1" noRot="1" noChangeAspect="1" noSelect="1"/></wp:cNvGraphicFramePr>
            <a:graphic>
              <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
                <pic:pic>
                  <pic:nvPicPr><pic:cNvPr id="{unique_id + 1}" name="SigImg"/><pic:cNvPicPr/></pic:nvPicPr>
                  <pic:blipFill><a:blip r:embed="{r_id}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
                  <pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{emu_w}" cy="{emu_h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:ln><a:noFill/></a:ln></pic:spPr>
                </pic:pic>
              </a:graphicData>
            </a:graphic>
          </wp:anchor>
        </w:drawing>
        """
        
        p = doc.paragraphs[min(len(doc.paragraphs)-1, page_index * 20)] if doc.paragraphs else doc.add_paragraph()
        run = p.add_run()
        run._r.append(parse_xml(xml))
        
        output = BytesIO()
        doc.save(output)
        output.seek(0)
        return output
    except Exception as e:
        print(f"DEBUG insert_qr_docx ERROR: {e}")
        raise

def apply_signature_pdf(file_stream, metadata):
    """Applies signature to a PDF file with page-size awareness."""
    from django.conf import settings as django_settings
    
    doc_uuid = metadata.get('uuid', 'unknown')
    doc_hash = metadata.get('hash', '')
    verification_domain = getattr(django_settings, 'VERIFICATION_DOMAIN', 'https://docuflow.tj')
    
    # Include hash in verification URL for integrity checking
    if doc_hash:
        verify_url = f"{verification_domain}/verify/{doc_uuid}/?h={doc_hash[:16]}"
    else:
        verify_url = f"{verification_domain}/verify/{doc_uuid}/"
    
    header_text = f"Рамзи ҳуҷҷат: {doc_uuid}"
    footer_text = f"Бо имзои электронии рақамии низом тасдиқ шудааст. Рамзи Ҳуҷҷат: {doc_uuid}"
    
    reader = PdfReader(file_stream)
    writer = PdfWriter()
    
    # Generate QR Code
    qr_buffer = generate_qr_code_buffer(verify_url)
    
    # Apply signature to the LAST page
    pages_count = len(reader.pages)
    
    for i, page in enumerate(reader.pages):
        # Determine the size of the current page
        page_width = float(page.mediabox.width)
        page_height = float(page.mediabox.height)
        
        # Create overlay ONLY for the last page
        if i == pages_count - 1:
            overlay_buffer = BytesIO()
            c = canvas.Canvas(overlay_buffer, pagesize=(page_width, page_height))
            
            # 1. Header (Top Left)
            c.setFont(DEFAULT_FONT, 8)
            c.setFillColorRGB(0, 0, 0)
            c.drawString(50, page_height - 40, header_text)
            
            # 2. QR Code (Bottom Center)
            qr_size = 50
            c.drawImage(ImageReader(qr_buffer), (page_width / 2) - (qr_size / 2), 60, width=qr_size, height=qr_size)
            
            # 3. Footer Line and Text
            c.setStrokeColorRGB(0.1, 0.1, 0.1)
            c.setLineWidth(0.8)
            c.line(50, 55, page_width - 50, 55)
            
            c.setFont(DEFAULT_FONT, 8)
            c.setFillColorRGB(0, 0, 0)
            c.drawString(50, 40, footer_text)
            
            c.save()
            overlay_buffer.seek(0)
            
            overlay_reader = PdfReader(overlay_buffer)
            overlay_page = overlay_reader.pages[0]
            page.merge_page(overlay_page)
            
        writer.add_page(page)
    
    output = BytesIO()
    writer.write(output)
    output.seek(0)
    return output

    output = BytesIO()
    writer.write(output)
    output.seek(0)
    return output

def apply_signature(file_stream, file_type, metadata):
    """Universal function to apply digital signature based on user requested layout."""
    from django.conf import settings as django_settings
    
    # Only log in DEBUG mode
    if getattr(django_settings, 'DEBUG', False):
        log_path = os.path.join(os.getcwd(), 'signing_debug.log')
        with open(log_path, 'a', encoding='utf-8') as lg:
            lg.write(f"Attempting to sign {file_type} for metadata: {metadata}\n")

    try:
        if file_type.lower() == 'pdf':
            res = apply_signature_pdf(file_stream, metadata)
            if getattr(django_settings, 'DEBUG', False):
                with open(log_path, 'a', encoding='utf-8') as lg:
                    lg.write("PDF signing successful\n")
            return res
        elif file_type.lower() == 'docx':
            # We add QR to footer AND end of body for guaranteed visibility
            doc = DocxDocument(file_stream)
            doc_uuid = metadata.get('uuid', 'unknown')
            doc_hash = metadata.get('hash', '')
            verification_domain = getattr(django_settings, 'VERIFICATION_DOMAIN', 'https://docuflow.tj')
            
            # Include hash in verification URL for integrity checking
            if doc_hash:
                verify_url = f"{verification_domain}/verify/{doc_uuid}/?h={doc_hash[:16]}"
            else:
                verify_url = f"{verification_domain}/verify/{doc_uuid}/"
            
            qr_buffer = generate_qr_code_buffer(verify_url)
            
            # 1. Add QR to footer (Standard for DocuFlow)
            for section in doc.sections:
                footer = section.footer
                footer.is_linked_to_previous = False
                p_f = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
                p_f.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                run_f = p_f.add_run()
                qr_buffer.seek(0)
                run_f.add_picture(qr_buffer, width=Pt(50))
                
                p_info = footer.add_paragraph()
                p_info.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                run_info = p_info.add_run(f"Рамзи тасдиқ: {doc_uuid}")
                run_info.font.size = Pt(8)
            
            output = BytesIO()
            doc.save(output)
            output.seek(0)
            
            if getattr(django_settings, 'DEBUG', False):
                with open(log_path, 'a', encoding='utf-8') as lg:
                    lg.write("DOCX signing successful (Body + Footer)\n")
            return output
        else:
            raise ValueError(f"Unsupported file type: {file_type}")
    except Exception as e:
        if getattr(django_settings, 'DEBUG', False):
            log_path = os.path.join(os.getcwd(), 'signing_debug.log')
            with open(log_path, 'a', encoding='utf-8') as lg:
                lg.write(f"FAILED to sign: {str(e)}\n")
        raise Exception(f"Failed to apply signature: {str(e)}")
