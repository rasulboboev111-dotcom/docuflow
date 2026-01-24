import json
import requests
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.urls import reverse
from .models import Document

from django.views.decorators.clickjacking import xframe_options_exempt

@xframe_options_exempt
def editor_view(request, pk):
    document = get_object_or_404(Document, pk=pk)
    
    # Check if file format is supported
    ext = document.file_extension.lower()
    if ext not in ['.docx', '.xlsx', '.pdf']:
        return HttpResponse("Формат файла не поддерживается для редактирования.", status=400)

    # Valid Docker internal URL for MinIO
    # Assuming bucket name is 'media' and service is 'minio' on port 9000
    minio_url = f"http://minio:9000/media/{document.file.name}"

    # Configuration for OnlyOffice Document Editor
    # Documentation: https://api.onlyoffice.com/editors/config/
    config = {
        "document": {
            "fileType": ext.replace('.', ''),
            "key": str(document.uuid), # Unique identifier for document version
            "title": document.title + ext,
            "url": minio_url,
        },
        "documentType": "word" if ext == '.docx' else "cell" if ext == '.xlsx' else "pdf",
        "editorConfig": {
            "callbackUrl": f"http://web:8000{reverse('onlyoffice_callback', args=[document.pk])}",
            "lang": "tg",
            "user": {
                "id": str(request.user.id),
                "name": request.user.display_name
            },
            "customization": {
                "forcesave": True,
            }
        },
        "height": "100%",
        "width": "100%",
    }

    context = {
        "config_json": json.dumps(config),
        "onlyoffice_url": "http://localhost:8080/web-apps/apps/api/documents/api.js",
        "document": document
    }
    
    return render(request, 'documents/edit_document.html', context)

@csrf_exempt
def callback_view(request, pk):
    """
    OnlyOffice Document Server callback.
    """
    if request.method != 'POST':
        return HttpResponse(status=405)

    try:
        data = json.loads(request.body)
        status = data.get('status')

        # Status 2: Document is ready for saving
        # Status 6: Being edited but Force Save requested
        if status in [2, 6]:
            document = get_object_or_404(Document, pk=pk)
            download_url = data.get('url')
            if download_url:
                # The callback comes from OnlyOffice, so download_url might be internal minio URL
                # or whatever OnlyOffice sees. We need to fetch it.
                # OnlyOffice is inside Docker, we are (web) inside Docker.
                
                # If OnlyOffice sends back a URL, it's usually the one we gave it (minio:9000) 
                # OR a special internal link.
                # We can just try to requests.get(download_url)
                
                # However, if OnlyOffice modified it, it provides a NEW url.
                # OnlyOffice (configured to use port 80 internally) might return a URL with 'localhost:8080' 
                # if it thinks that's its public address, OR it might return what we gave it.
                # The log shows it returns 'http://localhost:8080/cache/...'.
                # We need to rewrite this to 'http://onlyoffice/cache/...' so the 'web' container can reach it.
                
                internal_download_url = download_url.replace('localhost:8080', 'onlyoffice').replace('127.0.0.1:8080', 'onlyoffice')
                
                response = requests.get(internal_download_url)
                if response.status_code == 200:
                    from django.core.files.base import ContentFile
                    import os
                    
                    filename = os.path.basename(document.file.name)
                    # Use 'save=True' to update the model
                    document.file.save(filename, ContentFile(response.content), save=True)
                    
                    return JsonResponse({"error": 0})
                else:
                    print(f"Failed to download from OnlyOffice: {response.status_code}")
                    return JsonResponse({"error": 1})
    except Exception as e:
        print(f"Callback error: {e}")
        return JsonResponse({"error": 1})
    
    return JsonResponse({"error": 0})
