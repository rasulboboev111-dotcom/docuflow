from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import MobilePhone
from django.db.models import Count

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
