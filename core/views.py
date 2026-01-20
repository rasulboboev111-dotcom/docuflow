from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from core.models import User
from documents.models import Document
from registry.models import MobilePhone

@login_required
def dashboard(request):
    from django.utils import timezone
    from datetime import timedelta
    from django.db.models import Q
    
    user = request.user
    today = timezone.now().date()
    three_days_ago = timezone.now() - timedelta(days=3)
    
    # 1. Action Needed (Pending for this specific user role)
    if user.is_superuser:
        pending_query = ~Q(status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED, Document.Status.REJECTED])
    else:
        from core.models import User
        if user.role == User.Role.REGISTRATOR:
            pending_query = Q(status=Document.Status.SINGLE_WINDOW)
        elif user.role == User.Role.ENGINEER:
            pending_query = Q(status=Document.Status.PENDING_ENGINEER)
        elif user.role == User.Role.MANAGER:
            pending_query = Q(status=Document.Status.PENDING_MANAGER)
        elif user.role == User.Role.DEPUTY:
            pending_query = Q(status=Document.Status.PENDING_DEPUTY)
        elif user.role == User.Role.DIRECTOR:
            pending_query = Q(status=Document.Status.PENDING_DIRECTOR)
        else:
            pending_query = Q(pk__in=[])
            
    pending_count = Document.objects.filter(pending_query).count()
    
    # 2. Approved Today & Total
    approved_docs = Document.objects.filter(status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED])
    approved_count = approved_docs.count()
    approved_today = approved_docs.filter(signatures__signed_at__date=today).distinct().count()
    
    # 3. Total in DB
    total_docs = Document.objects.count()
    
    # 4. Late / Overdue (Urgent/High OR older than 3 days)
    late_docs = Document.objects.exclude(
        status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED, Document.Status.REJECTED]
    ).filter(
        Q(priority__in=[Document.Priority.URGENT, Document.Priority.HIGH]) | Q(created_at__lte=three_days_ago)
    )
    late_count = late_docs.count()
    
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
        'approved_count': approved_count,
        'approved_today': approved_today,
        'total_docs': total_docs,
        'late_count': late_count,
        'recent_activities': recent_activities
    }
    
    return render(request, 'core/dashboard.html', context)

@login_required
def monitoring_list(request):
    # Documents that are pending at some stage
    pending_docs = Document.objects.exclude(status__in=[Document.Status.APPROVED, Document.Status.ARCHIVED, Document.Status.REJECTED])
    return render(request, 'core/monitoring.html', {
        'documents': pending_docs,
        'total_count': pending_docs.count()
    })

@login_required
def reports_list(request):
    from django.db.models import Count
    from django.utils import timezone
    from datetime import timedelta, date
    
    # 1. Monthly Activity (Last 6 months)
    today = timezone.now().date()
    recent_months = []
    
    # Generate labels and counts for last 6 months
    for i in range(5, -1, -1):
        # Calculate start of month i months ago
        # We use a simplified month subtraction
        m_date = today - timedelta(days=i*30)
        first_day = m_date.replace(day=1)
        if i == 0:
            last_day = today + timedelta(days=1) # up to today
        else:
            # First day of next month minus 1 day
            next_m = (first_day + timedelta(days=32)).replace(day=1)
            last_day = next_m
            
        count = Document.objects.filter(
            doc_type=Document.DocType.INCOMING,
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
        m['style'] = f"height: {max(h_percent, 5)}%" # min 5% for visibility
    
    # 2. Stage Efficiency (Percentage of docs that passed through each stage)
    total = Document.objects.count()
    if total == 0:
        efficiency = {
            'window_val': '0%', 'window_style': 'width: 0%',
            'engineer_val': '0%', 'engineer_style': 'width: 0%',
            'manager_val': '0%', 'manager_style': 'width: 0%'
        }
    else:
        # Logic: (Docs beyond this stage) / (Docs that reached this stage)
        # 1. Single Window (Everything starts here)
        win_passed = Document.objects.exclude(status=Document.Status.SINGLE_WINDOW).count()
        win_rate = int((win_passed / total) * 100)
        
        # 2. Engineer (Docs that reached Engineer are total - win_pending)
        re_eng = total - Document.objects.filter(status=Document.Status.SINGLE_WINDOW).count()
        eng_passed = Document.objects.filter(status__in=[
            Document.Status.PENDING_MANAGER, Document.Status.PENDING_DEPUTY, 
            Document.Status.PENDING_DIRECTOR, Document.Status.APPROVED, Document.Status.ARCHIVED
        ]).count()
        eng_rate = int((eng_passed / (re_eng or 1)) * 100)
        
        # 3. Manager
        re_man = eng_passed + Document.objects.filter(status=Document.Status.PENDING_MANAGER).count()
        man_passed = Document.objects.filter(status__in=[
            Document.Status.PENDING_DEPUTY, Document.Status.PENDING_DIRECTOR, 
            Document.Status.APPROVED, Document.Status.ARCHIVED
        ]).count()
        man_rate = int((man_passed / (re_man or 1)) * 100)
        
        efficiency = {
            'window_val': f"{win_rate}%",
            'window_style': f"width: {win_rate}%",
            'engineer_val': f"{eng_rate}%",
            'engineer_style': f"width: {eng_rate}%",
            'manager_val': f"{man_rate}%",
            'manager_style': f"width: {man_rate}%",
        }

    return render(request, 'core/reports.html', {
        'recent_months': recent_months,
        'efficiency': efficiency
    })

@login_required
def roles_list(request):
    # This page displays the roles hierarchy and permissions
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
    return render(request, 'core/roles_list.html', {'roles': roles_data})
