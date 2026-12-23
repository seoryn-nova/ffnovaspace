import re

with open(r'C:\FFNOVA\WebPlatform\src\app\auth\signin\page.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

replacements = {
    '\u2014': '--',
    '\u201c': '"',
    '\u201d': '"',
    '\u2019': "'",
    '\u2018': "'",
    '\u2022': '*',
    '\u2026': '...',
    '\u20ac': 'EUR',
    '\u00a0': ' ',
}

for k, v in replacements.items():
    content = content.replace(k, v)

content = re.sub(r'[^\x00-\x7F]', '', content)

with open(r'C:\FFNOVA\WebPlatform\src\app\auth\signin\page.tsx', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')