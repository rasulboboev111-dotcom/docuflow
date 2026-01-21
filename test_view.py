import os
import django
from django.conf import settings
from django.test import RequestFactory
from django.contrib.auth.models import AnonymousUser
import traceback

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from registry.views import phone_list
from core.models import User

def test():
    rf = RequestFactory()
    req = rf.get('/registry/phones/')
    req.user = User.objects.first() or AnonymousUser()
    try:
        resp = phone_list(req)
        # Force rendering if it's a TemplateResponse
        if hasattr(resp, 'render'):
            resp.render()
        with open('final_debug.txt', 'w', encoding='utf-8') as f:
            f.write(resp.content.decode())
        print("Success!")
    except Exception:
        with open('final_debug.txt', 'w', encoding='utf-8') as f:
            f.write(traceback.format_exc())
        print("Failed!")

if __name__ == "__main__":
    test()
