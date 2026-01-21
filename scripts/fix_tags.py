import os
import re

def fix_split_tags(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Match any template tag {{ ... }} that contains at least one newline
    pattern = re.compile(r'\{\{([^{}]*?\n[^{}]*?)\}\}', re.DOTALL)
    
    def replacement(match):
        tag_content = match.group(1).strip()
        # Clean up internal extra spaces and newlines
        tag_content = " ".join(tag_content.split())
        return f'{{{{ {tag_content} }}}}'

    new_content = pattern.sub(replacement, content)

    if new_content != content:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        print(f"Fixed tags in {file_path}")
        return True
    return False

templates_dir = r'c:\projects\docuflow\templates'
for root, dirs, files in os.walk(templates_dir):
    for file in files:
        if file.endswith('.html'):
            fix_split_tags(os.path.join(root, file))
