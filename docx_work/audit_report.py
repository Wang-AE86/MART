from pathlib import Path
from zipfile import ZipFile
from docx import Document
p=Path(r'C:\碩士課專題2\MART\MART_論文研究與實驗重現期末報告.docx')
with ZipFile(p) as z:
    bad=z.testzip()
    media=[n for n in z.namelist() if n.startswith('word/media/')]
d=Document(str(p))
paras=[x.text for x in d.paragraphs]
alltext='\n'.join(paras + [c.text for t in d.tables for row in t.rows for c in row.cells])
required=['摘要','研究問題及相關工作','文獻探討與回顧','研究方法與步驟','實驗結果','結論','參考文獻','4.25','8.15','13.81','4.20','9.91','16.63','f092a46']
print('zip_integrity',bad,'media',media)
print('required_present', {s:s in alltext for s in required})
print('stale_template_text', any(s in alltext for s in ['EddyNet','像素級分類海洋渦流']))
print('tables',len(d.tables),'sections',len(d.sections),'inline_shapes',len(d.inline_shapes),'file_bytes',p.stat().st_size)
print('title',d.core_properties.title)
