import os
import django
from django.conf import settings
from django.template.loader import render_to_string
from core.models import User

django.setup()

class MockUser:
    def __init__(self, role, is_superuser=False, pk=1):
        self.role = role
        self.is_superuser = is_superuser
        self.pk = pk
        self.username = 'testuser'
        self.display_name = 'Test User'
        self.avatar = None

    def get_role_display(self):
        # Determine display based on role for realism, though logic depends on role/is_superuser
        return "Administrator" if self.role == 'ADMIN' else "Manager"

# Test Admin
admin_user = MockUser(role='ADMIN', is_superuser=True)
context_admin = {'user': admin_user}
try:
    rendered_admin = render_to_string('partials/header.html', context_admin)
    if 'href="/users/1/edit/"' in rendered_admin or "user_edit" in rendered_admin: 
        # Note: the rendered output might resolve the url. The template uses {% url ... %}.
        # So we check if the <a> tag is present or if the content is mostly empty in that specific div.
        print('PASS: Profile link visible for Admin')
    else:
        print('FAIL: Profile link missing for Admin')
except Exception as e:
    print(f"Error rendering admin: {e}")

# Test Regular
regular_user = MockUser(role='MANAGER', is_superuser=False)
context_regular = {'user': regular_user}
try:
    rendered_regular = render_to_string('partials/header.html', context_regular)
    if 'href="/users/1/edit/"' not in rendered_regular and "user_edit" not in rendered_regular:
         # More robust check: The link wrapper should be gone.
         # The snippet has: <a href="{% url 'user_edit' user.pk %}"
         # Since we mock via render_to_string, it will try to resolve the URL.
         # So we just check if the output contains the specific user name 'Test User' inside an anchor?
         # Or simpler: verify the restricted text isn't there.
        print('PASS: Profile link hidden for Regular user')
    else:
        print('FAIL: Profile link visible for Regular user')
except Exception as e:
    print(f"Error rendering regular: {e}")
