import uuid
import os
import io
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.utils import timezone

def document_upload_to(instance, filename):
    """Dynamic path: archive/ for archived docs, documents/Y/m/d/ for others."""
    if instance.status == 'ARCHIVED' or instance.status == 'APPROVED':
        return f'archive/{filename}'
    
    # Default path for active documents
    now = timezone.now()
    return f"documents/{now.year}/{now.month:02d}/{now.day:02d}/{filename}"

class DocumentRegistry(models.Model):
    name = models.CharField(max_length=255, verbose_name=_('Номи феҳрист'))
    description = models.TextField(blank=True, null=True, verbose_name=_('Тавсиф'))
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = _('Феҳристи бақайдгирӣ')
        verbose_name_plural = _('Феҳристҳои бақайдгирӣ')

class DocumentTemplate(models.Model):
    name = models.CharField(max_length=255, verbose_name=_('Номи шаблон'))
    file = models.FileField(upload_to='templates/', verbose_name=_('Файли шаблон'))
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = _('Шаблон')
        verbose_name_plural = _('Шаблонҳо')

class Document(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    class DocType(models.TextChoices):
        INCOMING = 'INCOMING', _('Воридотӣ')
        OUTGOING = 'OUTGOING', _('Содиротӣ')
        INTERNAL = 'INTERNAL', _('Дохилӣ')
        PROTOCOL = 'PROTOCOL', _('Протокол')

    class Status(models.TextChoices):
        SINGLE_WINDOW = 'SINGLE_WINDOW', _('Равзанаи ягона')
        PENDING_ENGINEER = 'PENDING_ENGINEER', _('Интизори муҳандис')
        PENDING_MANAGER = 'PENDING_MANAGER', _('Интизори мудир')
        PENDING_DEPUTY = 'PENDING_DEPUTY', _('Интизори муовин')
        PENDING_DIRECTOR = 'PENDING_DIRECTOR', _('Интизори директор')
        APPROVED = 'APPROVED', _('Тасдиқшуда')
        ARCHIVED = 'ARCHIVED', _('Дар архив')
        REJECTED = 'REJECTED', _('Радшуда')

    class Priority(models.TextChoices):
        LOW = 'LOW', _('Паст')
        NORMAL = 'NORMAL', _('Миёна')
        HIGH = 'HIGH', _('Баланд')
        URGENT = 'URGENT', _('Муҳим')

    title = models.CharField(max_length=255, verbose_name=_('Номи ҳуҷҷат'))
    sender = models.CharField(max_length=255, blank=True, null=True, verbose_name=_('Ирсолкунанда'))
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.NORMAL, verbose_name=_('Приоритет'))
    doc_type = models.CharField(max_length=20, choices=DocType.choices, default=DocType.INTERNAL, verbose_name=_('Намуди ҳуҷҷат'))
    status = models.CharField(max_length=40, choices=Status.choices, default=Status.SINGLE_WINDOW, verbose_name=_('Ҳолат'))
    file = models.FileField(upload_to=document_upload_to, verbose_name=_('Файл'), blank=True, null=True)
    
    registry = models.ForeignKey(DocumentRegistry, on_delete=models.SET_NULL, null=True, blank=True, related_name='documents', verbose_name=_('Феҳристи бақайдгирӣ'))
    description = models.TextField(blank=True, null=True, verbose_name=_('Маълумоти мухтасар'))
    
    # Settings from Image 3
    is_bih = models.BooleanField(default=False, verbose_name=_('БИХ'))
    no_qr = models.BooleanField(default=False, verbose_name=_('Бе рамзи QR'))
    send_as_link = models.BooleanField(default=False, verbose_name=_('Интиқол ҳамчун истинод ба қабулкунанда'))
    
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='created_documents', verbose_name=_('Созанда'))
    current_handler = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='pending_documents', verbose_name=_('Масъули ҷорӣ'))
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('Санаи сохт'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('Санаи тағйир'))
    document_hash = models.CharField(max_length=64, blank=True, null=True, verbose_name=_('Ҳеши ҳуҷҷат'))

    def __str__(self):
        return self.title

    @property
    def file_extension(self):
        if not self.file:
            return ""
        name = self.file.name.lower()
        if '.pdf' in name:
            return '.pdf'
        if '.docx' in name:
            return '.docx'
        if '.doc' in name:
            return '.doc'
        return os.path.splitext(name)[1]


    @property
    def safe_file_size(self):
        try:
            if self.file and self.file.name:
                return self.file.size
        except:
            return None
        return None

    def get_preview_url(self):
        from django.urls import reverse
        try:
            return reverse('document_proxy', args=[self.pk])
        except:
            return None

    def save(self, *args, **kwargs):
        # 1. Check if status is changing to ARCHIVED or APPROVED
        is_archiving = False
        if self.pk:
            old_instance = Document.objects.filter(pk=self.pk).only('status', 'file').first()
            if old_instance and old_instance.status not in [self.Status.ARCHIVED, self.Status.APPROVED] and self.status in [self.Status.ARCHIVED, self.Status.APPROVED]:
                is_archiving = True

        # 2. Save normally first to update status (if needed)
        super().save(*args, **kwargs)

        # 3. Move file to archive folder if it was archiving
        if is_archiving and self.file:
            current_path = self.file.name
            new_path = f"archive/{os.path.basename(current_path)}"
            
            if current_path != new_path:
                from django.core.files.storage import default_storage
                if default_storage.exists(current_path):
                    # In MinIO/S3, rename is essentially copy + delete
                    try:
                        # Move file in storage
                        with default_storage.open(current_path, 'rb') as f:
                            # We use save(save=False) to avoid recursion, but we need to update the instance
                            self.file.save(os.path.basename(current_path), f, save=False)
                        
                        # Delete old file
                        default_storage.delete(current_path)
                        
                        # Final save to record new path
                        super().save(update_fields=['file'])
                    except Exception as e:
                        print(f"DEBUG STORAGE MOVE ERROR: {e}")

    def sign_file(self):
        """Applies digital signature to the document file."""
        from core.utils import apply_signature
        from django.core.files.base import ContentFile
        import os
        import hashlib

        if not self.file:
            raise Exception("Файл не ёфт нашуд.")

        ext = self.file_extension.lower()
        can_visually_sign = ext in ['.pdf', '.docx']
        file_type = ext.replace('.', '') if ext.startswith('.') else 'unknown'

        try:
            # Read file content
            self.file.open('rb')
            content = self.file.read()
            self.file.close()

            if can_visually_sign:
                metadata = {'uuid': str(self.uuid)}
                signed_buffer = apply_signature(io.BytesIO(content), file_type, metadata)
                
                # Ensure we are at the beginning before reading
                signed_buffer.seek(0)
                data = signed_buffer.read()
                
                # Calculate SHA256 hash of the signed document
                self.document_hash = hashlib.sha256(data).hexdigest()
                
                # Save the signed file back
                filename = os.path.basename(self.file.name)
                self.file.save(filename, ContentFile(data), save=False)
                self.save()
            else:
                # For .doc or other formats, we still calculate hash but don't sign visually
                self.document_hash = hashlib.sha256(content).hexdigest()
                self.save()
            
        except Exception as e:
            # Re-raise to catch in the view
            raise Exception(f"Хатогӣ ҳангоми имзои файл: {str(e)}")

    def can_user_sign(self, user):
        from core.models import User
        if self.status in [self.Status.APPROVED, self.Status.ARCHIVED, self.Status.REJECTED]:
            return False
        
        if user.is_superuser:
            return True
            
        if self.status == self.Status.SINGLE_WINDOW:
            return user.role == User.Role.REGISTRATOR
        elif self.status == self.Status.PENDING_ENGINEER:
            return user.role == User.Role.ENGINEER
        elif self.status == self.Status.PENDING_MANAGER:
            return user.role == User.Role.MANAGER
        elif self.status == self.Status.PENDING_DEPUTY:
            return user.role == User.Role.DEPUTY
        elif self.status == self.Status.PENDING_DIRECTOR:
            return user.role == User.Role.DIRECTOR
        return False

    class Meta:
        verbose_name = _('Ҳуҷҷат')
        verbose_name_plural = _('Ҳуҷҷатҳо')
        ordering = ['-created_at']

class Signature(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='signatures', verbose_name=_('Ҳуҷҷат'))
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name=_('Имзокунанда'))
    signed_at = models.DateTimeField(auto_now_add=True, verbose_name=_('Санаи имзо'))
    is_valid = models.BooleanField(default=True, verbose_name=_('Эътибор дорад'))
    comment = models.TextField(blank=True, null=True, verbose_name=_('Шарҳ'))

    def __str__(self):
        return f"Имзои {self.user} барои {self.document}"

    class Meta:
        verbose_name = _('Имзо')
        verbose_name_plural = _('Имзоҳо')
