from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _

class MobilePhone(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', _('Фаол')
        REPAIR = 'REPAIR', _('Дар таъмир')
        INACTIVE = 'INACTIVE', _('Ғайрифаол')

    device_name = models.CharField(max_length=255, null=True, blank=True, verbose_name=_('Таҷҳизот'))
    serial_number = models.CharField(max_length=100, unique=True, null=True, blank=True, verbose_name=_('Рақами сериявӣ'))
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='phones', verbose_name=_('Корбар'))
    phone_number = models.CharField(max_length=20, null=True, blank=True, verbose_name=_('Рақами телефон'))
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE, verbose_name=_('Ҳолат'))
    
    # New Fields from Spreadsheet Image
    protocol_number = models.CharField(max_length=100, blank=True, null=True, verbose_name=_('№ Рақами протокол'))
    conclusion_date = models.DateField(blank=True, null=True, verbose_name=_('Санаи хулоса'))
    company_name = models.CharField(max_length=255, blank=True, null=True, verbose_name=_('Номи ташкилот'))
    product_names = models.TextField(blank=True, null=True, verbose_name=_('Номгӯи маҳсулот'))
    quantity = models.IntegerField(default=1, verbose_name=_('Миқдор'))
    basis_documents = models.TextField(blank=True, null=True, verbose_name=_('Ҳуҷҷатҳои асосӣ'))
    manufacturer = models.CharField(max_length=255, blank=True, null=True, verbose_name=_('Истеҳсолкунанда'))
    lab_fee = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True, verbose_name=_('Маблағ'))
    lo_status = models.CharField(max_length=100, blank=True, null=True, verbose_name=_('ЛО'))
    device_model = models.CharField(max_length=255, blank=True, null=True, verbose_name=_('Модел'))
    gost_parameters = models.TextField(blank=True, null=True, verbose_name=_('Параметрҳои ГОСТ'))
    brand_samsung = models.CharField(max_length=100, blank=True, null=True, verbose_name=_('БРЕНД: Самсунг'))
    brand_apple = models.CharField(max_length=100, blank=True, null=True, verbose_name=_('БРЕНД: Apple'))
    brand_china = models.CharField(max_length=100, blank=True, null=True, verbose_name=_('БРЕНД: Хитой'))
    notes = models.TextField(blank=True, null=True, verbose_name=_('Эзоҳ'))

    registered_at = models.DateTimeField(auto_now_add=True, verbose_name=_('Санаи бақайдгирӣ'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('Санаи навсозӣ'))

    def __str__(self):
        return f"{self.device_name} ({self.serial_number})"

    class Meta:
        verbose_name = _('Телефони мобилӣ')
        verbose_name_plural = _('Феҳристи телефонҳо')
