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
    """Generates a QR code image and returns it as a BytesIO buffer."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,  # 30% error correction for better resilience
        box_size=10,
        border=1, 
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    buf = BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return buf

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
            qr_size = 70
            c.drawImage(ImageReader(qr_buffer), (page_width / 2) - (qr_size / 2), 70, width=qr_size, height=qr_size)
            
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
            
            # 1. Add to Body End
            doc.add_paragraph("\n")
            p_end = doc.add_paragraph()
            p_end.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run_e = p_end.add_run("--- ҲУҶҶАТИ ТАВДИҚШУДА / ПОДПИСАННЫЙ ДОКУМЕНТ ---")
            run_e.bold = True
            run_e.font.size = Pt(10)
            
            p_qr_body = doc.add_paragraph()
            p_qr_body.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run_qr_b = p_qr_body.add_run()
            qr_buffer.seek(0)
            run_qr_b.add_picture(qr_buffer, width=Inches(1.0))
            
            p_info = doc.add_paragraph()
            p_info.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run_info = p_info.add_run(f"Рамзи тасдиқ: {doc_uuid}")
            run_info.font.size = Pt(8)

            # 2. Also keep footer (standard)
            # Re-using apply_signature_docx logic but integrated here to avoid double loading
            for section in doc.sections:
                footer = section.footer
                footer.is_linked_to_previous = False
                p_f = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
                p_f.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run_f = p_f.add_run()
                qr_buffer.seek(0)
                run_f.add_picture(qr_buffer, width=Inches(0.6))
            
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
