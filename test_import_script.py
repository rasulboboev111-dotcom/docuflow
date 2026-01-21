
import os
import django
import sys

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from registry.models import MobilePhone
import openpyxl
from io import BytesIO
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory
from registry.views import import_phones
from django.contrib.auth import get_user_model
from django.contrib.messages.storage.fallback import FallbackStorage

def test_import():
    User = get_user_model()
    admin_user = User.objects.first()
    if not admin_user:
        print("No admin user found. Creating one.")
        admin_user = User.objects.create_superuser('admin', 'admin@example.com', 'password')

    # Create a mock Excel file
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Registry Export"

    # Header (Row 1) - mimicking export format
    headers = [
        "№ Рақами протокол", "Санаи хулоса", "Номи ташкилот", "Номгӯи маҳсулот", 
        "Миқдор", "Ҳуҷҷатҳои асосӣ", "Истеҳсолкунанда", "Маблағ", "ЛО", 
        "Модел", "Параметрҳои ГОСТ", "БРЕНД: Самсунг", "БРЕНД: Apple", 
        "БРЕНД: Хитой", "Эзоҳ"
    ]
    ws.append(headers)

    # Data (Row 2)
    data = [
        "IMP-PROTO-001", "2024-01-20", "Import Corp", "Imported Phone", 
        5, "Invoice #999", "China FC", 1200.50, "Paid", 
        "Model X", "ISO 9001", "-", "iPhone 15", "-", "Imported via Script"
    ]
    ws.append(data)

    # Save to BytesIO
    excel_file = BytesIO()
    wb.save(excel_file)
    excel_file.seek(0)
    
    # Create File Object
    file_obj = SimpleUploadedFile("test_import.xlsx", excel_file.read(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    
    # Create Request
    factory = RequestFactory()
    request = factory.post('/registry/phones/import/', {'excel_file': file_obj})
    request.user = admin_user
    
    # Add messages support
    setattr(request, 'session', 'session')
    messages = FallbackStorage(request)
    setattr(request, '_messages', messages)
    
    # Execute View
    print("Executing import view...")
    response = import_phones(request)
    print(f"Response status code: {response.status_code}")
    
    # Verify creation
    last_phone = MobilePhone.objects.filter(protocol_number="IMP-PROTO-001").first()
    if last_phone:
        print(f"SUCCESS: Found imported phone: {last_phone.device_name} (ID: {last_phone.id})")
        print(f"  Company: {last_phone.company_name}")
        print(f"  Quantity: {last_phone.quantity}")
        print(f"  Fee: {last_phone.lab_fee}")
    else:
        print("FAILURE: Imported phone not found.")

if __name__ == "__main__":
    test_import()
