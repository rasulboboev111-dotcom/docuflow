from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.db import models
from .models import Document, Signature
from .forms import DocumentCreateForm
from django.utils import timezone
from django.contrib import messages
from core.models import User

@login_required
def archive_list(request):
    documents = Document.objects.filter(status=Document.Status.ARCHIVED) | Document.objects.filter(status=Document.Status.APPROVED)
    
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
    
    return render(request, 'documents/archive_list.html', {
        'documents': documents,
        'total_count': documents.count(),
        'stats': stats,
        'search_query': search_query,
    })

@login_required
def create_document(request):
    from core.models import User
    # Permission check: ADMIN, Registrator or users with can_upload=True
    if not (request.user.role in [User.Role.ADMIN, User.Role.REGISTRATOR, User.Role.ENGINEER, User.Role.MANAGER] or request.user.can_upload or request.user.is_superuser):
        messages.error(request, 'Шумо ҳуқуқи ворид кардани ҳуҷҷатҳоро надоред.')
        return redirect('document_list')
        
    if request.method == 'POST':
        form = DocumentCreateForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.creator = request.user
            doc.status = Document.Status.SINGLE_WINDOW
            doc.save()
            messages.success(request, 'Ҳуҷҷат бо муваффақият бор карда шуд.')
            return redirect('document_list')
    return redirect('document_list')

@login_required
def document_list(request):
    doc_type = request.GET.get('type', 'INCOMING')
    search_query = request.GET.get('q', '')
    date_filter = request.GET.get('date', 'all')
    
    # 1. Base query by Type/Status
    if doc_type == 'REJECTED':
        documents = Document.objects.filter(status=Document.Status.REJECTED)
    else:
        documents = Document.objects.filter(doc_type=doc_type)

    # [NEW] Visibility Rules: Admin/Superuser or can_view_all sees everything
    if not (request.user.is_superuser or request.user.role == User.Role.ADMIN or request.user.can_view_all):
        user = request.user
        
        if user.role == User.Role.REGISTRATOR:
            # Registrator sees their workspace + Finalized/Rejected docs
            documents = documents.filter(status__in=[
                Document.Status.SINGLE_WINDOW, 
                Document.Status.APPROVED, 
                Document.Status.ARCHIVED, 
                Document.Status.REJECTED
            ])
        elif user.role == User.Role.ENGINEER:
            documents = documents.filter(status=Document.Status.PENDING_ENGINEER)
        elif user.role == User.Role.MANAGER:
            documents = documents.filter(status=Document.Status.PENDING_MANAGER)
        elif user.role == User.Role.DEPUTY:
            documents = documents.filter(status=Document.Status.PENDING_DEPUTY)
        elif user.role == User.Role.DIRECTOR:
            # Director sees pending + history of approved
            documents = documents.filter(status__in=[
                Document.Status.PENDING_DIRECTOR, 
                Document.Status.APPROVED, 
                Document.Status.ARCHIVED
            ])
        else:
            documents = documents.none()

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
    
    context = {
        'documents': documents,
        'total_count': documents.count(),
        'current_type': doc_type,
        'current_date': date_filter,
        'search_query': search_query,
        'stats': stats,
    }
    return render(request, 'documents/document_list.html', context)

@login_required
def document_detail(request, pk):
    doc = get_object_or_404(Document, pk=pk)
    signatures = doc.signatures.all()
    can_sign = doc.can_user_sign(request.user)
    return render(request, 'documents/document_detail.html', {
        'doc': doc, 
        'signatures': signatures,
        'can_sign': can_sign
    })

@login_required
def sign_document(request, pk):
    doc = get_object_or_404(Document, pk=pk)
    from core.models import User
    
    if request.method == 'POST':
        if not doc.can_user_sign(request.user):
            messages.error(request, 'Шумо ҳуқуқи тасдиқни дар ин марҳила надоред.')
            return redirect('document_detail', pk=pk)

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
            doc.status = Document.Status.APPROVED
            
        doc.save()
        messages.success(request, 'Ҳуҷҷат ба марҳилаи навбатии тасдиқ фиристода шуд.')
        
    return redirect('document_detail', pk=pk)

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
        
    return redirect('document_detail', pk=pk)

@login_required
def delete_document(request, pk):
    doc = get_object_or_404(Document, pk=pk)
    from core.models import User
    
    # Permission check: ADMIN, DIRECTOR, DEPUTY or users with can_delete=True
    if not (request.user.role in [User.Role.ADMIN, User.Role.DIRECTOR, User.Role.DEPUTY] or request.user.can_delete or request.user.is_superuser):
        messages.error(request, 'Шумо ҳуқуқи нест кардани ҳуҷҷатҳоро надоред.')
        return redirect('document_list')

    if request.method == 'POST':
        # Physically delete the file from storage (MinIO)
        if doc.file:
            doc.file.delete(save=False)
        doc.delete()
        messages.success(request, 'Ҳуҷҷат бо муваффақият нест карда шуд.')
        return redirect('document_list')
        
    return redirect('document_detail', pk=pk)
