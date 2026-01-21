import re

with open(r"c:\projects\docuflow\templates\core\user_edit.html", "r", encoding="utf-8") as f:
    text = f.read()

# Fix role==r_code and other similar patterns
new_text = re.sub(r'\{% if (.*?)==(.*?) %\}', r'{% if \1 == \2 %}', text)

if text != new_text:
    print("Fixed comparison operators.")
    with open(r"c:\projects\docuflow\templates\core\user_edit.html", "w", encoding="utf-8") as f:
        f.write(new_text)
else:
    print("No changes needed or regex didn't match.")
