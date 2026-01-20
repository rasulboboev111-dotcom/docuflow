from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _

class Document(models.Model):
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
    file = models.FileField(upload_to='documents/%Y/%m/%d/', verbose_name=_('Файл'))
    
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='created_documents', verbose_name=_('Созанда'))
    current_handler = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='pending_documents', verbose_name=_('Масъули ҷорӣ'))
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('Санаи сохт'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('Санаи тағйир'))

    def __str__(self):
        return self.title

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
