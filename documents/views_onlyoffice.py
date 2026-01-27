import json
import requests
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.urls import reverse
from .models import Document

from django.views.decorators.clickjacking import xframe_options_exempt

@login_required
@xframe_options_exempt
def editor_view(request, pk):
    print(f"DEBUG: editor_view called for document {pk}. User: {request.user}, IsAuthenticated: {request.user.is_authenticated}")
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
            "key": f"{document.uuid}_{int(document.updated_at.timestamp())}",
            "title": document.title + ext,
            "url": minio_url,
            "permissions": {
                "edit": True,
                "fillForms": True,
            }
        },
        "documentType": "cell" if ext == '.xlsx' else "word",
        "editorConfig": {
            "mode": "edit",
            "callbackUrl": f"http://web:8000{reverse('onlyoffice_callback', args=[document.pk])}",
            "lang": "ru",
            "user": {
                "id": str(request.user.id),
                "name": request.user.display_name,
                "group": request.build_absolute_uri(reverse('document_qr_image', args=[document.pk]))
            },
            "customization": {
                "forcesave": True,
            },
        },
        "height": "100%",
        "width": "100%",
    }

    context = {
        "config_json": json.dumps(config),
        "onlyoffice_url": f"{settings.ONLYOFFICE_SERVER_URL}/web-apps/apps/api/documents/api.js",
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
                    
                    # Audit Log for Editing
                    try:
                        valid_users = data.get('users', [])
                        if valid_users:
                            from core.models import User, AuditLog
                            for user_id_str in valid_users:
                                try:
                                    user = User.objects.get(pk=int(user_id_str))
                                    # Avoid duplicate logs for the same edit session if possible, 
                                    # or just log every save. For now, log every save.
                                    AuditLog.objects.create(
                                        user=user,
                                        action=AuditLog.Action.EDIT_DOC,
                                        document_title=document.title,
                                        document_id=document.id
                                    )
                                except (ValueError, User.DoesNotExist):
                                    print(f"Audit Log Error: User {user_id_str} not found.")
                    except Exception as e:
                        print(f"Audit Log Error: {e}")
                    
                    return JsonResponse({"error": 0})
                else:
                    print(f"Failed to download from OnlyOffice: {response.status_code}")
                    return JsonResponse({"error": 1})
    except Exception as e:
        print(f"Callback error: {e}")
        return JsonResponse({"error": 1})
    
    return JsonResponse({"error": 0})
import hashlib

def get_qr_token(document_uuid):
    """Generates a secure token for QR access based on document UUID and secret key."""
    return hashlib.sha1(f"{document_uuid}{settings.SECRET_KEY}".encode()).hexdigest()[:16]

@csrf_exempt
def document_qr_image(request, pk):
    """
    Generates and returns a QR code image for the document.
    Access is allowed via secure token (for OnlyOffice Server) or login.
    """
    document = get_object_or_404(Document, pk=pk)
    
    # Security: Require login OR valid token
    token = request.GET.get('token')
    if not request.user.is_authenticated and token != get_qr_token(document.uuid):
        return HttpResponse("Unauthorized", status=403)
        
    from core.utils import generate_qr_code_buffer
    from django.conf import settings as django_settings
    
    verification_domain = getattr(django_settings, 'VERIFICATION_DOMAIN', 'https://docuflow.tj')
    if document.document_hash:
        verify_url = f"{verification_domain}/verify/{document.uuid}/?h={document.document_hash[:16]}"
    else:
        verify_url = f"{verification_domain}/verify/{document.uuid}/"
    
    buffer = generate_qr_code_buffer(verify_url)
    response = HttpResponse(buffer.getvalue(), content_type="image/png")
    response["Access-Control-Allow-Origin"] = "*"
    return response

@csrf_exempt
def user_signature_image(request):
    """
    Generates and returns a personal signature stamp for the current user.
    """
    if not request.user.is_authenticated:
        return HttpResponse("Unauthorized", status=403)
        
    from core.utils import generate_signature_stamp_buffer
    
    # Use real names if available
    name = f"{request.user.first_name} {request.user.last_name}" if request.user.first_name else request.user.username
    role = request.user.get_role_display()
    
    buffer = generate_signature_stamp_buffer(name, role)
    response = HttpResponse(buffer.getvalue(), content_type="image/png")
    response["Access-Control-Allow-Origin"] = "*"
    return response

@csrf_exempt
@xframe_options_exempt
def plugin_config_view(request, pk):
    """
    Returns config.json for the OnlyOffice plugin.
    Must use relative 'url' to avoid Doubling URL issue.
    """
    if request.method == 'OPTIONS':
        response = HttpResponse()
        response["Access-Control-Allow-Origin"] = "*"
        response["Access-Control-Allow-Methods"] = "GET, OPTIONS"
        response["Access-Control-Allow-Headers"] = "*"
        return response

    icon_url = request.build_absolute_uri('/static/onlyoffice/plugins/qr_code/resources/icon.png')

    config = {
        "name": "QR Code Verification",
        "guid": "asc.{0616AE85-5DBE-4B6B-A0A9-455C4F1503AD}",
        "version": "3.1.2",
        "variations": [
            {
                "description": "Insert QR code for document authenticity verification",
                "url": "index.html", # RELATIVE to config.json path to avoid doubling
                "icons": [icon_url],
                "isViewer": False,
                "EditorsSupport": ["word"],
                "isVisual": False,
                "isModal": False,
                "isInsideMode": False,
                "initDataType": "none",
                "initData": "",
                "buttons": []
            }
        ]
    }
    response = JsonResponse(config)
    response["Access-Control-Allow-Origin"] = "*"
    # Explicitly ensure no X-Frame-Options for the config too
    response.xframe_options_exempt = True
    return response

@csrf_exempt
@xframe_options_exempt
def plugin_langs_view(request, pk):
    """Placeholder for languages to silence 404."""
    return JsonResponse({})

@csrf_exempt
@xframe_options_exempt
def plugin_index_view(request, pk):
    """
    Returns the index.html for the OnlyOffice plugin.
    Embeds QR code as Base64 PNG.
    """
    if request.method == 'OPTIONS':
        response = HttpResponse()
        response["Access-Control-Allow-Origin"] = "*"
        response["Access-Control-Allow-Methods"] = "GET, OPTIONS"
        response["Access-Control-Allow-Headers"] = "*"
        return response

    import base64
    document = get_object_or_404(Document, pk=pk)
    
    # Generate verification URL
    from django.conf import settings as django_settings
    verification_domain = getattr(django_settings, 'VERIFICATION_DOMAIN', 'https://docuflow.tj')
    if document.document_hash:
        verify_url = f"{verification_domain}/verify/{document.uuid}/?h={document.document_hash[:16]}"
    else:
        verify_url = f"{verification_domain}/verify/{document.uuid}/"
        
    # Generate QR PNG and convert to Base64
    from core.utils import generate_qr_code_buffer
    qr_buffer = generate_qr_code_buffer(verify_url)
    qr_base64 = base64.b64encode(qr_buffer.read()).decode('utf-8')
    qr_data_uri = f"data:image/png;base64,{qr_base64}"
    
    html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <script type="text/javascript" src="https://onlyoffice.github.io/sdkjs-plugins/v1/plugins.js"></script>
    <script type="text/javascript">
        (function (window, undefined) {{
            "use strict";
            window.Asc.plugin.init = function () {{
                console.log("QR Plugin: Initializing movable QR...");
                
                // Slight delay for readiness
                setTimeout(function() {{
                    window.Asc.plugin.callCommand(function () {{
                        var oDocument = Api.GetDocument();
                        var nSize = 720000; // 20mm
                        
                        var oDrawing = Api.CreateImage("{qr_data_uri}", nSize, nSize);
                        
                        // 'inline' wrapping makes it static and follows text flow (standard request)
                        oDrawing.SetWrappingStyle("inline");
                        
                        // Apply LOCKS to prevent manipulation
                        oDrawing.SetLock("noMove", true);
                        oDrawing.SetLock("noResize", true);
                        oDrawing.SetLock("noSelect", true);
                        
                        var oParagraph = Api.CreateParagraph();
                        oParagraph.AddDrawing(oDrawing);
                        oParagraph.SetJc("right"); // Align paragraph to right for nice look
                        oDocument.InsertContent([oParagraph]);
                    }}, true, false, function(res) {{
                        console.log("QR Plugin: movable QR inserted");
                    }});
                }}, 400);
                
                setTimeout(function() {{
                    window.Asc.plugin.executeCommand("close", "");
                }}, 1200);
            }};
            window.Asc.plugin.button = function(id) {{ this.executeCommand("close", ""); }};
        }})(window, undefined);
    </script>
</head>
<body style="background:transparent;"></body>
</html>"""
    response = HttpResponse(html)
    response["Access-Control-Allow-Origin"] = "*"
    response.xframe_options_exempt = True
    if "X-Frame-Options" in response:
        del response["X-Frame-Options"]
    return response
