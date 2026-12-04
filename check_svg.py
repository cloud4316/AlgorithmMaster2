# -*- coding: utf-8 -*-
with open('D:/ОАИП/media/diagrams/diag_47_0.svg', encoding='utf-8') as f:
    content = f.read()
idx = content.find('fill="#1e293b">')
print(repr(content[idx:idx+80]))
print()
# Check if text is proper unicode
import unicodedata
sample = content[idx:idx+80]
for ch in sample[:30]:
    if ord(ch) > 127:
        print(f'  U+{ord(ch):04X} = {ch!r} ({unicodedata.name(ch, "?")[:30]})')
