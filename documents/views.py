from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponseForbidden
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.db import models
from .models import Document, Signature, DocumentRegistry, DocumentTemplate
from .forms import DocumentCreateForm
from django.utils import timezone
from django.contrib import messages
from core.models import User, AuditLog
from django.conf import settings
import mammoth
import os
import io
from django.core.files.base import ContentFile

def verify_document(request, uuid):
    """
    Public verification page for document authenticity.
    Shows document details, signature chain, and validates integrity if hash provided.
    """
    doc = get_object_or_404(Document.objects.select_related('creator', 'registry'), uuid=uuid)
    signatures = doc.signatures.select_related('user').all().order_by('signed_at')
    
    # Check if hash parameter provided for integrity verification
    url_hash = request.GET.get('h', '')
    hash_valid = None
    if url_hash and doc.document_hash:
        # Compare first 16 chars of hash (as embedded in QR)
        hash_valid = doc.document_hash.startswith(url_hash)
    
    # Determine document authenticity status
    is_approved = doc.status in [Document.Status.APPROVED, Document.Status.ARCHIVED]
    is_rejected = doc.status == Document.Status.REJECTED
    is_pending = not is_approved and not is_rejected
    
    return render(request, 'documents/verify_result.html', {
        'doc': doc,
        'signatures': signatures,
        'is_approved': is_approved,
        'is_rejected': is_rejected,
        'is_pending': is_pending,
        'hash_valid': hash_valid,
        'url_hash': url_hash,
        'doc_hash_short': doc.document_hash[:16] if doc.document_hash else None,
    })


@login_required
def archive_list(request):
    documents = Document.objects.select_related('creator', 'registry', 'current_handler').filter(
        models.Q(status=Document.Status.ARCHIVED) | models.Q(status=Document.Status.APPROVED)
    )
    
    # Type Filter
    doc_type = request.GET.get('type')
    if doc_type:
        documents = documents.filter(doc_type=doc_type)

    # Search
    search_query = request.GET.get('q', '')
    if search_query:
        documents = documents.filter(
            models.Q(title__icontains=search_query) | 
            models.Q(sender__icontains=search_query)
        )
    
    stats = {
        'total': Document.objects.count(),
        'total_incoming': Document.objects.filter(doc_type=Document.DocType.INCOMING).count(),
        'pending': Document.objects.exclude(status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED, Document.Status.REJECTED]).count(),
        'approved': Document.objects.filter(status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED]).count(),
        'rejected': Document.objects.filter(status=Document.Status.REJECTED).count(),
    }
    
    # Pagination
    from django.core.paginator import Paginator
    per_page = request.GET.get('per_page', 20)
    paginator = Paginator(documents, per_page)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'documents/archive_list.html', {
        'documents': page_obj,
        'page_obj': page_obj,
        'total_count': documents.count(),
        'stats': stats,
        'search_query': search_query,
    })

@login_required
def create_document(request):
    # Permission check: ADMIN, Registrator or users with can_upload=True
    if not (request.user.role in [User.Role.ADMIN, User.Role.REGISTRATOR, User.Role.ENGINEER, User.Role.MANAGER] or request.user.can_upload or request.user.is_superuser):
        messages.error(request, 'Шумо ҳуқуқи ворид кардани ҳуҷҷатҳоро надоред.')
        return redirect('document_list')
        
    if request.method == 'POST':
        form = DocumentCreateForm(request.POST, request.FILES)
        is_new_empty = request.POST.get('is_new_empty') == 'true'
        
        if form.is_valid():
            doc = form.save(commit=False)
            
            # Universal fallback for hidden fields
            if not doc.registry:
                doc.registry = DocumentRegistry.objects.first()
            if not doc.priority or doc.priority == '':
                doc.priority = Document.Priority.NORMAL
            if not doc.description:
                doc.description = "Ҳуҷҷати нав"
            
            # Auto-fill Title from Filename if missing
            if not doc.title and request.FILES.get('file'):
                import os
                doc.title = os.path.splitext(request.FILES['file'].name)[0]
            elif not doc.title:
                doc.title = "Ҳуҷҷати нав"
                
            # Fast Create / Blank Doc Logic
            if is_new_empty:
                if not doc.doc_type or doc.doc_type == '':
                    doc.doc_type = Document.DocType.INTERNAL
            
            doc.creator = request.user
            doc.status = Document.Status.SINGLE_WINDOW
            
            # Handle Template/File/Generation
            template = form.cleaned_data.get('template')
            if template and not request.FILES.get('file'):
                doc.file.save(os.path.basename(template.file.name), ContentFile(template.file.read()), save=False)
            elif not request.FILES.get('file'):
                # CREATE FROM SCRATCH
                from .services import DocumentGenerator
                content_file, filename = DocumentGenerator.generate_default_docx(
                    title=doc.title,
                    description=doc.description
                )
                doc.file.save(filename, content_file, save=False)
            
            doc.save()
            
            # Audit Log
            if not (request.user.is_superuser or request.user.role == User.Role.ADMIN):
                AuditLog.objects.create(user=request.user, action=AuditLog.Action.ADD_DOC, document_title=doc.title, document_id=doc.id)
            
            messages.success(request, 'Ҳуҷҷат бо муваффақият сохта шуд.')
            
            # Redirect to Editor
            action = request.POST.get('action', 'save')
            if action == 'edit' or is_new_empty or (doc.file and doc.file_extension.lower() == '.docx'):
                return redirect('onlyoffice_editor', pk=doc.pk)
            
            return redirect('document_detail', pk=doc.pk)
        else:
            messages.error(request, "Лутфан хатогиҳоро ислоҳ кунед.")
    else:
        form = DocumentCreateForm()
        
    return render(request, 'documents/create_document.html', {
        'form': form,
        'registries': DocumentRegistry.objects.all(),
        'templates': DocumentTemplate.objects.all(),
        'new_empty': request.GET.get('new_empty') == 'true'
    })

@login_required
def document_list(request):
    doc_type = request.GET.get('type', 'INCOMING')
    search_query = request.GET.get('q', '')
    date_filter = request.GET.get('date', 'all')
    
    # 1. Base query by Type/Status
    if doc_type == 'REJECTED':
        documents = Document.objects.filter(status=Document.Status.REJECTED)
    else:
        # Exclude Approved and Archived docs from main tabs (Incoming, Outgoing, etc.)
        # They will only be visible in the "Archive" section.
        documents = Document.objects.select_related('creator', 'registry', 'current_handler').filter(doc_type=doc_type).exclude(
            status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED]
        )

    # [NEW] Visibility Rules: Admin/Superuser or can_view_all sees everything
    if not (request.user.is_superuser or request.user.role == User.Role.ADMIN or request.user.can_view_all):
        user = request.user
        role_filter = models.Q()
        
        if user.role == User.Role.REGISTRATOR:
            # Registrator only sees their initial stage
            role_filter = models.Q(status=Document.Status.SINGLE_WINDOW)
        elif user.role == User.Role.ENGINEER:
            role_filter = models.Q(status=Document.Status.PENDING_ENGINEER)
        elif user.role == User.Role.MANAGER:
            role_filter = models.Q(status=Document.Status.PENDING_MANAGER)
        elif user.role == User.Role.DEPUTY:
            role_filter = models.Q(status=Document.Status.PENDING_DEPUTY)
        elif user.role == User.Role.DIRECTOR:
            # Director only sees their stage
            role_filter = models.Q(status=Document.Status.PENDING_DIRECTOR)
            
        # Limit documents to current stage only
        documents = documents.filter(role_filter).distinct()

    # 2. Search filter
    if search_query:
        documents = documents.filter(
            models.Q(title__icontains=search_query) | 
            models.Q(sender__icontains=search_query)
        )
        
    # 3. Date filter
    from django.utils import timezone
    from datetime import timedelta
    now = timezone.now()
    
    if date_filter == 'today':
        documents = documents.filter(created_at__date=now.date())
    elif date_filter == 'week':
        start_date = now - timedelta(days=7)
        documents = documents.filter(created_at__gte=start_date)
    elif date_filter == 'month':
        start_date = now - timedelta(days=30)
        documents = documents.filter(created_at__gte=start_date)
    
    # Stats for the bottom cards
    stats = {
        'total': Document.objects.count(),
        'total_incoming': Document.objects.filter(doc_type=Document.DocType.INCOMING).count(),
        'pending': Document.objects.exclude(status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED, Document.Status.REJECTED]).count(),
        'approved': Document.objects.filter(status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED]).count(),
        'rejected': Document.objects.filter(status=Document.Status.REJECTED).count(),
    }
    
    # Pagination
    from django.core.paginator import Paginator
    per_page = request.GET.get('per_page', 20)
    paginator = Paginator(documents, per_page)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'documents': page_obj,
        'page_obj': page_obj,
        'total_count': documents.count(),
        'current_type': doc_type,
        'current_date': date_filter,
        'search_query': search_query,
        'stats': stats,
    }
    return render(request, 'documents/document_list.html', context)

@login_required
def document_detail(request, pk):
    doc = get_object_or_404(Document.objects.select_related('creator', 'registry', 'current_handler'), pk=pk)
    
    # [NEW] Visibility Check for Detail View (Sequential)
    if not (request.user.is_superuser or request.user.role == User.Role.ADMIN or request.user.can_view_all):
        has_access = False
        user = request.user
        
        # Check if current status matches user role
        if user.role == User.Role.REGISTRATOR and doc.status == Document.Status.SINGLE_WINDOW:
            has_access = True
        elif user.role == User.Role.ENGINEER and doc.status == Document.Status.PENDING_ENGINEER:
            has_access = True
        elif user.role == User.Role.MANAGER and doc.status == Document.Status.PENDING_MANAGER:
            has_access = True
        elif user.role == User.Role.DEPUTY and doc.status == Document.Status.PENDING_DEPUTY:
            has_access = True
        elif user.role == User.Role.DIRECTOR and doc.status == Document.Status.PENDING_DIRECTOR:
            has_access = True
            
        if not has_access:
            return HttpResponseForbidden("Шумо ҳуқуқи дидани ин ҳуҷҷатро дар ин марҳила надоред.")

    signatures = doc.signatures.select_related('user').all()
    can_sign = doc.can_user_sign(request.user)
    
    docx_html = None
    if ('.doc' in doc.file_extension or '.docx' in doc.file_extension) and doc.file:
        try:
            with doc.file.open('rb') as f:
                res = mammoth.convert_to_html(f)
                docx_html = res.value
        except Exception as e:
            # If doc is binary, mammoth will fail. We handle it in the template.
            docx_html = None

            
    return render(request, 'documents/document_detail.html', {
        'doc': doc, 
        'signatures': signatures,
        'can_sign': can_sign,
        'docx_html': docx_html,
        'preview_url': doc.get_preview_url()
    })

@login_required
def document_preview(request, pk):
    doc = get_object_or_404(Document, pk=pk)
    
    docx_html = None
    if ('.doc' in doc.file_extension or '.docx' in doc.file_extension) and doc.file:
        try:
            with doc.file.open('rb') as f:
                res = mammoth.convert_to_html(f)
                docx_html = res.value
        except Exception as e:
            docx_html = None

    return render(request, 'documents/document_full_preview.html', {
        'doc': doc,
        'docx_html': docx_html,
        'preview_url': doc.get_preview_url()
    })

@login_required
def sign_document(request, pk):
    doc = get_object_or_404(Document, pk=pk)
    from core.models import User
    
    if request.method == 'POST':
        if not doc.can_user_sign(request.user):
            messages.error(request, 'Шумо ҳуқуқи тасдиқни дар ин марҳила надоред.')
            return redirect('document_detail', pk=pk)

        # REDIRECT ALL SIGNING ROLES to drag-and-drop page (Visual Signature)
        # This includes Engineer, Manager, Deputy, and Director
        signing_roles = [User.Role.ENGINEER, User.Role.MANAGER, User.Role.DEPUTY, User.Role.DIRECTOR]
        if request.user.role in signing_roles:
            return redirect('document_sign_drag', pk=pk)

        # Registrator just records a text signature
        Signature.objects.create(
            document=doc,
            user=request.user,
            comment=request.POST.get('comment', '')
        )
        
        # New 5-stage workflow based on Image 7
        if doc.status == Document.Status.SINGLE_WINDOW:
            doc.status = Document.Status.PENDING_ENGINEER
        elif doc.status == Document.Status.PENDING_ENGINEER:
            doc.status = Document.Status.PENDING_MANAGER
        elif doc.status == Document.Status.PENDING_MANAGER:
            doc.status = Document.Status.PENDING_DEPUTY
        elif doc.status == Document.Status.PENDING_DEPUTY:
            doc.status = Document.Status.PENDING_DIRECTOR
        elif doc.status == Document.Status.PENDING_DIRECTOR:
            doc.status = Document.Status.ARCHIVED
            
        doc.save()
        
        # Log action
        if not (request.user.is_superuser or request.user.role == User.Role.ADMIN):
            AuditLog.objects.create(
                user=request.user,
                action=AuditLog.Action.SIGN_DOC,
                document_title=doc.title,
                document_id=doc.id
            )
        
        if doc.status == Document.Status.APPROVED:
            messages.success(request, 'Ҳуҷҷат тасдиқ шуд.')
            return redirect('document_list')
        else:
            messages.success(request, 'Ҳуҷҷат ба марҳилаи навбатии тасдиқ фиристода шуд.')
            return redirect('document_list')
        
    return redirect('document_list')

@login_required
def document_sign_view(request, pk):
    """View for users to drag-and-drop their signature image (QR or Stamp)."""
    from core.utils import get_pdf_page_count, onlyoffice_convert
    import requests
    import io
    
    doc = get_object_or_404(Document, pk=pk)
    
    # Permission check: All professional roles can sign visually
    signing_roles = [User.Role.ENGINEER, User.Role.MANAGER, User.Role.DEPUTY, User.Role.DIRECTOR]
    if request.user.role not in signing_roles and not request.user.is_superuser:
        messages.error(request, 'Шумо ҳуқуқи тасдиқи визуалӣ надоред.')
        return redirect('document_detail', pk=pk)
    
    # Calculate Page Count
    total_pages = 1
    ext = doc.file_extension.lower()
    try:
        if ext == '.pdf':
            with doc.file.open('rb') as f:
                total_pages = get_pdf_page_count(io.BytesIO(f.read()))
        elif ext in ['.docx', '.doc', '.xlsx']:
            bucket = getattr(settings, 'MINIO_STORAGE_MEDIA_BUCKET_NAME', 'media')
            minio_internal_url = f"http://minio:9000/{bucket}/{doc.file.name}"
            pdf_url = onlyoffice_convert(minio_internal_url, ext)
            if pdf_url:
                resp = requests.get(pdf_url)
                if resp.status_code == 200:
                    total_pages = get_pdf_page_count(io.BytesIO(resp.content))
    except Exception as e:
        print(f"DEBUG PAGE COUNT ERROR: {e}")

    # Determine signature image URL
    if request.user.role == User.Role.DIRECTOR:
        signature_image_url = reverse('document_qr_image', args=[doc.pk])
    else:
        signature_image_url = reverse('user_signature_image')

    return render(request, 'documents/sign_document.html', {
        'doc': doc,
        'total_pages': total_pages,
        'signature_image_url': signature_image_url,
    })

@login_required
def document_page_preview(request, pk):
    """Returns an image of a specific page of the document."""
    from django.http import HttpResponse
    from core.utils import get_pdf_page_image, onlyoffice_convert
    import requests
    import io
    
    page_index = int(request.GET.get('page', 0))
    doc = get_object_or_404(Document, pk=pk)
    if not doc.file:
        return HttpResponse("Файл не ёфт нашуд", status=404)
        
    ext = doc.file_extension.lower()
    
    try:
        if ext == '.pdf':
            # READ FILE DIRECTLY
            with doc.file.open('rb') as f:
                content = f.read()
                if not content:
                    print(f"DEBUG: PDF {doc.pk} content is EMPTY")
                    return HttpResponse("Файл холӣ аст", status=404)
                
                img_buf = get_pdf_page_image(io.BytesIO(content), page_index=page_index)
                if img_buf:
                    return HttpResponse(img_buf.read(), content_type="image/png")
        
        elif ext in ['.docx', '.doc', '.xlsx']:
            # Use OnlyOffice to convert to PDF first
            # Construct internal MinIO URL using the bucket name from settings
            bucket = getattr(settings, 'MINIO_STORAGE_MEDIA_BUCKET_NAME', 'media')
            minio_internal_url = f"http://minio:9000/{bucket}/{doc.file.name}"
            pdf_url = onlyoffice_convert(minio_internal_url, ext)
            if pdf_url:
                resp = requests.get(pdf_url)
                if resp.status_code == 200:
                    img_buf = get_pdf_page_image(io.BytesIO(resp.content), page_index=page_index)
                    if img_buf:
                        return HttpResponse(img_buf.read(), content_type="image/png")
    except Exception as e:
        print(f"DEBUG PREVIEW ERROR: {e}")
    
    return HttpResponse("Дарёфти пешнамоиш имконнопазир аст", status=404)

@login_required
def document_file_proxy(request, pk):
    """Proxy view to serve MinIO files to the browser with correct mimetypes."""
    import mimetypes
    from django.http import HttpResponse
    
    doc = get_object_or_404(Document, pk=pk)
    if not doc.file:
        return HttpResponse(status=404)
        
    ext = doc.file_extension.lower()
    content_type, _ = mimetypes.guess_type(doc.file.name)
    if not content_type:
        content_type = 'application/octet-stream'
        
    with doc.file.open('rb') as f:
        response = HttpResponse(f.read(), content_type=content_type)
        # Suggest filename for download
        filename = os.path.basename(doc.file.name)
        response['Content-Disposition'] = f'inline; filename="{filename}"'
        return response

@csrf_exempt
@login_required
def document_finalize_api(request, pk):
    """API to burn Signature Image (QR or Stamp) into document and advance its status."""
    import json
    from django.http import JsonResponse
    from core.utils import insert_qr_pdf, insert_qr_docx, generate_qr_code_buffer, generate_signature_stamp_buffer
    from django.core.files.base import ContentFile
    
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
        
    doc = get_object_or_404(Document, pk=pk)
    signing_roles = [User.Role.ENGINEER, User.Role.MANAGER, User.Role.DEPUTY, User.Role.DIRECTOR]
    if request.user.role not in signing_roles and not request.user.is_superuser:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
        
    print(f"DEBUG: Finalizing/Signing document {doc.pk} by {request.user}")
    try:
        data = json.loads(request.body)
        x = float(data.get('x', 0))
        y = float(data.get('y', 0))
        w = float(data.get('w', 60))
        h = float(data.get('h', 60))
        canvas_w = float(data.get('canvas_w', 595))
        canvas_h = float(data.get('canvas_h', 842))
        page_index = int(data.get('page_index', 0))
        
        # 1. Prepare the Signature Image Buffer
        if request.user.role == User.Role.DIRECTOR:
            # Director uses QR
            verification_domain = getattr(settings, 'VERIFICATION_DOMAIN', 'https://docuflow.tj')
            verify_url = f"{verification_domain}/verify/{doc.uuid}/"
            if doc.document_hash:
                verify_url += f"?h={doc.document_hash[:16]}"
            image_buffer = generate_qr_code_buffer(verify_url)
            log_msg = 'Тасдиқ ва финализатсия (QR ҷойгир карда шуд)'
        else:
            # Others use Personal Stamp
            name = f"{request.user.first_name} {request.user.last_name}" if request.user.first_name else request.user.username
            role = request.user.get_role_display()
            image_buffer = generate_signature_stamp_buffer(name, role)
            log_msg = f'Имзои визуалӣ гузошта шуд ({role})'

        ext = doc.file_extension.lower()
        
        # 2. Read file content into memory
        with doc.file.open('rb') as f:
            content = f.read()
        
        if not content:
            return JsonResponse({'error': 'File is empty'}, status=400)
            
        # 3. Process image insertion
        if ext == '.pdf':
            output = insert_qr_pdf(io.BytesIO(content), image_buffer, x, y, w, h, canvas_w, canvas_h, page_index=page_index)
        elif ext in ['.docx', '.doc']:
            output = insert_qr_docx(io.BytesIO(content), image_buffer, x, y, w, h, canvas_w, canvas_h, page_index=page_index)
        else:
            return JsonResponse({'error': f'Unsupported format: {ext}'}, status=400)
            
        # 4. Advanced Workflow Logic
        # Update status BEFORE saving the file so document_upload_to knows it's an archive file
        if doc.status == Document.Status.PENDING_DIRECTOR:
            doc.status = Document.Status.ARCHIVED
        elif doc.status == Document.Status.PENDING_ENGINEER:
            doc.status = Document.Status.PENDING_MANAGER
        elif doc.status == Document.Status.PENDING_MANAGER:
            doc.status = Document.Status.PENDING_DEPUTY
        elif doc.status == Document.Status.PENDING_DEPUTY:
            doc.status = Document.Status.PENDING_DIRECTOR
            
        # 5. Save final version
        new_data = output.read()
        filename = os.path.basename(doc.file.name)
        # Using save(save=False) then doc.save() as before
        doc.file.save(filename, ContentFile(new_data), save=False)
        doc.save()
        
        # 6. Record signature and audit log
        Signature.objects.create(
            document=doc,
            user=request.user,
            comment=log_msg
        )
        
        AuditLog.objects.create(
            user=request.user,
            action=AuditLog.Action.SIGN_DOC,
            document_title=doc.title,
            document_id=doc.id
        )
        
        return JsonResponse({'status': 'success', 'redirect_url': reverse('document_list')})
    except Exception as e:
        print(f"DEBUG FINALIZATION CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        import traceback
        tb = traceback.format_exc()
        print(f"DEBUG FINALIZATION CRITICAL ERROR: {e}")
        print(tb)
        return JsonResponse({'error': str(e), 'traceback': tb}, status=500)

@login_required
def reject_document(request, pk):
    doc = get_object_or_404(Document, pk=pk)
    
    if request.method == 'POST':
        if not doc.can_user_sign(request.user):
            messages.error(request, 'Шумо ҳуқуқи рад карданро дар ин марҳила надоред.')
            return redirect('document_detail', pk=pk)

        doc.status = Document.Status.REJECTED
        doc.save()
        
        Signature.objects.create(
            document=doc,
            user=request.user,
            comment=request.POST.get('comment', '') + ' (РАД ШУДААСТ)'
        )
        
        messages.error(request, 'Ҳуҷҷат рад карда шуд.')
        
    return redirect('document_list')

@login_required
def delete_document(request, pk):
    from django.urls import reverse
    from .models import Document
    
    # Try to find the document. If it's already gone (double click), just redirect.
    doc = Document.objects.filter(pk=pk).first()
    if not doc:
        return redirect('document_list')
        
    from core.models import User
    
    # Permission check
    if not (request.user.role in [User.Role.ADMIN, User.Role.DIRECTOR, User.Role.DEPUTY] or request.user.can_delete or request.user.is_superuser):
        messages.error(request, 'Шумо ҳуқуқи нест кардани ҳуҷҷатҳоро надоред.')
        return redirect('document_list')

    if request.method == 'POST':
        # Capture status for fallback redirection BEFORE deletion
        was_archived = doc.status in [Document.Status.APPROVED, Document.Status.ARCHIVED]
        
        if doc.file:
            doc.file.delete(save=False)
        doc.delete()
        messages.success(request, 'Ҳуҷҷат бо муваффақият нест карда шуд.')
        
        # Determine redirection
        next_url = request.GET.get('next')
        if next_url:
            return redirect(next_url)
            
        referer = request.META.get('HTTP_REFERER', '')
        if referer and 'documents/' in referer:
            from urllib.parse import urlparse, parse_qs
            parsed = urlparse(referer)
            qs = parse_qs(parsed.query)
            doc_type = qs.get('type', [None])[0]
            if doc_type:
                return redirect(f"{reverse('document_list')}?type={doc_type}")

        if was_archived:
            return redirect('archive_list')
        return redirect('document_list')
        
    return redirect('document_detail', pk=pk)
