from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
import datetime
from django.contrib.auth.decorators import login_required
from .models import MobilePhone
from .forms import MobilePhoneForm
from django.db.models import Count
from django.http import HttpResponse
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

@login_required
def phone_list(request):
    from django.utils import timezone
    from datetime import timedelta
    from django.db import models
    
    phones = MobilePhone.objects.all().select_related('user')
    
    # Search
    search_query = request.GET.get('q', '')
    if search_query:
        phones = phones.filter(
            models.Q(device_name__icontains=search_query) | 
            models.Q(serial_number__icontains=search_query) |
            models.Q(phone_number__icontains=search_query) |
            models.Q(user__username__icontains=search_query) |
            models.Q(user__first_name__icontains=search_query) |
            models.Q(user__last_name__icontains=search_query)
        )
    
    # 1. Basic Stats
    total_count = phones.count()
    active_count = phones.filter(status=MobilePhone.Status.ACTIVE).count()
    repair_count = phones.filter(status=MobilePhone.Status.REPAIR).count()
    
    # 2. Detailed Analytics
    active_percent = int((active_count / total_count * 100)) if total_count > 0 else 0
    
    # New in repair this week
    week_ago = timezone.now() - timedelta(days=7)
    new_repair_count = phones.filter(status=MobilePhone.Status.REPAIR, updated_at__gte=week_ago).count()
    
    # Growth compared to last month (dummy logic if no previous data)
    month_ago = timezone.now() - timedelta(days=30)
    last_month_count = phones.filter(registered_at__lt=month_ago).count()
    if last_month_count > 0:
        growth = int(((total_count - last_month_count) / last_month_count) * 100)
    else:
        growth = 12 # Default dummy trend if it's the first month
    
    context = {
        'phones': phones,
        'total_count': total_count,
        'active_count': active_count,
        'repair_count': repair_count,
        'active_percent': active_percent,
        'new_repair_count': new_repair_count,
        'growth': growth,
        'search_query': search_query,
    }
    return render(request, 'registry/phone_list.html', context)


@login_required
def export_phones(request):
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = 'attachment; filename="registry_export.xlsx"'

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Registry Export"

    # Header style
    header_fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin_border = Border(
        left=Side(style='thin'), 
        right=Side(style='thin'), 
        top=Side(style='thin'), 
        bottom=Side(style='thin')
    )

    headers = [
        "№ Рақами протокол", "Санаи хулоса", "Номи ташкилот", "Номгӯи маҳсулот", 
        "Миқдор", "Ҳуҷҷатҳои асосӣ", "Истеҳсолкунанда", "Маблағ", "ЛО", 
        "Модел", "Параметрҳои ГОСТ", "БРЕНД: Самсунг", "БРЕНД: Apple", 
        "БРЕНД: Хитой", "Эзоҳ"
    ]

    for col_num, header_title in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num, value=header_title)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = alignment
        cell.border = thin_border
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_num)].width = 20

    # Data
    phones = MobilePhone.objects.all()
    for row_num, phone in enumerate(phones, 2):
        data = [
            phone.protocol_number,
            phone.conclusion_date,
            phone.company_name,
            phone.product_names,
            phone.quantity,
            phone.basis_documents,
            phone.manufacturer,
            phone.lab_fee,
            phone.lo_status,
            phone.device_model,
            phone.gost_parameters,
            phone.brand_samsung,
            phone.brand_apple,
            phone.brand_china,
            phone.notes
        ]
        for col_num, value in enumerate(data, 1):
            cell = ws.cell(row=row_num, column=col_num, value=value)
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            cell.border = thin_border

    wb.save(response)
    return response


@login_required
def phone_create(request):
    if request.method == 'POST':
        form = MobilePhoneForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('phone_list')
    else:
        form = MobilePhoneForm()
    
    return render(request, 'registry/phone_form.html', {'form': form, 'title': 'Иловаи таҷҳизот'})


@login_required
def import_phones(request):
    if request.method == 'POST' and request.FILES.get('excel_file'):
        excel_file = request.FILES['excel_file']
        
        try:
            wb = openpyxl.load_workbook(excel_file)
            ws = wb.active
            
            imported_count = 0
            
            with transaction.atomic():
                # Skip header row (start from row 2)
                for row in ws.iter_rows(min_row=2, values_only=True):
                    # Check if row is empty (based on first few columns)
                    if not row[0] and not row[1] and not row[2]:
                        continue
                        
                    # Extract data based on export expectation (15 columns)
                    # "№ Рақами протокол", "Санаи хулоса", "Номи ташкилот", "Номгӯи маҳсулот", ...
                    
                    protocol_number = str(row[0]) if row[0] is not None else None
                    
                    # Handle Date parsing
                    raw_date = row[1]
                    conclusion_date = None
                    if isinstance(raw_date, datetime.datetime):
                        conclusion_date = raw_date.date()
                    elif isinstance(raw_date, datetime.date):
                        conclusion_date = raw_date
                    
                    company_name = str(row[2]) if row[2] is not None else None
                    product_names = str(row[3]) if row[3] is not None else None
                    
                    # Quantity
                    try:
                        quantity = int(row[4]) if row[4] is not None else 1
                    except (ValueError, TypeError):
                        quantity = 1
                        
                    basis_documents = str(row[5]) if row[5] is not None else None
                    manufacturer = str(row[6]) if row[6] is not None else None
                    
                    # Lab Fee
                    try:
                        lab_fee = float(row[7]) if row[7] is not None else 0.0
                    except (ValueError, TypeError):
                        lab_fee = 0.0
                        
                    lo_status = str(row[8]) if row[8] is not None else None
                    device_model = str(row[9]) if row[9] is not None else None
                    gost_parameters = str(row[10]) if row[10] is not None else None
                    brand_samsung = str(row[11]) if row[11] is not None else None
                    brand_apple = str(row[12]) if row[12] is not None else None
                    brand_china = str(row[13]) if row[13] is not None else None
                    notes = str(row[14]) if row[14] is not None else None
                    
                    # Generate/Infer required fields for MobilePhone
                    # Device name is mandatory, we can map 'product_names' or 'device_model' to it, or combine
                    device_name = device_model if device_model else (product_names if product_names else "Unknown Device")
                    
                    # Serial number must be unique. If not in excel, generate one or try to use protocol
                    # Assuming checking uniqueness or letting it fail?
                    # Let's generate a temporary one if missing to avoid crude crashes
                    import uuid
                    serial_number = f"IMP-{uuid.uuid4().hex[:8].upper()}"
                    
                    # Create Object
                    MobilePhone.objects.create(
                        device_name=device_name[:255],
                        serial_number=serial_number, # TODO: User might want to map this from excel? Export didn't have it distinct from "product details"
                        user=request.user, # Assign to current admin/user
                        phone_number='', # Not in export/import template
                        status='ACTIVE',
                        
                        protocol_number=protocol_number,
                        conclusion_date=conclusion_date,
                        company_name=company_name,
                        product_names=product_names,
                        quantity=quantity,
                        basis_documents=basis_documents,
                        manufacturer=manufacturer,
                        lab_fee=lab_fee,
                        lo_status=lo_status,
                        device_model=device_model,
                        gost_parameters=gost_parameters,
                        brand_samsung=brand_samsung,
                        brand_apple=brand_apple,
                        brand_china=brand_china,
                        notes=notes
                    )
                    imported_count += 1
            
            messages.success(request, f'Муваффақият: {imported_count} таҷҳизот бор карда шуд.')
            return redirect('phone_list')
            
        except Exception as e:
            messages.error(request, f'Хатогӣ ҳангоми боркунӣ: {str(e)}')
            
    return render(request, 'registry/import_form.html')
