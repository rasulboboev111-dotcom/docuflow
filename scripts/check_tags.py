import os
import re

def check_tags():
    templates_dir = r'c:\projects\docuflow\templates'
    # Pattern to find {{ ... }} or {% ... %} that span multiple lines
    pattern = re.compile(r'(\{\{([^{}]*?\n[^{}]*?)\}\}|\{%([^%]*?\n[^%]*?)\%\})', re.DOTALL)
    
    found_any = False
    for root, dirs, files in os.walk(templates_dir):
        for file in files:
            if file.endswith('.html'):
                path = os.path.join(root, file)
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    matches = pattern.findall(content)
                    if matches:
                        found_any = True
                        print(f"Found multi-line tags in {path}:")
                        for m in matches:
                            # Print a snippet of the match
                            tag = m[0].strip()
                            print(f"  Tag: {repr(tag[:100])}...")
    
    if not found_any:
        print("No multi-line tags found in any templates.")

if __name__ == "__main__":
    check_tags()
