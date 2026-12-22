# -*- coding: utf-8 -*-
"""Build from the retained DNU template with python-docx 1.2 and audit the saved OOXML."""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
import sys,re,hashlib
from datetime import datetime, timezone
from urllib.parse import unquote
from lxml import etree as ET
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt,Cm
from docx.enum.style import WD_STYLE_TYPE as ST
from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.text.paragraph import Paragraph

root=Path.cwd()
if not (root/'docs/review_nghien_cuu_2026.md').exists():root=Path(__file__).resolve().parent.parent
src=root/'docs/review_nghien_cuu_2026.md'
out=src.with_name('Review_Nghien_Cuu_STREAKFIT_2026.docx')
ref=root/'De_cuong_Do_an_tot_nghiep_LeNgocMinh.docx'
font='Times New Roman'
black='000000'
W=lambda s:qn('w:'+s)
def child(el,tag,**attrs):
 n=OxmlElement('w:'+tag)
 for k,v in attrs.items():n.set(W(k),str(v))
 el.append(n)
 return n
def rm(n):
 n.getparent().remove(n)
def mono(r):
 for x in r.findall(W('rFonts'))+r.findall(W('color')):rm(x)
 f=child(r,'rFonts',ascii=font,hAnsi=font,cs=font,eastAsia=font)
 r.insert(int(r.find(W('rStyle')) is not None),f)
 c=child(r,'color',val=black)
 for i,x in enumerate(r):
  if ET.QName(x).localname in ('spacing','w','kern','position','sz','szCs','highlight','u','shd','vertAlign','lang','noProofX'):
   r.insert(i,c);break
def style(name,size=13,bold=False,italic=False,align=0,line=1.0,before=0,after=0,keep=False):
 st=d.styles[name] if name in d.styles else d.styles.add_style(name,ST.PARAGRAPH)
 el=st.element
 for e in list(el):
  if e.tag in [W('pPr'),W('rPr'),W('semiHidden')]:rm(e)
 if name!='Normal':st.base_style=d.styles['Normal']
 st.font.size=Pt(size);st.font.bold=bold;st.font.italic=italic
 p=st.paragraph_format;p.alignment=align;p.line_spacing=line;p.space_before=Pt(before);p.space_after=Pt(after)
 p.keep_together=keep;p.keep_with_next=keep;p.widow_control=True
 return st
def field(p,code):
 child(p.add_run()._r,'fldChar',fldCharType='begin')
 n=child(p.add_run()._r,'instrText');n.set(qn('xml:space'),'preserve');n.text=' '+code+' '
 child(p.add_run()._r,'fldChar',fldCharType='separate')
def end(p):child(p.add_run()._r,'fldChar',fldCharType='end')
def line(p,edge,space=4):
 pr=p._p.get_or_add_pPr()
 bd=child(pr,'pBdr')
 pr.insert(1 if pr.find(W('pStyle')) is not None else 0,bd)
 child(bd,edge,val='single',sz=5,space=space,color=black)
def setup():
 ps=d.paragraphs
 en=ps[17].text.split(': ',1)[1].rstrip('.')
 for e in list(d._element.body)[12:-1]:rm(e)
 for i in [9,10]:rm(ps[i]._p)
 for s in list(d.styles):
  if s.type==ST.TABLE and s.style_id not in ('TableNormal','TableGrid'):s.delete()
 for name in ('Normal','Body Text','List','List Paragraph','List Bullet','List Number'):
  style(name,13,False,False,3,1.35,0,6)
 for i in range(1,10):
  st=style('Heading '+str(i),13,True,i==3,0,1.2,12 if i==1 else 8,6 if i==1 else 4,True)
  child(st.element.find(W('pPr')),'outlineLvl',val=i-1)
 style('Title',16,True,False,1,1.15,6,14,True)
 style('Subtitle',13,False,True,1,1.15,0,32)
 style('Caption',12,False,False,1,1.1,8,6,True)
 style('Table text',11.5)
 style('Header',10.5,False,True,0,1.0)
 style('Footer',11,False,False,1)
 style('Cover',13,False,False,1,1.15,0,8)
 style('Front',14,True,False,1,1.15,0,12,True)
 style('Bibliography',12,False,False,0,1.25,0,8)
 for name in ['Hyperlink','FollowedHyperlink']:
  st=d.styles[name] if name in d.styles else d.styles.add_style(name,ST.CHARACTER)
  st.font.underline=False
 for name in ['TOC 1','TOC 2','TOC 3','Table of Figures']:
  st=style(name,12 if name.startswith('TOC') else 12.5,name=='TOC 1',False,0,1.08,3 if name=='TOC 1' else 0,3 if name.startswith('TOC') else 6)
  if name in ['TOC 2','TOC 3']:st.paragraph_format.left_indent=Cm(.55)
  st.paragraph_format.tab_stops.add_tab_stop(Cm(15.94),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS)
 for i in [0,1,2,4,5,6,7,8,11]:ps[i].style='Cover'
 ps[3].clear();ps[3].style='Title'
 ps[3].add_run('BÁO CÁO TỔNG QUAN NGHIÊN CỨU\nVÀ ĐỀ XUẤT THỰC NGHIỆM')
 ps[4].paragraph_format.space_after=Pt(9)
 p=ps[5].insert_paragraph_before(en,'Subtitle');p.paragraph_format.left_indent=Cm(1.4);p.paragraph_format.right_indent=Cm(1.4)
 ps[11].paragraph_format.space_before=Pt(100)
 secnum=child(d.sections[0]._sectPr,'pgNumType',start=0)
 d.sections[0]._sectPr.find(W('cols')).addprevious(secnum)
 sec=d.sections[0];sec.different_first_page_header_footer=True
 sec._sectPr.find(W('pgBorders')).set(W('display'),'firstPage')
 # Preserve the original graphic and apply Word's native bilevel effect.
 for b in ps[2]._p.iter(qn('a:blip')):
  fx=OxmlElement('a:biLevel');fx.set('thresh','88000');b.insert(0,fx)
 p=sec.header.paragraphs[0];p.style='Header'
 p.paragraph_format.tab_stops.add_tab_stop(Cm(15.95),WD_TAB_ALIGNMENT.RIGHT)
 p.add_run('STREAK.FIT\tTổng quan nghiên cứu và đề xuất thực nghiệm')
 line(p,'bottom')
 for n in list(d.settings.element.findall(W('updateFields'))):rm(n)
 n=child(d.settings.element,'updateFields',val='true')
 before=d.settings.element.find(W('footnotePr'))
 if before is not None:before.addprevious(n)
 cp=d.core_properties;cp.created=cp.modified=datetime.now(timezone.utc);cp.comments='';cp.revision=1;cp.author='Lê Ngọc Minh';cp.title='STREAK.FIT | Tổng quan nghiên cứu và đề xuất thực nghiệm';cp.subject=ps[4].text[12:];cp.keywords='STREAK.FIT, CFRep, ước lượng tư thế, đánh giá kỹ thuật';cp.last_modified_by='Lê Ngọc Minh'
def para(s='',st='Normal',br=False):
 p=d.add_paragraph(style=st)
 if br:p.paragraph_format.page_break_before=True
 if st=='Normal':p.paragraph_format.first_line_indent=Cm(1)
 rich(p,s)
 return p
def rich(p,s):
 for j,txt in enumerate(s.replace(chr(96),'').split('**')):
  if txt:
   r=p.add_run(txt)
   if j%2:r.bold=True
def toc(entries,code,table=False):
 for i,(n,s,page) in enumerate(entries):
  p=para('', 'Table of Figures' if table else 'TOC '+str(n))
  if not i:field(p,code)
  p.add_run(s+'\t'+str(page-1))
 end(p)
def table(rows,k):
 title,widths=caps[k-1]
 p=para('','Caption');p.paragraph_format.keep_with_next=True
 p.add_run('Bảng ').bold=True;field(p,'SEQ Bảng \\* ARABIC');p.add_run(str(k)).bold=True;end(p)
 p.add_run('. ').bold=True;p.add_run(title)
 tbl=d.add_table(rows=len(rows),cols=len(widths));tbl.autofit=False;tbl.alignment=1
 pr=tbl._tbl.tblPr
 for n in list(pr):
  if n.tag!=W('tblW'):rm(n)
 w=pr.find(W('tblW'));w.set(W('type'),'dxa');w.set(W('w'),'9060')
 child(pr,'jc',val='center')
 borders=child(pr,'tblBorders')
 for name in ['top','left','bottom','right','insideH','insideV']:
  outer=name in ('top','bottom')
  child(borders,name,val='single',sz=7 if outer else 4,color=black if outer else 'BFBFBF')
 child(pr,'tblLayout',type='fixed')
 mar=child(pr,'tblCellMar')
 for side in ('top','left','bottom','right'):child(mar,side,w=(60 if k in (2,3,4,5) else 85) if side in ('top','bottom') else 85,type='dxa')
 lengths=[round(x*9060/sum(widths)) for x in widths]
 for c,b in zip(tbl.columns,lengths):c.width=Pt(b/20)
 for i,(row,vals) in enumerate(zip(tbl.rows,rows)):
  assert len(vals)==len(lengths)
  tr=row._tr.get_or_add_trPr();child(tr,'cantSplit')
  if not i:child(tr,'tblHeader')
  for j,(c,v) in enumerate(zip(row.cells,vals)):
   c.width=Pt(lengths[j]/20)
   if not i:child(c._tc.get_or_add_tcPr(),'shd',val='clear',fill='E8E8E8')
   c.vertical_alignment=1
   p=c.paragraphs[0];p.style='Table text';p.alignment=1 if not i or (j==0 and k in (4,5)) or v=='†' else 0
   if not i:p.paragraph_format.keep_with_next=True
   rich(p,v)
   for r in p.runs:
    if not i:r.bold=True
    if k in (2,3,4,5,10):r.font.size=Pt(11)
caps=[
('Xử lý video từ xa và trên máy cá nhân',[3.1,5.6,7.3]),
('Phân biệt Fitness-AQA và FitAQA',[3.1,6.3,6.6]),
('Dữ liệu, phương pháp và đầu ra của 11 nguồn',[3.25,4.25,4.55,3.95]),
('Đơn vị nhãn, cách chia tập và độ đo',[1.35,2.95,2.4,5,4.3]),
('Giới hạn và khả năng áp dụng cho STREAK.FIT',[1.55,6.8,7.65]),
('Các bộ mốc cơ thể và câu hỏi về chuyển động chi trên',[3.8,5.6,6.6]),
('Phát hiện, độ phủ và đồng thuận trên 15 video Squat',[5.2,5.45,5.35]),
('Ba phương pháp phát hiện lỗi trên cùng tập lần lặp',[3.6,7.15,5.25]),
('Thiết kế thu thập và phạm vi suy luận của tập A và B',[2.9,7.1,6]),
('Câu hỏi thực nghiệm và các bảng dự kiến trong Chương 4',[4.05,5.9,6.05]),
('Tiến độ thực hiện đến ngày 08/03/2027',[4.8,11.2]),
('Bốn quyết định cần xin ý kiến giảng viên hướng dẫn',[7,9])]

raw=src.read_text(encoding='utf-8-sig')
pattern=r'\[([^\]]+)\]\(([^)]+)\)'
links=re.findall(pattern,raw)
assert len(links)==37
def url(i):
 u=links[i][1]
 if u.startswith('https://'):return u
 fn,_,frag=unquote(u).partition('#')
 path=(src.parent/fn).resolve()
 assert path.is_file()
 return path.relative_to(root).as_posix() + (', dòng '+frag[1:] if frag else '')
def paper(i,a,b):
 return f'{a}, “{links[i][0]},” {b}. '+url(i)
def online(i,s):
 return s+'. [Trực tuyến]. '+url(i)+' (truy cập tháng 12/2026).'
def local(s,*indices):
 return 'STREAK.FIT, “'+s+'”, tài liệu dự án, 2026. '+' và '.join(url(i) for i in indices)
refs=[
paper(0,'V. Bazarevsky, I. Grishchenko, K. Raveendran, T. Zhu, F. Zhang và M. Grundmann','arXiv:2006.10204, 2020')+' (toàn văn tại '+url(1)+').',
paper(2,'T. Jiang, X. Xie và Y. Li','arXiv:2407.08634, 2024'),
paper(3,'D. Dwibedi, Y. Aytar, J. Tompson, P. Sermanet và A. Zisserman','trong Proc. IEEE/CVF CVPR, 2020, tr. 10387–10396') ,
paper(5,'H. Hu, S. Dong, Y. Zhao, D. Lian, Z. Li và S. Gao','trong Proc. IEEE/CVF CVPR, 2022'),
paper(6,'S. Chen và R. R. Yang','arXiv:2006.11718, 2020')+' (toàn văn tại '+url(7)+').',
paper(8,'P. Parmar, A. Gharat và H. Rhodin','trong Proc. ECCV, 2022, arXiv:2202.14019')+' (toàn văn tại '+url(9)+').',
online(10,'lc-leonardo, “CFRep,” GitHub, bộ dữ liệu và hướng dẫn gán nhãn'),
paper(11,'G. Ke, Q. Meng, T. Finley, T. Wang, W. Chen, W. Ma, Q. Ye và T.-Y. Liu','Advances in Neural Information Processing Systems, tập 30, 2017'),
'D. Dwibedi, “RepNet: Counting Repetitions in Videos,” Google Research, 2020. '+url(4),
online(12,'Voxel51, “QEVD-FIT-COACH-Benchmark Dataset Card,” Hugging Face Datasets'),
local('Báo cáo thực nghiệm và kiểm chứng hệ thống v2.2',13),
online(14,'Qualcomm AI Research, “Qualcomm Exercise Video Dataset (QEVD),” Qualcomm Developer'),
online(15,'anonymousatom, “PushUpBench,” Hugging Face Datasets'),
online(16,'Kelly0510, “FitAQA,” Hugging Face Datasets, 2026'),
'K. Zheng, K. Wang, X. Zhu, Q. Yang, C. Guo và J. Wu, “FitAQA: A Benchmark of Fitness Action Quality Assessment for Multimodal Large Language Models,” arXiv:2608.08736, 2026. '+url(17),
online(18,'Google AI Edge, “Pose Landmarker,” MediaPipe'),
online(19,'Google AI Edge, “Holistic Landmarker,” MediaPipe'),
online(20,'Google AI Edge, “Hand Landmarker,” MediaPipe'),
online(21,'jin-s13, “COCO-WholeBody,” GitHub, tài liệu kèm công trình Whole-Body Human Pose Estimation in the Wild, ECCV, 2020'),
local('Bảng 4.1 và biên bản bàn giao',22,23),
local('Đối chiếu Squat với CFRep ở mốc trước',24),
local('Bảng 4.4 về đối chứng trên đoạn Push-up',25),
local('Xác thực lõi STREAK.FIT và cải tiến neo cổ tay',26),
local('Nhật ký camera giả ở độ phân giải 640 × 360',27),
local('Các điểm cuối dịch vụ lịch tập',28),
local('Mã huấn luyện bộ phân loại lỗi',29,30),
local('Phân tích chống đẩy và neo cổ tay',31),
local('Kế hoạch chỉnh sửa và nội dung chốt đề cương',32),
local('Sổ tay quay điện thoại và gán nhãn',33),
local('Kế hoạch điều hành đồ án tốt nghiệp 2026–2027',34),
local('Ghi chú trao đổi ngày 16/12',35),
local('Chương 4 – Kết quả sơ bộ, chưa nghiệm thu',36)]
mapping=[1,1,2,3,3,4,5,5,6,6,7,8,9,10,11,12,13,14,15,16,17,18,19,19,20,21,22,23,24,25,25,26,27,28,29,30,31]
def convert(m):
 i=links.index(m.groups())
 label={12:'Thẻ dữ liệu của Voxel51',15:'PushUpBench',16:'Bộ dữ liệu FitAQA',17:'bài báo của Zheng và cộng sự (2026)',23:'biên bản bàn giao',29:'train_core_form.py'}.get(i,m[1])
 if i<12 or i in (22,29):return label
 return label+' ['+str(mapping[i])+']'
md=re.sub(pattern,convert,raw)
md=md.replace('Dấu **★** chỉ năm nguồn Minh cần đọc sâu trong tuần này, gồm **1, 5, 6, 7, 8**.', 'Năm nguồn ưu tiên đọc sâu trong tuần này là [1], [5], [6], [7] và [8].').replace(' ★ ',' ').replace('có dấu ★','ưu tiên')
md=md.replace('Bảng 1 và 2 là hai phần của cùng ma trận, nối bằng mã nguồn ở mục 2–3.', 'Các bảng 3–5 dùng chung mã nguồn ở mục 2–3. HF1, HF2 và HF3 lần lượt chỉ QEVD, PushUpBench và FitAQA.').replace('Các liên kết học thuật nằm tại từng mục 2–4 để đối chiếu trực tiếp.', 'Các tài liệu trích dẫn ở mục 2–4 được liệt kê trong mục 9.')
md=md.replace('[Cần bổ sung sau khi đọc chi tiết bài gốc]', 'cần bổ sung sau khi đọc chi tiết bài gốc',1).replace('[Cần bổ sung sau khi đọc chi tiết bài gốc]','†').replace('[Cần GVHD xác nhận tên mô hình hoặc sơ đồ]','Cần GVHD xác nhận tên mô hình hoặc sơ đồ').replace('giữ 33 pose','giữ 33 mốc tư thế').replace('33 mốc pose','33 mốc tư thế')
md=md.replace('Ba trục GVHD yêu cầu','Ba trục so sánh theo yêu cầu của giảng viên hướng dẫn').replace('### 1.2. Triển khai online và offline/local','### 1.2. Xử lý từ xa và xử lý cục bộ')
md=md.replace('bộ lọc giảm dao động, FSM','bộ lọc giảm dao động, máy trạng thái hữu hạn (FSM)').replace('dù vẫn dùng FSM','dù vẫn dùng máy trạng thái hữu hạn (FSM)').replace('Bảng 4.1 v2.2','Bảng 4.1 của báo cáo v2.2')
md=md.replace('**[7] Kho dữ liệu lc-leonardo/CFRep.**','**[7] Kho dữ liệu CFRep.**')
# Table and heading page caches are reconciled with the local preview.
hp=[4,4,4,5,5,6,7,7,7,7,8,8,9,10,11,11,11,12,12,12,13,14,14,15,15,15,16,17]
tp=[4,7,8,9,10,10,11,12,13,14,15,15]
# Keep all three comparison tables and move the discussion next to the relevant measures.
def revise(blocks):
 def locate(prefix):return next(i for i,x in enumerate(blocks) if x.startswith(prefix))
 def edit(prefix,text):blocks[locate(prefix)]=text
 edit('Mục đích khảo sát', 'Quy mô thực nghiệm phụ thuộc số tệp đã chạy trong tập gốc.')
 edit('Thẻ dữ liệu của Voxel51','Voxel51 [9] mô tả 74 phiên, mỗi phiên ghi một người tập nhiều bài. Các mốc chuyển bài, đếm, khích lệ và nhận xét có nhãn thời gian. Tên tập trên Hub không quyết định cách chia tập huấn luyện và kiểm thử của đồ án.')
 edit('Một câu chuyển','Lời báo chuyển sang Push-up giúp tìm đoạn cần xem nhưng có thể lệch thời điểm duỗi khuỷu. Theo báo cáo v2.2 [10], cần xem hình, ghi biên từng rep và kiểm tra độc lập. Đoạn đã dùng tìm lỗi chỉ phục vụ chẩn đoán. Cần kiểm tra điều kiện của Qualcomm [11] trước khi tái sử dụng video.')
 edit('PushUpBench [12]', 'PushUpBench [12] đánh giá khả năng đếm nhiều động tác của mô hình thị giác–ngôn ngữ. Trường count có thể chứa nhiều đáp án. Hai cờ fuzzy_action và complex_action lần lượt chỉ biên mơ hồ và động tác phức hợp.')
 edit('Ứng dụng phù hợp','Dùng tập này để rà biến thể, nhầm lẫn bài và biên khó xác định. Công bố cách so với mọi số đếm hợp lệ, tránh chỉ chọn số đầu. F1 sự kiện cần mốc thời gian riêng. Tên bài chưa cho biết kỹ thuật từng rep.')
 edit('Bộ dữ liệu FitAQA','FitAQA [13], [14] kiểm tra khả năng quan sát, phán xét và định vị lỗi theo thời gian của mô hình đa phương thức. Bản phát hành chỉ gồm chú thích và hướng dẫn xử lý. Video gốc thuộc QEVD, EgoExo-Fitness, Kinetics-700 và UCF101.')
 edit('**Kiểm tra chồng lặp.', '**Kiểm tra chồng lặp.** FitAQA có thể dùng lại QEVD. Đối chiếu nguồn, phiên, thời gian và mã băm để tránh tính hai bản cắt của cùng một rep là hai kiểm thử độc lập.')
 edit('Trong phạm vi các nguồn','Các nguồn đã khảo sát chưa đủ để đánh giá đồng thời việc tự động phân đoạn video tại nhà, chấm đa nhãn có quyền từ chối, thử trên người mới và đo chi phí cục bộ. Khoảng trống này chưa đủ để khẳng định tính mới trên toàn lĩnh vực.')
 edit('Trong server/app.py','Bốn điểm cuối của dịch vụ lịch tập trong server/app.py [24] trả HTTP 410, gồm /api/plans/select, /api/plans/select-day, /api/end-workout và /api/user/workout-history. Cần kiểm tra toàn bộ luồng lịch trước khi dùng làm bằng chứng sản phẩm.')
 edit('Ví dụ, hệ thống có thể','Một rep đạt chuẩn thi đấu vẫn có thể bị cảnh báo nghiêng thân. Cần xem lại hình và tiêu chí để phân xử. Tệp CSV cũ [20] ghi 42/111, không thể giải thích từng bất đồng của lượt 44/113.')
 edit('Trên **một đoạn QEVD', 'Trên **một đoạn QEVD Push-up** từ giây 83 đến 100,3, cả năm cấu hình [21] đều bỏ sót **8/8** rep. Thử nghiệm neo cổ tay khác [22] giữ được tám rep. Cần đối chiếu mã tệp, khoảng cắt, hướng xoay, cách tái dùng mốc, tần số lấy mẫu và diễn tiến FSM. Nếu chưa tách được chu kỳ, bộ phân loại không có rep để sửa.')
 edit('Nhật ký camera giả', 'Camera giả [23] trên Chrome ở 640 × 360, phát nửa tốc độ, đạt **5,3 FPS**, bỏ 142 khung. Độ trễ trung vị là 143 ms, P95 là 246,6 ms. Trung vị inference_ms đạt **113,71 ms**, math_ms đạt **1,03 ms**. Không thể cộng các trung vị thành phần để suy ra trung vị toàn hệ thống. Cần đo suy luận, hàng đợi và truyền khung hình trên webcam thật.')
 edit('**Phiếu đọc sâu.', '**Phiếu đọc sâu.** Với mỗi nguồn ưu tiên, ghi phiên bản, trang hoặc mục, cách lấy mẫu, đơn vị nhãn, cách tách người, công thức độ đo và giới hạn chuyển giao. Với [7], ghi phiên bản kho và tệp nhãn thay cho số trang.')
 units=blocks.pop(locate('**Đơn vị độc lập.'))
 obo=blocks.pop(locate('Lưu ý khi đọc'))
 j=locate('| Mã | Hạn chế')
 blocks[j:j]=[obo,units]
 for i,block in enumerate(blocks):
  blocks[i]=re.sub(r'\[(\d+)\]',lambda m:f'[{int(m[1])+1}]' if int(m[1])>=9 else m[0],block)
 blocks[locate('**Phiếu đọc sâu.')]+=' Có thể xem minh họa về RepNet trong [9].'
 return blocks
def build():
 global d
 assert hashlib.sha256(ref.read_bytes()).hexdigest()=='8a1db2982e8b2a5fcb03cfaac3dbd7d2e7fb76bc3fbd15c30dfa358e3d5200a5'
 d=Document(BytesIO(ref.read_bytes()));setup()
 blocks=[s.strip() for s in md.split('\n\n') if s.strip() and not s.startswith('<div')]
 blocks=revise(blocks)
 blocks.append('## 9. Tài liệu tham khảo')
 heads=[(2 if s.startswith('###') else 1,s[4:] if s.startswith('###') else s[3:].upper()) for s in blocks if s.startswith('##')]
 assert len(heads)==len(hp),heads
 para('MỤC LỤC','Front',True)
 toc([(n,s,page) for (n,s),page in zip(heads,hp)],'TOC \\o "1-2" \\u')
 p=para('Để cập nhật mục lục và danh mục bảng trong Word, nhấn Ctrl+A rồi F9.','Header')
 p.paragraph_format.space_before=Pt(12)
 para('DANH MỤC BẢNG BIỂU','Front',True)
 toc([(1,f'Bảng {k}. {s}',tp[k-1]) for k,(s,_) in enumerate(caps,1)],'TOC \\c "Bảng"',True)
 p=para('TÓM TẮT','Front');p.paragraph_format.space_before=Pt(30);line(p,'top',8)
 p=para(blocks[2].split('** ')[1]);p.paragraph_format.first_line_indent=Cm(0)
 p=para(blocks[3].replace('**Từ khóa** · ','**TỪ KHÓA**   '));p.paragraph_format.first_line_indent=Cm(0);line(p,'bottom',7)
 p=para('Bản chuẩn bị ngày 21/12/2026 cho buổi trao đổi tuần 28/12/2026.\nHạn hoàn thành đồ án ngày 08/03/2027.','Header');p.paragraph_format.space_before=Pt(18)
 hi=k=0
 for b in blocks[4:]:
  if b.startswith('##'):
   n,s=heads[hi];hi+=1
   p=para(s,'Heading '+str(n),s.split()[0] in ('1.','2.','2.2.','3.','4.','4.2.','5.','6.','7.','7.2.','8.2.','9.'))
   p.paragraph_format.keep_with_next=True
  elif b.startswith('|'):
   k+=1
   rows=[[x.strip() for x in l.strip('|').split('|')] for i,l in enumerate(b.splitlines()) if i!=1]
   table(rows,k)
   if k==5:d.paragraphs[-1].paragraph_format.page_break_before=True
  elif b.startswith('**Nếu thầy'):
   p=para(b.strip('*'),'Heading 3');p.paragraph_format.keep_with_next=True
  elif b.startswith('> '):
   p=para('“'+b[2:]+'”');p.paragraph_format.first_line_indent=Cm(0);p.paragraph_format.left_indent=Cm(.65)
  else:
   if b.startswith('**['):
    b=re.sub(r', arXiv:\d+\.\d+\.', '.', b)
       
   if b.startswith('**[') and not b.startswith('**[7]'):
    idx=int(b[3])
    title=links[[0,2,3,5,6,8,10,11][idx-1]][0]
    short=['BlazePose','RTMW','RepNet','TransRAC','Pose Trainer','Fitness-AQA','CFRep','LightGBM'][idx-1]
    b=b.replace(title+'. ','').replace('.** ', ' – '+short+'.** ',1)
   b=b.replace('Công trình giới thiệu **Fitness-AQA**, gồm','Bộ dữ liệu gồm').replace('RepNet tổng hợp chuỗi','Mô hình tổng hợp chuỗi')
   p=para(b,br=b.startswith('**Thăm dò'))
   if b.startswith('**'):p.paragraph_format.first_line_indent=Cm(0)
   prev=p._p.getprevious()
   if prev.tag==W('tbl'):p.paragraph_format.space_before=Pt(7)
 assert k==12
 for i,entry in enumerate(refs,1):
  p=para('','Bibliography',i in (9,20))
  pf=p.paragraph_format;pf.left_indent=Cm(.94);pf.first_line_indent=Cm(-.94);pf.tab_stops.add_tab_stop(Cm(.94))
  pf.keep_together=True
  p.add_run(f'[{i}]\t')
  for j,v in enumerate(re.split(r'(Proc\. IEEE/CVF CVPR|Proc\. ECCV|Advances in Neural Information Processing Systems|Google Research|Hugging Face Datasets|GitHub)',entry)):
   if v:p.add_run(v).italic=bool(j%2)
 save()

def save():
 buf=BytesIO();d.save(buf)
 baseline=ZipFile(ref);z=ZipFile(buf)
 with ZipFile(out,'w',compression=ZIP_DEFLATED) as target:
  for key in z.namelist():
   content=z.read(key)
   if re.match(r'word/(document|styles|header\d+|footer\d+|numbering|fontTable)\.xml$',key):
    doc=ET.fromstring(content)
    if key=='word/fontTable.xml':
     for el in list(doc):
      if el.get(W('name'))!=font:rm(el)
    if key=='word/styles.xml':
     for el in doc.iter(W('style')):
      if el.find(W('rPr')) is None:child(el,'rPr')
     for e in list(doc.iter(W('pBdr'))):
      rm(e)
    for el in doc.iter(W('r')):
     if el.find(W('rPr')) is None:el.insert(0,OxmlElement('w:rPr'))
    for r in doc.iter(W('rPr')):mono(r)
    for n in doc.iter():
     for a in list(n.attrib):
      if 'theme' in ET.QName(a).localname.lower():del n.attrib[a]
     if n.tag==W('color'):n.set(W('val'),black)
     if n.tag==W('rFonts'):
      n.attrib.clear()
      for slot in ('ascii','hAnsi','cs','eastAsia'):n.set(W(slot),font)
     if n.tag==W('shd') and n.get(W('color'))=='auto':n.set(W('color'),black)
     if n.tag==W('shd') and n.get(W('fill')) not in ('D9D9D9','E8E8E8','FFFFFF'):n.set(W('fill'),'FFFFFF')
     if key=='word/styles.xml' and n.get(W('color')):n.set(W('color'),black)
    content=ET.tostring(doc,encoding='UTF-8',xml_declaration=True,standalone=True)
   elif key=='word/theme/theme1.xml':
    doc=ET.fromstring(content)
    for el in doc.iter():
     if 'typeface' in el.attrib:el.set('typeface',font)
     if ET.QName(el).localname in ('accent1','accent2','accent3','accent4','accent5','accent6','hlink','folHlink'):
      for ch in el:ch.set('val',black)
    content=ET.tostring(doc,encoding='UTF-8',xml_declaration=True,standalone=True)
   elif key=='docProps/app.xml':
    content=re.sub(rb'<Pages>\d+</Pages>',b'<Pages>19</Pages>',content)
    for keyname in [b'Words',b'Characters',b'CharactersWithSpaces',b'Lines',b'Paragraphs',b'TotalTime',b'TitlesOfParts',b'HeadingPairs']:
     content=re.sub(b'<'+keyname+b'>.*?</'+keyname+b'>',b'',content,flags=re.S)
   elif key in baseline.namelist() and key not in ('[Content_Types].xml','word/_rels/document.xml.rels','docProps/core.xml','word/settings.xml'):content=baseline.read(key)
   target.writestr(key,content)
def audit():
 z=ZipFile(out)
 assert z.testzip() is None
 ns={'w':W('p')[1:-2]}
 def find(el,s):return el.xpath(s,namespaces=ns)
 errors=dict(color=0,theme=0,font=0,markdown=0,links=0)
 for key in z.namelist():
  if not re.match(r'word/(document|styles|header\d+|footer\d+|numbering)\.xml',key):continue
  doc=ET.fromstring(z.read(key))
  errors['theme']+=len(re.findall(r'w:\w*theme\w*=',z.read(key).decode(),re.I))
  errors['links']+=len(find(doc,'//w:hyperlink'))
  errors['color']+=sum(x.get(W('val'))!=black for x in doc.iter(W('color')))
  errors['font']+=sum(any(n.get(W(slot))!=font for slot in ['ascii','hAnsi','cs','eastAsia']) for n in doc.iter(W('rFonts')))
  for r in find(doc,'//w:style|//w:r'):
   assert r.find('w:rPr/w:color',ns).get(W('val'))=='000000' and r.find('w:rPr/w:rFonts',ns) is not None
  for p in doc.iter(W('p')):
   errors['markdown']+=len(re.findall(r'\*\*|##|<div|\]\(|★|\x60|</?\w+>', ''.join(x.text or '' for x in p.iter(W('t')))))
  if key=='word/document.xml':body=doc
  if key=='word/styles.xml':
   for h in ('Heading1','Heading2','Heading3'):
    assert find(doc,'//w:style[@w:styleId="'+h+'"]/w:pPr/w:keepNext[not(@w:val="0")]')
   for name in ['Normal','Heading1','Heading2','Heading3','Title','Subtitle','ListBullet','ListNumber','Caption','Tabletext','Header','Footer','Hyperlink','FollowedHyperlink']:
    assert find(doc,'//w:style[@w:styleId="'+name+'"]/w:rPr/w:color[@w:val="000000"]')
 print(errors);assert not any(errors.values())
 def on(el,tag):
  f=el.find(tag,ns)
  return f is not None and f.get(W('val'),'1') not in ('0','false','off')
 headings=find(body,'//w:p[w:pPr/w:pStyle[starts-with(@w:val,"Heading")]]')
 assert all(on(p,'w:pPr/w:keepNext') for p in headings)
 tables=find(body,'//w:tbl');rows=find(body,'//w:tr')
 assert len(tables)==12 and all(on(t,'w:tr/w:trPr/w:tblHeader') and on(t.getprevious(),'w:pPr/w:keepNext') for t in tables)
 assert all(on(r,'w:trPr/w:cantSplit') for r in rows)
 assert len(find(body,'//w:instrText[contains(.,"TOC ")]'))==2
 assert len(find(body,'//w:instrText[contains(.,"SEQ ")]'))==len(tables)
 data=' '.join(x.text or '' for x in body.iter(W('t')))
 for token in ('2–3 buổi/tuần','10–12 buổi','48 giờ','5–8 rep/bài','buổi 1–6','buổi 7–8','buổi 9–12','Temporal Test khóa kín','20–24 clip','40–48 clip','32 clip','52–56 clip','72–80 clip'):
  assert token in data,token
 assert not re.search(r'\b(?:60|92) clip|D(?:01|18|22)[–-](?:17|21|30)',data)
 for i in range(len(links)):assert url(i) in data,url(i)
 for s in ('90,00%','44/113','38,94%','73,86%','42/111','1771020471','CNTT 17-02','TS. Lê Trung Hiếu','8/8','5,3 FPS','113,71 ms','1,03 ms','Development of a Computer Vision-Based System for Physical Activity Analysis and Assessment'):assert s in data,s
 assert set(map(int,re.findall(r'\[(\d+)\]',data.split('9. TÀI LIỆU THAM KHẢO')[-2])))==set(range(1,len(refs)+1))
 assert len(find(body,'//w:p[w:pPr/w:pStyle[@w:val="Bibliography"]]'))==len(refs)
 assert len(find(body,'//w:p[w:pPr/w:pStyle[@w:val="Heading1"]]'))==9
 for nm in ('word/media/image1.png','customXml/item1.xml','word/footnotes.xml','word/endnotes.xml'):
  assert z.read(nm)==ZipFile(ref).read(nm)
 print('Headings, tables, rows, references:',len(headings),len(tables),len(rows),len(refs))
 assert Document(out).sections[0].different_first_page_header_footer
 print('PASS',out)
if __name__=='__main__':
 if '--check' not in sys.argv:build()
 audit()

