import os
import django
from django.conf import settings

# Set env var before setup
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

django.setup()

from django.template.loader import render_to_string

class MockUser:
    def __init__(self, role, is_superuser=False, pk=1):
        self.role = role
        self.is_superuser = is_superuser
        self.pk = pk
        self.username = 'testuser'
        self.display_name = 'Test User'
        self.avatar = None

    def get_role_display(self):
        return "Administrator" if self.role == 'ADMIN' else "Manager"

# We need to manually register the 'core' app or use actual models if possible, 
# but MockUser is safer to avoid DB hits. 
# However, the template uses specific tags like 'url'.
# Without a request context or configured URL conf, 'url' tag might fail or return placeholder.
# Let's see if it renders.

# Test Admin
admin_user = MockUser(role='ADMIN', is_superuser=True)
context_admin = {'user': admin_user}
try:
    rendered_admin = render_to_string('partials/header.html', context_admin)
    # Check for the presence of the display name, which is inside the link
    if 'Test User' in rendered_admin:
        print('PASS: Admin user content is present')
    else:
        print('FAIL: Admin user content is missing')
except Exception as e:
    print(f"Error rendering admin: {e}")

# Test Regular
regular_user = MockUser(role='MANAGER', is_superuser=False)
context_regular = {'user': regular_user}
try:
    rendered_regular = render_to_string('partials/header.html', context_regular)
    if 'Test User' not in rendered_regular:
        print('PASS: Regular user content is hidden')
    else:
        print('FAIL: Regular user content is visible')
except Exception as e:
    print(f"Error rendering regular: {e}")
