import os
import re

def fix_split_tags(directory):
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith(".html"):
                path = os.path.join(root, file)
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                
                # Regex to find split tags: {{ or {% followed by newline and then eventually }} or %}
                # We want to catch instances where the tag starts at the end of a line or is broken by indents.
                
                # Try to merge {{ ... }}
                new_content = re.sub(r'\{\{\s*\n\s*(.*?)\s*\n?\s*\}\}', r'{{ \1 }}', content, flags=re.MULTILINE)
                # Try to merge {% ... %}
                new_content = re.sub(r'\{%\s*\n\s*(.*?)\s*\n?\s*%\}', r'{% \1 %}', new_content, flags=re.MULTILINE)
                
                # More aggressive: merge tags that are split like {{ name\n }}
                new_content = re.sub(r'\{\{\s*(.*?)\s*\n\s*(.*?)\s*\}\}', r'{{ \1 \2 }}', new_content, flags=re.MULTILINE)
                new_content = re.sub(r'\{%\s*(.*?)\s*\n\s*(.*?)\s*%\}', r'{% \1 \2 %}', new_content, flags=re.MULTILINE)
                
                # Clean up multiple spaces
                new_content = re.sub(r'\{\{\s+', '{{ ', new_content)
                new_content = re.sub(r'\s+\}\}', ' }}', new_content)
                new_content = re.sub(r'\{%\s+', '{% ', new_content)
                new_content = re.sub(r'\s+%\}', ' %}', new_content)

                if content != new_content:
                    print(f"Fixed split tags in {path}")
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(new_content)

fix_split_tags(r"c:\projects\docuflow\templates")
