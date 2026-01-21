import json
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from core.models import User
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
    from django.utils import timezone
    from datetime import timedelta
    from django.db.models import Q
    from core.models import User
    
    user = request.user
    today = timezone.now().date()
    three_days_ago = timezone.now() - timedelta(days=3)
    
    # 1. Action Needed (Pending for this specific user role)
    if user.is_superuser:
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
    latest_docs = Document.objects.order_by('-created_at')[:3]
    for doc in latest_docs:
        recent_activities.append({
            'title': f'Ҳуҷҷат: {doc.title}',
            'user': doc.creator.display_name if doc.creator else 'Система',
            'date': doc.created_at.strftime("%d.%m %H:%M"),
            'type': 'doc'
        })
    
    context = {
        'pending_count': pending_count,
        'stats': stats,
        'approved_today': approved_today,
        'total_docs': total,
        'late_count': late_count,
        'recent_activities': recent_activities,
        'efficiency': efficiency,
        'current_stage_status': Document.objects.latest('created_at').status if Document.objects.exists() else None
    }
    
    return render(request, 'core/dashboard.html', context)

@login_required
def monitoring_list(request):
    from documents.models import Document
    from django.db import models
    # Documents that are pending at some stage
    pending_docs = Document.objects.exclude(status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED, Document.Status.REJECTED])

    # [NEW] Visibility Rules: Strict Stage Access
    if not request.user.is_superuser:
        from core.models import User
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
            models.Q(title__icontains=search_query) | 
            models.Q(sender__icontains=search_query)
        )
            
    return render(request, 'core/monitoring.html', {
        'documents': pending_docs,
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
