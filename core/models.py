from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', _('Администратор')
        DIRECTOR = 'DIRECTOR', _('Директор')
        DEPUTY = 'DEPUTY', _('Муовини директор')
        MANAGER = 'MANAGER', _('Мудири лаборатория')
        ENGINEER = 'ENGINEER', _('Муҳандиси лаборатория')
        REGISTRATOR = 'REGISTRATOR', _('Равзанаи ягона')

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.ENGINEER,
        verbose_name=_('Нақш')
    )
    
    # Granular Permissions
    can_upload = models.BooleanField(default=False, verbose_name=_('Ҳуқуқи боргузорӣ'))
    can_view_all = models.BooleanField(default=False, verbose_name=_('Дидани ҳама ҳуҷҷатҳо'))
    can_delete = models.BooleanField(default=False, verbose_name=_('Ҳуқуқи нест кардан'))
    can_view_registry = models.BooleanField(default=False, verbose_name=_('Дидани рӯйхати таҷҳизот'))
    can_view_audit = models.BooleanField(default=False, verbose_name=_('Дидани аудит'))

    phone_number = models.CharField(max_length=20, blank=True, null=True, verbose_name=_('Рақами телефон'))
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True, verbose_name=_('Аватар'))

    @property
    def display_name(self):
        return self.get_full_name() or self.username

    def __str__(self):
        return f"{self.display_name} ({self.get_role_display()})"

    class Meta:
        verbose_name = _('Корбар')
        verbose_name_plural = _('Корбарон')

class AuditLog(models.Model):
    class Action(models.TextChoices):
        LOGIN = 'LOGIN', _('Воридшавӣ')
        ADD_DOC = 'ADD_DOC', _('Иловаи ҳуҷҷат')
        SIGN_DOC = 'SIGN_DOC', _('Имзои ҳуҷҷат')
        EDIT_DOC = 'EDIT_DOC', _('Таҳрири ҳуҷҷат')

    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name=_('Корбар'))
    action = models.CharField(max_length=20, choices=Action.choices, verbose_name=_('Амал'))
    document_title = models.CharField(max_length=255, blank=True, null=True, verbose_name=_('Номи ҳуҷҷат'))
    document_id = models.IntegerField(blank=True, null=True, verbose_name=_('ID-и ҳуҷҷат'))
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name=_('Вақт'))

    class Meta:
        verbose_name = _('Сабти аудит')
        verbose_name_plural = _('Сабтҳои аудит')
        ordering = ['-timestamp']

    @property
    def user_display(self):
        if self.user:
            return self.user.display_name
        return "System"

    @property
    def user_role(self):
        if self.user:
            return self.user.get_role_display()
        return ""

    def __str__(self):
        return f"{self.user} - {self.get_action_display()} - {self.timestamp}"
