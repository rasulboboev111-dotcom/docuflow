import os
import django
from django.conf import settings
from django.test import RequestFactory
from django.contrib.auth.models import AnonymousUser

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from registry.views import phone_list
from core.models import User

def debug():
    rf = RequestFactory()
    # Test normal request
    req = rf.get('/registry/phones/')
    req.user = User.objects.first() or AnonymousUser()
    try:
        print("Testing normal request...")
        resp = phone_list(req)
        print(f"Normal request status: {resp.status_code}")
        # Test HTMX request
        print("Testing HTMX request...")
        req_htmx = rf.get('/registry/phones/', HTTP_HX_REQUEST='true')
        req_htmx.user = req.user
        resp_htmx = phone_list(req_htmx)
        print(f"HTMX request status: {resp_htmx.status_code}")
        print("Success!")
    except Exception as e:
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug()
