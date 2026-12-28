from pathlib import Path
p=Path('MART/docx_work/paper_text.txt').read_text(encoding='utf-8')
print(p[:3500])
