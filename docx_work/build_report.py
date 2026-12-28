from pathlib import Path
from copy import deepcopy
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(r'C:\碩士課專題2')
WORK = ROOT / 'MART' / 'docx_work'
TEMPLATE = WORK / 'EddyNet_reference_copy.docx'
OUT = ROOT / 'MART' / 'MART_論文研究與實驗重現期末報告.docx'
FONT = r'C:\Windows\Fonts\msjh.ttc'
FONT_BOLD = r'C:\Windows\Fonts\msjhbd.ttc'

# Build clean, editable report figures.
def load_font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)

def rounded_box(draw, box, title, sub, fill='#EAF2F8', outline='#47759B'):
    draw.rounded_rectangle(box, radius=22, fill=fill, outline=outline, width=4)
    x1,y1,x2,y2 = box
    title_font = load_font(31, True)
    sub_font = load_font(22)
    draw.text(((x1+x2)/2, y1+34), title, font=title_font, fill='#18364D', anchor='mm')
    draw.multiline_text(((x1+x2)/2, y1+123), sub, font=sub_font, fill='#34495E', anchor='mm', align='center', spacing=10)

def arrow(draw, start, end, color='#47759B'):
    draw.line([start,end], fill=color, width=6)
    import math
    ang = math.atan2(end[1]-start[1], end[0]-start[0])
    size = 20
    p1=(end[0]-size*math.cos(ang-0.55), end[1]-size*math.sin(ang-0.55))
    p2=(end[0]-size*math.cos(ang+0.55), end[1]-size*math.sin(ang+0.55))
    draw.polygon([end,p1,p2], fill=color)

flow_path = WORK / 'mart_workflow.png'
im = Image.new('RGB', (1700, 720), '#FFFFFF')
d = ImageDraw.Draw(im)
d.text((850, 65), 'MART 實驗流程', font=load_font(38, True), fill='#18364D', anchor='mm')
boxes=[(55,180,385,430),(480,180,810,430),(905,180,1235,430),(1330,180,1645,430)]
rounded_box(d,boxes[0],'AIS 軌跡資料','經緯度、航速 SOG、\n航向 COG\n10 分鐘取樣')
rounded_box(d,boxes[1],'屬性分流與嵌入','四種屬性分開編碼\n位置網格 0.01°\nSOG 1 節、COG 5°')
rounded_box(d,boxes[2],'MART Transformer','8 層、8 頭注意力\nAssLoss：屬性關聯\nDisLoss：類別距離')
rounded_box(d,boxes[3],'多步預測與評估','輸入 3 小時\n預測至 15 小時\n16 次取樣、Haversine')
for a,b in [((385,305),(480,305)),((810,305),(905,305)),((1235,305),(1330,305))]: arrow(d,a,b)
d.rounded_rectangle((250,520,1450,655), radius=20, fill='#F3F7FA', outline='#90A9BC', width=3)
d.text((850,555),'訓練：模擬軌跡學習動態屬性間的物理關聯',font=load_font(27,True),fill='#18364D',anchor='mm')
d.text((850,610),'測試：兩海域分別訓練、驗證，輸出 5／10／15 小時誤差',font=load_font(24),fill='#34495E',anchor='mm')
im.save(flow_path, dpi=(180,180))

chart_path = WORK / 'mart_result_comparison.png'
im = Image.new('RGB', (1600, 850), '#FFFFFF')
d = ImageDraw.Draw(im)
d.text((800,52),'MART：論文與重現 Haversine 誤差比較',font=load_font(37,True),fill='#18364D',anchor='mm')
series=[
 ('Area 1', [4.30,8.07,14.10], [4.250481,8.150226,13.807677]),
 ('Area 2', [4.19,9.57,16.04], [4.201902,9.910783,16.631594]),
]
colors={'paper':'#557A95','repro':'#D9773F'}
for idx,(name,paper,repro) in enumerate(series):
    ox=95+idx*790; oy=135; w=680; h=560; ymax=18
    d.text((ox+w/2,oy-28),name,font=load_font(30,True),fill='#18364D',anchor='mm')
    left=ox+70; right=ox+w-25; top=oy+30; bottom=oy+h-55
    for val in [0,5,10,15]:
        y=bottom-(val/ymax)*(bottom-top)
        d.line((left,y,right,y),fill='#D9E2EA',width=2)
        d.text((left-18,y),str(val),font=load_font(19),fill='#546A7B',anchor='rm')
    xs=[left+70,left+(right-left)//2,right-70]
    for j,label in enumerate(['5 h','10 h','15 h']):
        d.text((xs[j],bottom+32),label,font=load_font(21),fill='#34495E',anchor='mm')
    def points(vals): return [(xs[i],bottom-(vals[i]/ymax)*(bottom-top)) for i in range(3)]
    for vals,key in [(paper,'paper'),(repro,'repro')]:
        pts=points(vals)
        d.line(pts,fill=colors[key],width=5)
        for x,y in pts:
            d.ellipse((x-8,y-8,x+8,y+8),fill=colors[key],outline='#FFFFFF',width=2)
    d.line((ox+180,oy+h+10,ox+225,oy+h+10),fill=colors['paper'],width=5)
    d.text((ox+238,oy+h+10),'論文',font=load_font(20),fill='#34495E',anchor='lm')
    d.line((ox+360,oy+h+10,ox+405,oy+h+10),fill=colors['repro'],width=5)
    d.text((ox+418,oy+h+10),'本次重現',font=load_font(20),fill='#34495E',anchor='lm')
d.text((800,800),'縱軸：平均 Haversine 誤差（公里，越低越好）',font=load_font(21),fill='#546A7B',anchor='mm')
im.save(chart_path,dpi=(180,180))

# Preserve the user-provided EddyNet cover and page geometry, replace report content.
doc = Document(str(TEMPLATE))
paras = doc.paragraphs
if len(paras) < 16:
    raise RuntimeError('Template cover structure was not found')
cover = paras[7:16]

def set_cover_para(p, text, size, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER):
    p.clear()
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(text)
    run.font.name = 'Microsoft JhengHei'
    run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), 'Microsoft JhengHei')
    run.font.size = Pt(size)
    run.bold = bold

set_cover_para(paras[7], '期末報告', 26, True)
set_cover_para(paras[8], 'MART：基於軌跡點多維屬性關聯的\n船舶軌跡預測模型', 21, False)
set_cover_para(paras[9], '論文研究與實驗結果重現', 19, False)
set_cover_para(paras[10], 'MART: Ship Trajectory Prediction Model Based on Multi-Dimensional Attribute Association of Trajectory Points', 14, False)
set_cover_para(paras[11], '國立高雄科技大學', 18, False)
set_cover_para(paras[12], '海事資訊科技系', 18, False)
set_cover_para(paras[13], '', 18, False)
set_cover_para(paras[14], '組長：黃凱祺', 18, False)
set_cover_para(paras[15], '指導老師：張珀銀 老師', 18, False)

# Remove the old body after the retained first-section break, keeping section properties.
body = doc._element.body
anchor = paras[15]._p
seen = False
for child in list(body):
    if child is anchor:
        seen = True
        continue
    if seen and child.tag != qn('w:sectPr'):
        body.remove(child)

# Helpers for consistent typography and editable tables.
def font_run(run, size=12, bold=False, color=None, italic=False):
    run.font.name = 'Microsoft JhengHei'
    run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), 'Microsoft JhengHei')
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)

def body_para(text, bullet=False, keep=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.22
    if bullet:
        p.paragraph_format.left_indent = Inches(0.22)
        p.paragraph_format.first_line_indent = Inches(-0.22)
        text = '• ' + text
    else:
        p.paragraph_format.first_line_indent = Inches(0.25)
    if keep:
        p.paragraph_format.keep_together = True
    font_run(p.add_run(text), 11.5)
    return p

def section(title, page=False):
    p=doc.add_paragraph()
    if page:
        p.paragraph_format.page_break_before=True
    p.paragraph_format.space_before=Pt(10)
    p.paragraph_format.space_after=Pt(8)
    p.paragraph_format.keep_with_next=True
    font_run(p.add_run(title),18,True,(26,56,79))
    return p

def subsection(title):
    p=doc.add_paragraph()
    p.paragraph_format.space_before=Pt(7)
    p.paragraph_format.space_after=Pt(4)
    p.paragraph_format.keep_with_next=True
    font_run(p.add_run(title),14,True,(42,76,101))
    return p

def caption(text):
    p=doc.add_paragraph()
    p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before=Pt(3)
    p.paragraph_format.space_after=Pt(7)
    font_run(p.add_run(text),10.5,False,(70,82,92))
    return p

def set_cell_shading(cell, fill):
    tcPr=cell._tc.get_or_add_tcPr()
    shd=OxmlElement('w:shd'); shd.set(qn('w:fill'),fill); tcPr.append(shd)

def add_table(headers, rows, widths=None, fontsize=9.5):
    t=doc.add_table(rows=1, cols=len(headers))
    t.alignment=WD_TABLE_ALIGNMENT.CENTER
    t.style='Table Grid'
    t.autofit=True
    for i,h in enumerate(headers):
        cell=t.rows[0].cells[i]; cell.text=''; cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_shading(cell,'DCE8F1')
        p=cell.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after=Pt(1); p.paragraph_format.space_before=Pt(1)
        font_run(p.add_run(str(h)),fontsize,True,(26,56,79))
    for row in rows:
        cells=t.add_row().cells
        for i,val in enumerate(row):
            cells[i].text=''; cells[i].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p=cells[i].paragraphs[0]
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER if i>0 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after=Pt(1); p.paragraph_format.space_before=Pt(1)
            font_run(p.add_run(str(val)),fontsize)
    if widths:
        for row in t.rows:
            for i,width in enumerate(widths):
                row.cells[i].width=Inches(width)
    doc.add_paragraph().paragraph_format.space_after=Pt(1)
    return t

def add_picture(path, width=5.65):
    p=doc.add_paragraph()
    p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before=Pt(2)
    p.paragraph_format.space_after=Pt(1)
    p.add_run().add_picture(str(path),width=Inches(width))
    return p

# (一) Abstract
section('(一) 摘要')
body_para('船舶軌跡預測可支援航行態勢掌握、港口管理與海上安全。MART 論文指出，若把位置、航速與航向等動態資訊直接合併輸入，模型不易同時掌握各屬性的特性及屬性間關係；因此提出以多維屬性關聯 Transformer 為核心的預測方法，加入 Association Loss（AssLoss）與 Distance Loss（DisLoss），並以 AIS 資料進行長時距軌跡預測。[1]')
body_para('本報告依論文與作者公開程式庫重現 MART 在丹麥海域 Area 1 與北歐海域 Area 2 的主要 Haversine 評估。輸入為 3 小時歷史軌跡，預測最長 15 小時，並比較 5、10、15 小時的平均誤差。Area 1 重現結果為 4.25、8.15、13.81 km；Area 2 為 4.20、9.91、16.63 km。與論文表列值相比，六個時距的絕對差皆不超過 0.60 km，整體趨勢一致。')
body_para('重現範圍以作者倉庫可執行的 MART 主模型及 Haversine 指標為主。作者倉庫沒有論文基線模型的完整程式，也未提供 Fréchet 評估實作；因此本報告不把基線、Fréchet 或消融數值宣稱為本次實際重跑結果。[2]')

# (二) Research problem and related work
section('(二) 研究問題及相關工作')
subsection('1. 研究背景與問題')
body_para('AIS（Automatic Identification System，船舶自動識別系統）紀錄船舶位置與動態資訊，可形成連續的時空軌跡。船舶受航道、交通、天候及操作行為影響，長時距預測的不確定性會隨時間增加。船舶軌跡預測研究已涵蓋歷史 AIS 建模、深度學習方法及相關系統性回顧；只從歷史位置序列學習，仍可能無法充分利用航速、航向與位置變化之間的物理關聯。[3][4][8][9]')
body_para('MART 聚焦兩項問題：第一，如何讓模型保留經緯度、航速與航向各自的表示能力，同時學習它們之間的關聯；第二，如何把離散屬性類別的相對距離納入學習，避免模型只把相鄰與相距很遠的類別視為等距標籤。[1]')
subsection('2. 研究目標與問題')
body_para('本研究重現報告以三個問題為主：',bullet=True)
body_para('RQ1：MART 在兩個 AIS 海域資料集上，是否能重現論文所報告的 5、10、15 小時預測誤差？',bullet=True)
body_para('RQ2：本次重現值與論文值的差距大小及方向為何，兩個海域是否呈現相同趨勢？',bullet=True)
body_para('RQ3：依照作者公開程式碼，本次實驗可以重現哪些結果，哪些比較仍受程式與資料限制？',bullet=True)
subsection('3. 相關方法')
body_para('論文以 seq2seq、seq2seq_attn 與 TrAISformer 作為比較模型，並提出 MART。序列到序列與循環神經網路方法將歷史序列映射成未來序列；注意力機制讓預測端參考不同歷史時刻；AIS Transformer 方法則以自注意力建模序列依賴。MART 延續 Transformer 架構，另外以屬性分流、關聯損失與距離損失處理多維 AIS 特徵。[1][5][6][7]')

# (三) Literature review
section('(三) 文獻探討與回顧')
subsection('1. AIS 船舶軌跡資料')
body_para('論文使用四種動態屬性：緯度、經度、對地航速（SOG）與對地航向（COG）。資料先經前處理與時間間隔整理，再把連續值映射到離散類別。此做法可使分類式預測器輸出各屬性的機率分布，但也會帶來量化誤差。論文採緯經度 0.01° 網格、SOG 每 1 節一類、COG 每 5° 一類。[1]')
subsection('2. 多維屬性關聯與 MART')
body_para('MART 將四種屬性分別嵌入，再由 Transformer 學習時序表示。AssLoss 透過模擬軌跡訓練策略，提供不同動態屬性間關係的學習訊號，例如航速、航向變化與位置移動的相互約束。DisLoss 將屬性類別間的相對距離納入損失，使模型能區別相鄰類別與距離較大的類別。兩項設計分別處理「跨屬性關係」和「同屬性值的距離結構」。')
subsection('3. 預測與評估')
body_para('論文以多次取樣產生可能的未來軌跡，並以 Haversine 距離衡量預測點與實際點的球面距離；另以 Fréchet 距離評估兩條完整軌跡的形狀相似度。本文可取得的作者程式實際評估部分是 Haversine；因此本次比較只報告此指標。誤差單位為公里，數值越低代表預測點離真值越近。[1][2]')

# (四) Methods
section('(四) 研究方法與步驟',page=True)
subsection('1. 資料集')
body_para('實驗使用論文及作者倉庫提供的兩個區域資料集。Area 1 為丹麥海域，Area 2 涵蓋北歐較大範圍。論文資料描述與程式庫檔案統計如下；Area 2 的倉庫分割資料合計比論文敘述少 5 條軌跡，重現依照倉庫資料執行。')
caption('表 1　資料集概況')
add_table(['資料集','期間','地理範圍','軌跡數'],[
 ['Area 1 丹麥海域','2019/01/01–03/31','55.5–58°N；10.3–13°E','論文：13,679'],
 ['Area 2 北歐海域','2023/09/01–2024/02/29','51–60°N；1°W–21.2°E','論文：78,647；倉庫：78,642'],
],fontsize=9.2)
subsection('2. 模型與訓練設定')
body_para('主要設定依作者公開程式與論文參數配置。每筆輸入軌跡使用 18 個時間點，以 10 分鐘間隔代表 3 小時歷史資料；模型向前預測至 15 小時。兩個資料集分別訓練與評估。')
caption('表 2　MART 主要參數與重現環境')
add_table(['項目','設定'],[
 ['輸入／預測','18 點（3 小時）；最長預測 90 點（15 小時）'],
 ['屬性與離散化','緯度、經度、SOG、COG；0.01°、1 節、5°'],
 ['嵌入維度','緯度 256、經度 256、SOG 128、COG 128'],
 ['Transformer','8 層、8 頭注意力；batch size 32'],
 ['最佳化','Adam；學習率 6×10⁻⁴；最多 100 epochs；早停耐心值 10'],
 ['取樣與指標','16 次取樣；Haversine（km）；評估 5／10／15 小時'],
 ['執行環境','Windows；RTX 4060 8 GB；Python 3.11.15；PyTorch 2.16.0+cu132'],
],fontsize=9.2)
subsection('3. 重現流程')
add_picture(flow_path,5.65)
caption('圖 1　資料前處理、MART 訓練與評估流程（依論文及作者程式整理）')
body_para('執行時先準備作者倉庫資料與執行環境，再針對兩個區域訓練 MART。訓練過程依驗證表現選取模型，對測試軌跡進行多次取樣，最後彙整 5、10、15 小時的平均 Haversine 誤差。本次監測器確認兩區主實驗與六個評估值均已完成，整體完成度為 100%。')

# (五) Results
section('(五) 實驗結果',page=True)
subsection('1. 論文基線比較（論文原始值）')
body_para('表 3 摘錄論文表 2 的 Haversine 結果，僅用於理解 MART 在原論文中的相對表現。這些 seq2seq、seq2seq_attn 與 TrAISformer 數值是論文公布值，並非本次重新訓練結果；作者公開倉庫不含上述基線實作。[1][2]')
caption('表 3　論文各模型 Haversine 誤差（km；非本次重跑）')
add_table(['模型','Area 1（5／10／15 h）','Area 2（5／10／15 h）'],[
 ['seq2seq','4.43／9.24／15.58','4.83／11.49／19.64'],
 ['seq2seq_attn','4.46／8.93／15.68','4.64／10.72／18.99'],
 ['TrAISformer','5.22／9.76／18.56','4.74／11.40／18.97'],
 ['MART（論文）','4.30／8.07／14.10','4.19／9.57／16.04'],
],fontsize=9.3)
subsection('2. MART 主實驗重現比較')
body_para('表 4 比較論文 MART 與本次重現的數值。相對差以（重現值－論文值）／論文值計算；負值表示本次誤差較低，正值表示較高。所有時距的絕對差小於 0.60 km。Area 1 在 5 小時及 15 小時略低於論文值，10 小時略高；Area 2 三個時距均略高，且差距隨預測時距增加。')
caption('表 4　MART Haversine 誤差比較（km）')
rows=[]
vals=[('Area 1','5 h',4.30,4.250481128692627),('Area 1','10 h',8.07,8.150225639343262),('Area 1','15 h',14.10,13.807677268981934),('Area 2','5 h',4.19,4.201902389526367),('Area 2','10 h',9.57,9.910782814025879),('Area 2','15 h',16.04,16.631593704223633)]
for area,h,p,r in vals:
    diff=abs(r-p); pct=(r-p)/p*100
    rows.append([area,h,f'{p:.2f}',f'{r:.2f}',f'{diff:.2f}',f'{pct:+.2f}%'])
add_table(['海域','時距','論文','重現','絕對差','相對差'],rows,fontsize=9.0)
add_picture(chart_path,5.65)
caption('圖 2　論文與本次重現結果；數值越低越好')
subsection('3. 結果分析')
body_para('第一，兩區重現值均維持隨預測時距增加而誤差上升的趨勢，與長時距預測逐步累積不確定性的特性一致。第二，六筆結果與論文相差 0.01–0.59 km，近似重現論文主要數值；Area 2 的 15 小時差距最大，重現值高 0.59 km（約 3.69%）。第三，Area 1 的重現值在 15 小時低 0.29 km（約 2.07%），顯示差異方向並非所有區域都一致。')
body_para('本次只確認 MART Haversine 主實驗。論文的基線比較、Fréchet 指標及三組消融實驗未由本次倉庫版本實際執行。重現與論文間的細小差異可能來自取樣隨機性、訓練停止輪數、軟硬體套件差異，以及 Area 2 倉庫資料量與論文敘述相差 5 條；目前結果不足以將差異歸因於單一因素。')
subsection('4. 重現完整度與限制')
body_para('已完成：Area 1 與 Area 2 的 MART 訓練及 Haversine 評估、5／10／15 小時六筆結果的彙整與論文對照。未完成於本次重現：seq2seq、seq2seq_attn、TrAISformer 基線；Fréchet 評估；只使用 DisLoss、只使用 AssLoss、關閉兩項損失的三種消融設定。這些項目只能引用論文原始結果，不能視為本次實驗數據。')

# (六) Conclusion
section('(六) 結論',page=True)
body_para('本報告依 MART 論文與作者 GitHub 程式，完成兩個 AIS 海域的 MART 主模型重現。Area 1 的 5、10、15 小時 Haversine 誤差為 4.25、8.15、13.81 km；Area 2 為 4.20、9.91、16.63 km。對照論文公布值，最大絕對差約 0.59 km，兩區皆呈現預測時距越長、誤差越大的趨勢。')
body_para('結果支持 MART 主實驗在目前環境下可重現到接近論文數值的程度，但不等同於完整重現論文所有比較。主要限制是基線模型及 Fréchet 評估程式缺席，且 Area 2 資料筆數與論文報告略有差異。後續若取得完整基線程式、固定資料版本與隨機種子，可補做公平基線比較、Fréchet 評估及三組消融實驗，並以多次重跑報告平均值與標準差。')
body_para('整體而言，MART 的多維屬性建模思路與本次主要數值重現結果相符；後續研究可進一步評估資料切分、隨機取樣和地理區域差異對長時距預測穩定性的影響。')

# (七) References
section('(七) 參考文獻',page=True)
refs=[
'[1] S. Zhao, W. Guo, and Y. Liu, “MART: Ship Trajectory Prediction Model Based on Multi-Dimensional Attribute Association of Trajectory Points,” ISPRS International Journal of Geo-Information, vol. 14, no. 9, article 345, 2025. doi: 10.3390/ijgi14090345.',
'[2] S. Zhao et al., “MART: Ship Trajectory Prediction Model Based on Multi-Dimensional Attribute Association of Trajectory Points,” GitHub repository, commit f092a46. https://github.com/sgxzz1/MART.',
'[3] E. Tu, G. Zhang, S. Mao, L. Rachmawati, and G.-B. Huang, “Modeling Historical AIS Data for Vessel Path Prediction: A Comprehensive Treatment,” arXiv:2001.01592, 2020.',
'[4] X. Zhang, X. Fu, Z. Xiao, H. Xu, and Z. Qin, “Vessel Trajectory Prediction in Maritime Transportation: Current Approaches and Beyond,” IEEE Transactions on Intelligent Transportation Systems, vol. 23, pp. 19980–19998, 2022.',
'[5] N. Forti, L. M. Millefiori, P. Braca, and P. Willett, “Prediction of Vessel Trajectories from AIS Data via Sequence-to-Sequence Recurrent Neural Networks,” in Proc. IEEE ICASSP, 2020, pp. 8936–8940.',
'[6] S. Capobianco, L. M. Millefiori, N. Forti, P. Braca, and P. Willett, “Deep Learning Methods for Vessel Trajectory Prediction Based on Recurrent Neural Networks,” IEEE Transactions on Aerospace and Electronic Systems, vol. 57, pp. 4329–4346, 2021.',
'[7] D. Nguyen and R. Fablet, “A Transformer Network with Sparse Augmented Data Representation and Cross Entropy Loss for AIS-Based Vessel Trajectory Prediction,” IEEE Access, vol. 12, pp. 21596–21609, 2024.',
'[8] H. Li, H. Jiao, and Z. Yang, “Ship Trajectory Prediction Based on Machine Learning and Deep Learning: A Systematic Review and Methods Analysis,” Engineering Applications of Artificial Intelligence, vol. 126, article 107062, 2023.',
'[9] J. Bi, H. Cheng, W. Zhang, K. Bao, and P. Wang, “Artificial Intelligence in Ship Trajectory Prediction,” Journal of Marine Science and Engineering, vol. 12, article 769, 2024.'
]
for r in refs:
    p=doc.add_paragraph()
    p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent=Inches(0.28)
    p.paragraph_format.first_line_indent=Inches(-0.28)
    p.paragraph_format.space_after=Pt(8)
    p.paragraph_format.line_spacing=1.2
    font_run(p.add_run(r),10.8)

# Keep original A4 and section layout; set document metadata.
doc.core_properties.title='MART 論文研究與實驗結果重現期末報告'
doc.core_properties.subject='MART 船舶軌跡預測論文與實驗重現比較'
doc.core_properties.author='國立高雄科技大學 海事資訊科技系'
doc.core_properties.keywords='MART, AIS, 船舶軌跡預測, 實驗重現'

doc.save(str(OUT))
print(f'SAVED {OUT}')
print(f'SIZE {OUT.stat().st_size}')
print(f'PARAGRAPHS {len(doc.paragraphs)} TABLES {len(doc.tables)} SECTIONS {len(doc.sections)}')
