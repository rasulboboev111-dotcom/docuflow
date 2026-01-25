import io
import os
from docx import Document as DocxDocument
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from django.core.files.base import ContentFile
from django.utils import timezone

class DocumentGenerator:
    """
    Service class to generate structured .docx documents using python-docx.
    """
    
    @staticmethod
    def generate_default_docx(title="Ҳуҷҷати нав", description=""):
        """
        Generates a truly empty .docx document as requested by the user.
        """
        doc = DocxDocument()
        
        # We don't add anything here anymore to keep it truly blank.
        # doc.add_paragraph(' ') # Some software requires at least one paragraph
        
        # Save to Buffer
        buffer = io.BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        
        filename = f"нав_{timezone.now().strftime('%Y%m%d_%H%M%S')}.docx"
        return ContentFile(buffer.read()), filename
