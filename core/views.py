import json
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from datetime import timedelta
from django.db.models import Q
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponseForbidden
from core.models import User, AuditLog
from documents.models import Document
from registry.models import MobilePhone

def _get_global_stats():
    from documents.models import Document
    return {
        'pending': Document.objects.exclude(status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED, Document.Status.REJECTED]).count(),
        'approved': Document.objects.filter(status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED]).count(),
        'rejected': Document.objects.filter(status=Document.Status.REJECTED).count(),
        'total_incoming': Document.objects.filter(doc_type=Document.DocType.INCOMING).count(),
        'total': Document.objects.count(),
    }

@login_required
def dashboard(request):
    user = request.user
    today = timezone.now().date()
    three_days_ago = timezone.now() - timedelta(days=3)
    
    # 1. Action Needed (Pending for this specific user role)
    if user.is_superuser or user.role == User.Role.ADMIN:
        ui_pending_query = ~Q(status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED, Document.Status.REJECTED])
    else:
        if user.role == User.Role.REGISTRATOR:
            ui_pending_query = Q(status=Document.Status.SINGLE_WINDOW)
        elif user.role == User.Role.ENGINEER:
            ui_pending_query = Q(status=Document.Status.PENDING_ENGINEER)
        elif user.role == User.Role.MANAGER:
            ui_pending_query = Q(status=Document.Status.PENDING_MANAGER)
        elif user.role == User.Role.DEPUTY:
            ui_pending_query = Q(status=Document.Status.PENDING_DEPUTY)
        elif user.role == User.Role.DIRECTOR:
            ui_pending_query = Q(status=Document.Status.PENDING_DIRECTOR)
        else:
            ui_pending_query = Q(pk__in=[])
            
    pending_count = Document.objects.filter(ui_pending_query).count()
    
    # Global Statistics
    stats = _get_global_stats()
    
    # 2. Approved Today
    approved_today = Document.objects.filter(
        status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED],
        signatures__user__role=User.Role.DIRECTOR,
        signatures__signed_at__date=today
    ).distinct().count()
    
    # 4. Late / Overdue
    late_count = Document.objects.exclude(
        status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED, Document.Status.REJECTED]
    ).filter(
        Q(priority__in=[Document.Priority.URGENT, Document.Priority.HIGH]) | Q(created_at__lte=three_days_ago)
    ).count()
    
    # 5. Efficiency Data
    total = stats['total']
    if total == 0:
        efficiency = {
            'window_val': 0, 'engineer_val': 0, 'manager_val': 0,
            'deputy_val': 0, 'director_val': 0
        }
    else:
        win_passed = Document.objects.exclude(status=Document.Status.SINGLE_WINDOW).count()
        win_rate = int((win_passed / total) * 100)
        
        re_eng = total - Document.objects.filter(status=Document.Status.SINGLE_WINDOW).count()
        eng_passed = Document.objects.filter(status__in=[
            Document.Status.PENDING_MANAGER, Document.Status.PENDING_DEPUTY, 
            Document.Status.PENDING_DIRECTOR, Document.Status.APPROVED, Document.Status.ARCHIVED
        ]).count()
        eng_rate = int((eng_passed / (re_eng or 1)) * 100)
        
        re_man = eng_passed + Document.objects.filter(status=Document.Status.PENDING_MANAGER).count()
        man_passed = Document.objects.filter(status__in=[
            Document.Status.PENDING_DEPUTY, Document.Status.PENDING_DIRECTOR, 
            Document.Status.APPROVED, Document.Status.ARCHIVED
        ]).count()
        man_rate = int((man_passed / (re_man or 1)) * 100)

        re_dep = man_passed + Document.objects.filter(status=Document.Status.PENDING_DEPUTY).count()
        dep_passed = Document.objects.filter(status__in=[
            Document.Status.PENDING_DIRECTOR, Document.Status.APPROVED, Document.Status.ARCHIVED
        ]).count()
        dep_rate = int((dep_passed / (re_dep or 1)) * 100)

        re_dir = dep_passed + Document.objects.filter(status=Document.Status.PENDING_DIRECTOR).count()
        dir_passed = Document.objects.filter(status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED]).count()
        dir_rate = int((dir_passed / (re_dir or 1)) * 100)
        
        efficiency = {
            'window_val': win_rate, 
            'engineer_val': eng_rate, 
            'manager_val': man_rate, 
            'deputy_val': dep_rate, 
            'director_val': dir_rate,
        }

    # Recent Activities
    recent_activities = []
    latest_docs = Document.objects.select_related('creator').order_by('-created_at')[:3]
    for doc in latest_docs:
        recent_activities.append({
            'title': f'Ҳуҷҷат: {doc.title}',
            'user': doc.creator.display_name if doc.creator else 'Система',
            'date': doc.created_at.strftime("%d.%m %H:%M"),
            'type': 'doc'
        })
    
    current_stage_status = Document.objects.latest('created_at').status if Document.objects.exists() else None
    
    # Calculate progress width for the visual workflow
    status_to_width = {
        'PENDING_ENGINEER': '0%',
        'PENDING_MANAGER': '25%',
        'PENDING_DEPUTY': '50%',
        'PENDING_DIRECTOR': '75%',
        'APPROVED': '100%',
        'ARCHIVED': '100%',
    }
    progress_width = status_to_width.get(current_stage_status, '0%')

    context = {
        'pending_count': pending_count,
        'stats': stats,
        'approved_today': approved_today,
        'total_docs': total,
        'late_count': late_count,
        'recent_activities': recent_activities,
        'efficiency': efficiency,
        'current_stage_status': current_stage_status,
        'progress_width': progress_width
    }
    
    return render(request, 'core/dashboard.html', context)

@login_required
def monitoring_list(request):
    from documents.models import Document
    from django.db import models
    # Documents that are pending at some stage
    pending_docs = Document.objects.select_related('creator', 'registry', 'current_handler').exclude(
        status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED, Document.Status.REJECTED]
    )

    # [NEW] Visibility Rules: Admin/Superuser or can_view_all sees everything
    if not (request.user.is_superuser or request.user.role == User.Role.ADMIN or request.user.can_view_all):
        user = request.user
        
        if user.role == User.Role.REGISTRATOR:
            pending_docs = pending_docs.filter(status=Document.Status.SINGLE_WINDOW)
        elif user.role == User.Role.ENGINEER:
            pending_docs = pending_docs.filter(status=Document.Status.PENDING_ENGINEER)
        elif user.role == User.Role.MANAGER:
            pending_docs = pending_docs.filter(status=Document.Status.PENDING_MANAGER)
        elif user.role == User.Role.DEPUTY:
            pending_docs = pending_docs.filter(status=Document.Status.PENDING_DEPUTY)
        elif user.role == User.Role.DIRECTOR:
            pending_docs = pending_docs.filter(status=Document.Status.PENDING_DIRECTOR)
        else:
            pending_docs = pending_docs.none()
    
    # Search
    search_query = request.GET.get('q', '')
    if search_query:
        pending_docs = pending_docs.filter(
            Q(title__icontains=search_query) | 
            Q(sender__icontains=search_query)
        )
            
    # Pagination
    from django.core.paginator import Paginator
    per_page = request.GET.get('per_page', 20)
    paginator = Paginator(pending_docs, per_page)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
            
    return render(request, 'core/monitoring.html', {
        'documents': page_obj,
        'page_obj': page_obj,
        'total_count': pending_docs.count(),
        'stats': _get_global_stats(),
        'search_query': search_query,
    })

@login_required
def reports_list(request):
    from django.db.models import Count
    from django.utils import timezone
    from datetime import timedelta, date
    from documents.models import Document
    
    # Global Stats
    stats = _get_global_stats()
    
    # 1. Monthly Activity (Last 6 months)
    today = timezone.now().date()
    recent_months = []
    
    # Generate labels and counts for last 6 months
    for i in range(5, -1, -1):
        m_date = today - timedelta(days=i*30)
        first_day = m_date.replace(day=1)
        if i == 0:
            last_day = today + timedelta(days=1)
        else:
            next_m = (first_day + timedelta(days=32)).replace(day=1)
            last_day = next_m
            
        count = Document.objects.filter(
            created_at__date__gte=first_day,
            created_at__date__lt=last_day
        ).count()
        
        recent_months.append({
            'name': first_day.strftime('%b'),
            'count': count,
            'raw_date': first_day
        })
    
    # Normalize bar heights
    max_count = max([m['count'] for m in recent_months]) if recent_months else 1
    if max_count == 0: max_count = 1
    for m in recent_months:
        h_percent = int((m['count'] / max_count) * 100)
        m['style'] = f"height: {max(h_percent, 5)}%"
    
    # 2. Stage Efficiency
    total = stats['total']
    if total == 0:
        efficiency = {
            'window_val': 0, 'engineer_val': 0, 'manager_val': 0,
            'deputy_val': 0, 'director_val': 0
        }
    else:
        win_passed = Document.objects.exclude(status=Document.Status.SINGLE_WINDOW).count()
        win_rate = int((win_passed / total) * 100)
        
        re_eng = total - Document.objects.filter(status=Document.Status.SINGLE_WINDOW).count()
        eng_passed = Document.objects.filter(status__in=[
            Document.Status.PENDING_MANAGER, Document.Status.PENDING_DEPUTY, 
            Document.Status.PENDING_DIRECTOR, Document.Status.APPROVED, Document.Status.ARCHIVED
        ]).count()
        eng_rate = int((eng_passed / (re_eng or 1)) * 100)
        
        re_man = eng_passed + Document.objects.filter(status=Document.Status.PENDING_MANAGER).count()
        man_passed = Document.objects.filter(status__in=[
            Document.Status.PENDING_DEPUTY, Document.Status.PENDING_DIRECTOR, 
            Document.Status.APPROVED, Document.Status.ARCHIVED
        ]).count()
        man_rate = int((man_passed / (re_man or 1)) * 100)

        re_dep = man_passed + Document.objects.filter(status=Document.Status.PENDING_DEPUTY).count()
        dep_passed = Document.objects.filter(status__in=[
            Document.Status.PENDING_DIRECTOR, Document.Status.APPROVED, Document.Status.ARCHIVED
        ]).count()
        dep_rate = int((dep_passed / (re_dep or 1)) * 100)

        re_dir = dep_passed + Document.objects.filter(status=Document.Status.PENDING_DIRECTOR).count()
        dir_passed = Document.objects.filter(status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED]).count()
        dir_rate = int((dir_passed / (re_dir or 1)) * 100)
        
        efficiency = {
            'window_val': win_rate, 
            'engineer_val': eng_rate, 
            'manager_val': man_rate, 
            'deputy_val': dep_rate, 
            'director_val': dir_rate,
        }

    return render(request, 'core/reports.html', {
        'recent_months': recent_months,
        'chart_data_json': json.dumps([{ 'name': m['name'], 'count': m['count'] } for m in recent_months]),
        'efficiency': efficiency,
        'stats': stats
    })

@login_required
def roles_list(request):
    roles_data = [
        {
            'name': 'Директор',
            'permissions': 'Имзои электронӣ, Тасдиқи ниҳоии протокол, Архивкунонии система',
            'icon': 'indigo'
        },
        {
            'name': 'Муовини директор',
            'permissions': 'Имзои электронӣ, Мувофиқасозӣ, Мониторинги ҷараёни кор',
            'icon': 'blue'
        },
        {
            'name': 'Мудири лаборатория',
            'permissions': 'Эҷод ва имзои аввалини протоколҳои лаборатории',
            'icon': 'teal'
        },
        {
            'name': 'Муҳандиси лаборатория',
            'permissions': 'Омодасозии лоиҳаи протоколҳо (бидуни ҳуқуқи тасдиқи ниҳоӣ)',
            'icon': 'gray'
        },
    ]
    return render(request, 'core/roles_list.html', {'roles': roles_data, 'stats': _get_global_stats()})

@login_required
def user_list(request):
    if not (request.user.role == User.Role.ADMIN or request.user.is_superuser):
        return HttpResponseForbidden("Шумо ҳуқуқи дастрасӣ ба ин саҳифаро надоред.")
    
    users = User.objects.all().order_by('role', 'username')
    return render(request, 'core/user_list.html', {
        'users': users,
        'stats': _get_global_stats()
    })

@login_required
def user_edit(request, pk):
    if not (request.user.role == User.Role.ADMIN or request.user.is_superuser):
        # Allow users to edit their own profile if needed, but the requirement says Admin manages users.
        # "админ ҳамчунин метавонад логин ва пароли худро иваз кунад"
        if request.user.pk != pk:
            return HttpResponseForbidden("Шумо ҳуқуқи таҳрири ин корбарро надоред.")
    
    user_to_edit = get_object_or_404(User, pk=pk)
    
    if request.method == 'POST':
        username = request.POST.get('username')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        role = request.POST.get('role')
        password = request.POST.get('password')
        
        can_upload = request.POST.get('can_upload') == 'on'
        can_view_all = request.POST.get('can_view_all') == 'on'
        can_delete = request.POST.get('can_delete') == 'on'
        can_view_registry = request.POST.get('can_view_registry') == 'on'
        can_view_audit = request.POST.get('can_view_audit') == 'on'
        
        user_to_edit.username = username
        user_to_edit.first_name = first_name
        user_to_edit.last_name = last_name
        
        # Only admin/superuser can change roles and permissions
        if request.user.role == User.Role.ADMIN or request.user.is_superuser:
            if role:
                user_to_edit.role = role
            user_to_edit.can_upload = can_upload
            user_to_edit.can_view_all = can_view_all
            user_to_edit.can_delete = can_delete
            user_to_edit.can_view_registry = can_view_registry
            user_to_edit.can_view_audit = can_view_audit
        
        if password:
            user_to_edit.set_password(password)
            
        user_to_edit.save()
        messages.success(request, f'Маълумотҳои корбари "{user_to_edit.username}" бомуваффақият нав карда шуданд.')
        
        if request.user.role == User.Role.ADMIN or request.user.is_superuser:
            return redirect('user_list')
        else:
            return redirect('dashboard')

    return render(request, 'core/user_edit.html', {
        'user_to_edit': user_to_edit,
        'roles': User.Role.choices,
        'stats': _get_global_stats()
    })

@login_required
def user_create(request):
    if not (request.user.role == User.Role.ADMIN or request.user.is_superuser):
        return HttpResponseForbidden("Шумо ҳуқуқи илова кардани корбарро надоред.")
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        role = request.POST.get('role', User.Role.ENGINEER)
        
        can_upload = request.POST.get('can_upload') == 'on'
        can_view_all = request.POST.get('can_view_all') == 'on'
        can_delete = request.POST.get('can_delete') == 'on'
        can_view_registry = request.POST.get('can_view_registry') == 'on'
        can_view_audit = request.POST.get('can_view_audit') == 'on'
        
        if not username or not password:
            messages.error(request, 'Логин ва парол ҳатмӣ аст.')
            return redirect('user_create')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, f'Корбар бо логини "{username}" аллакай мавҷуд аст.')
            return redirect('user_create')
        
        new_user = User.objects.create_user(
            username=username,
            password=password,
            first_name=first_name,
            last_name=last_name,
            role=role,
            can_upload=can_upload,
            can_view_all=can_view_all,
            can_delete=can_delete,
            can_view_registry=can_view_registry,
            can_view_audit=can_view_audit
        )
        messages.success(request, f'Корбари нав "{new_user.username}" бомуваффақият илова шуд.')
        return redirect('user_list')
    
    return render(request, 'core/user_create.html', {
        'roles': User.Role.choices,
        'stats': _get_global_stats()
    })

@login_required
def user_delete(request, pk):
    if not (request.user.role == User.Role.ADMIN or request.user.is_superuser):
        return HttpResponseForbidden("Шумо ҳуқуқи нест кардани корбарро надоред.")
    
    user_to_delete = get_object_or_404(User, pk=pk)
    
    if user_to_delete.pk == request.user.pk:
        messages.error(request, "Шумо наметавонед худро нест кунед.")
        return redirect('user_list')
    
    if request.method == 'POST':
        username = user_to_delete.username
        user_to_delete.delete()
        messages.success(request, f'Корбар "{username}" бомуваффақият нест карда шуд.')
        return redirect('user_list')
        
    return redirect('user_list')

@login_required
def audit_list(request):
    if not (request.user.is_superuser or request.user.role == User.Role.ADMIN or request.user.role == User.Role.DIRECTOR or request.user.can_view_audit):
        return HttpResponseForbidden("Шумо ҳуқуқи дастрасӣ ба ин саҳифаро надоред.")
    
    logs = AuditLog.objects.all().select_related('user').order_by('-timestamp')
    
    # Enhanced search
    search_query = request.GET.get('q', '')
    if search_query:
        # We search by username, names, document title AND also check action labels
        # Note: action labels are in Tajik, so we translate the search if needed or just use Q
        logs = logs.filter(
            Q(user__username__icontains=search_query) |
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(document_title__icontains=search_query) |
            Q(action__icontains=search_query)
        )

    # Filters
    action_filter = request.GET.get('action', '')
    if action_filter:
        logs = logs.filter(action=action_filter)

    user_filter = request.GET.get('user', '')
    user_filter_int = None
    if user_filter:
        logs = logs.filter(user_id=user_filter)
        try:
            user_filter_int = int(user_filter)
        except ValueError:
            pass

    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(logs, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'core/audit_list.html', {
        'logs': page_obj,
        'page_obj': page_obj,
        'search_query': search_query,
        'action_filter': action_filter,
        'user_filter': user_filter,
        'user_filter_int': user_filter_int,
        'users': User.objects.exclude(Q(is_superuser=True) | Q(role=User.Role.ADMIN)).order_by('username'),
        'stats': _get_global_stats(),
        'actions': AuditLog.Action.choices
    })

@login_required
def audit_clear(request):
    if not (request.user.is_superuser or request.user.role in [User.Role.ADMIN, User.Role.DIRECTOR]):
        return HttpResponseForbidden("Шумо ҳуқуқи тоза кардани аудитро надоред.")
    
    if request.method == 'POST':
        AuditLog.objects.all().delete()
        messages.success(request, "Ҳамаи сабтҳои аудит бомуваффақият нест карда шуданд.")
        return redirect('audit_list')
    
    return redirect('audit_list')
