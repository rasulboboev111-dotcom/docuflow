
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

    # Header (Row 1) - Shuffled order to test robustness
    # Original: "№ Рақами протокол", "Санаи хулоса", "Номи ташкилот" ...
    # New Test Order: "Номи ташкилот", "№ Рақами протокол", "Миқдор" ...
    
    headers = [
        "Номи ташкилот", "№ Рақами протокол", "Миқдор", "Номгӯи маҳсулот", 
        "Санаи хулоса", "Ҳуҷҷатҳои асосӣ", "Истеҳсолкунанда", "Маблағ", "ЛО", 
        "Модел", "Параметрҳои ГОСТ", "БРЕНД: Самсунг", "БРЕНД: Apple", 
        "БРЕНД: Хитой", "Эзоҳ"
    ]
    ws.append(headers)

    # Data (Row 2) must match the shuffled header order
    # Org, Protocol, Qty, Product, Date...
    data = [
        "Shuffled Corp", "IMP-SHUFFLE-999", 50, "Shuffled Device", 
        "2024-05-20", "Basis Doc 123", "Germany", 5000.00, "Unpaid", 
        "Model Z", "ISO 9002", "-", "-", "Huawei", "Imported via Shuffled Script"
    ]
    ws.append(data)

    # Save to BytesIO
    excel_file = BytesIO()
    wb.save(excel_file)
    excel_file.seek(0)
    
    # Create File Object
    file_obj = SimpleUploadedFile("test_import_shuffled.xlsx", excel_file.read(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    
    # Create Request
    factory = RequestFactory()
    request = factory.post('/registry/phones/import/', {'excel_file': file_obj})
    request.user = admin_user
    
    # Add messages support
    setattr(request, 'session', 'session')
    messages = FallbackStorage(request)
    setattr(request, '_messages', messages)
    
    # Execute View
    print("Executing import view with SHUFFLED columns...")
    response = import_phones(request)
    print(f"Response status code: {response.status_code}")
    
    # Verify creation
    last_phone = MobilePhone.objects.filter(protocol_number="IMP-SHUFFLE-999").first()
    if last_phone:
        print(f"SUCCESS: Found imported phone: {last_phone.device_name} (ID: {last_phone.id})")
        print(f"  Company: {last_phone.company_name} (Expected: Shuffled Corp)")
        print(f"  Quantity: {last_phone.quantity} (Expected: 50)")
        
        # Test Deletion
        print(f"Testing deletion for ID: {last_phone.id}...")
        from registry.views import phone_delete
        
        # Create Delete Request
        req_factory = RequestFactory()
        del_request = req_factory.post(f'/registry/phones/{last_phone.id}/delete/')
        del_request.user = admin_user
        
        # Add messages support
        setattr(del_request, 'session', 'session')
        setattr(del_request, '_messages', FallbackStorage(del_request))
        
        # Execute Delete
        del_response = phone_delete(del_request, pk=last_phone.id)
        print(f"Delete response code: {del_response.status_code}")
        
        # Verify Deletion
        if not MobilePhone.objects.filter(pk=last_phone.id).exists():
            print("SUCCESS: Phone deleted successfully.")
        else:
            print("FAILURE: Phone still exists after delete.")
    else:
        print("FAILURE: Imported phone not found.")

if __name__ == "__main__":
    test_import()
