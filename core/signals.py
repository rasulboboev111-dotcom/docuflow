from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from .models import AuditLog

@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    from .models import User
    # Don't log admin or superuser actions
    if user.is_superuser or user.role == User.Role.ADMIN:
        return
        
    AuditLog.objects.create(
        user=user,
        action=AuditLog.Action.LOGIN
    )
