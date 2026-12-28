from pathlib import Path
p=Path('MART/docx_work/paper_text.txt').read_text(encoding='utf-8')
for t in ['Table 2','Table 5','Area 1','Association loss','distance loss','DisLoss','AssLoss','Haversine']:
 i=p.lower().find(t.lower())
 print('\n###',t,'@',i,'\n',p[max(0,i-300):i+1800] if i>=0 else '')
