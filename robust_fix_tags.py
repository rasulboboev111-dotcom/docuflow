import re
import os

def fix_file(path):
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    
    # Aggressive regex to find any {{ or {% that doesn't close on the same line
    # Matches {{ or {% then any number of non-closing characters (including newlines) until closing }} or %}
    
    def merge_tags(match):
        tag_content = match.group(0)
        # Remove newlines and extra spaces within the tag
        merged = " ".join(tag_content.split())
        # Ensure there is exactly one space after open and before close
        if merged.startswith("{{"):
            merged = "{{ " + merged[2:-2].strip() + " }}"
        elif merged.startswith("{%"):
            merged = "{% " + merged[2:-2].strip() + " %}"
        return merged

    new_content = re.sub(r'\{\{.*?\}\}', merge_tags, content, flags=re.DOTALL)
    new_content = re.sub(r'\{%.*?%\}', merge_tags, new_content, flags=re.DOTALL)

    if content != new_content:
        print(f"Fixed {path}")
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_content)

files_to_fix = [
    r"c:\projects\docuflow\templates\core\user_list.html",
    r"c:\projects\docuflow\templates\core\user_edit.html",
    r"c:\projects\docuflow\templates\core\user_create.html",
    r"c:\projects\docuflow\templates\documents\partials\document_table_body.html"
]

for f in files_to_fix:
    if os.path.exists(f):
        fix_file(f)
