from pathlib import Path
p=Path('MART/docx_work/paper_text.txt').read_text(encoding='utf-8')
for term in ['References','References\n','[1]','===== PAGE 18 =====']:
 print(term, p.rfind(term))
print(p[-14500:])
