print("Starting check...")
import os
import django
from django.conf import settings
from django.template import Template, Context, Engine, TemplateSyntaxError

try:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    django.setup()
    print("Django setup done.")

    with open(r"c:\projects\docuflow\templates\core\user_list.html", "r", encoding="utf-8") as f:
        t_str = f.read()
    print("File read.")

    engine = Engine.get_default()
    engine.from_string(t_str)
    print("Template parsed successfully.")
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
