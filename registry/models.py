from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _

class MobilePhone(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', _('Фаол')
        REPAIR = 'REPAIR', _('Дар таъмир')
        INACTIVE = 'INACTIVE', _('Ғайрифаол')

    device_name = models.CharField(max_length=255, verbose_name=_('Таҷҳизот'))
    serial_number = models.CharField(max_length=100, unique=True, verbose_name=_('Рақами сериявӣ'))
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='phones', verbose_name=_('Корбар'))
    phone_number = models.CharField(max_length=20, verbose_name=_('Рақами телефон'))
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE, verbose_name=_('Ҳолат'))
    
    registered_at = models.DateTimeField(auto_now_add=True, verbose_name=_('Санаи бақайдгирӣ'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('Санаи навсозӣ'))

    def __str__(self):
        return f"{self.device_name} ({self.serial_number})"

    class Meta:
        verbose_name = _('Телефони мобилӣ')
        verbose_name_plural = _('Феҳристи телефонҳо')
