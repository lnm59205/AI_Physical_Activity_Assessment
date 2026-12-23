# -*- coding: utf-8 -*-
from pathlib import Path
from math import ceil
from zipfile import ZipFile
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from PIL import ImageFont

out = Path(__file__).with_name("Khao_Sat_Bai_Bao_Gan_Day_LeNgocMinh.docx")
urls = [
    "https://arxiv.org/abs/2406.08877",
    "https://arxiv.org/abs/2508.07501",
    "https://arxiv.org/abs/2608.08736",
    "https://arxiv.org/abs/2612.01826",
    "https://huggingface.co/datasets/Kelly0510/FitAQA",
    "https://arxiv.org/abs/2006.11718",
    "https://arxiv.org/abs/2202.14019",
    "https://github.com/lc-leonardo/CFRep",
    "https://huggingface.co/datasets/Voxel51/qualcomm-exercise-video-dataset-benchmark",
    "https://huggingface.co/datasets/anonymousatom/pushupbench",
    "https://kemtai.com/",
    "https://kaiahealth.com/",
    "https://arxiv.org/abs/2006.10204",
    "https://ai.google.dev/edge/mediapipe/solutions/vision/holistic_landmarker",
    "https://github.com/dev-ops-hub/posture-ai-assistant",
    "https://arxiv.org/html/2406.08877v1"
]
d = Document()
d.core_properties.author = "Lê Ngọc Minh"
sec = d.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin = Cm(3)
sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(2)
sec.footer_distance = Cm(1)
font = "Times New Roman"
normal = d.styles["Normal"]
normal.font.name, normal.font.size = font, Pt(13)
normal.paragraph_format.line_spacing = 1.25
normal.paragraph_format.space_after = Pt(0)
foot = sec.footer.paragraphs[0]
foot.alignment = 1
field = OxmlElement("w:fldSimple")
field.set(qn("w:instr"), "PAGE")
foot._p.append(field)
body = []
def para(t, kind="body", links=()):
    head = kind in ("h","sub")
    p = d.add_paragraph(style={"title":"Title","h":"Heading 1","sub":"Heading 2"}.get(kind,"Normal"))
    f = p.paragraph_format
    f.space_before = Pt(5 if head else 0)
    f.space_after = Pt(2 if head else 0)
    f.line_spacing = 1.25
    f.keep_with_next = head or kind in ("title","info")
    f.keep_together = kind != "body"
    f.widow_control = True
    p.alignment = 3 if kind=="body" else 0 if head or links else 1
    if kind=="body":
        f.first_line_indent = Cm(1)
        body.append(len(d.paragraphs)-1)
    size = 13
    def run(txt):
        r = p.add_run(txt)
        r.font.name, r.font.size = font, Pt(size)
        r.bold = head or kind=="title"
        r.font.color.rgb = RGBColor(0,0,0)
        return r
    if kind == "item":
        f.left_indent = Cm(0.45)
        f.first_line_indent = Cm(-0.45)
        p.alignment = 3
        label, detail = t.split(": ", 1)
        run("- " + label + ": ").bold = True
        run(detail)
    else:
        run(t)
    for i,label in links:
        run("  ")
        a = OxmlElement("w:hyperlink")
        a.set(qn("r:id"),p.part.relate_to(urls[i],RT.HYPERLINK,is_external=True))
        r = run(label)
        r.underline = True
        a.append(r._r)
        p._p.append(a)

for name in ("Title","Heading 1","Heading 2"):
    style = d.styles[name]
    style.font.name = font
    style.font.size = Pt(13)
    pr = style.element.get_or_add_pPr()
    for border in pr.findall(qn("w:pBdr")):
        pr.remove(border)
para("Đại học Đại Nam - Khoa CNTT","info")
para("BÁO CÁO KHẢO SÁT CÁC BÀI BÁO NGHIÊN CỨU\nGẦN ĐÂY (2024–2026)","title")
para("SV Lê Ngọc Minh (1771020471, CNTT 17-02) - GVHD TS. Lê Trung Hiếu","info")
para("1. Mở đầu","h")
para("Em đọc bốn bài báo giai đoạn 2024–2026 về đánh giá chất lượng động tác thể chất để cập nhật cách làm cho STREAK.FIT. Điều em muốn tìm hiểu là khi báo người tập làm sai, hệ thống cần đưa ra những gì để họ có thể xem lại và tự sửa.")
para("2. Khảo sát bốn bài báo gần đây","h")
labels = (
    "Bài toán họ giải quyết", "Bộ dữ liệu họ dùng",
    "Mô hình, phương pháp họ dùng", "Kết quả họ đạt được",
    "Hạn chế", "Cách liên hệ vào bài của mình",
)

def paper(title, *details):
    para(title, "sub")
    for label, detail in zip(labels, details, strict=True):
        para(f"{label}: {detail}", "item")

paper("2.1. EgoExo-Fitness (ECCV 2024) [1]",
    "Nhận biết người tập đang làm động tác gì, vào lúc nào và có làm đúng kỹ thuật không khi xem từ hai góc quay.",
    "EgoExo-Fitness có video quay đồng bộ từ camera đeo trên người và camera cố định bên ngoài. Mỗi động tác có mốc thời gian cho từng bước, nhận xét và điểm chất lượng.",
    "GEVFormer đối chiếu hình ảnh trong video với từng yêu cầu kỹ thuật viết bằng lời để xem người tập có làm đúng không.",
    "Ở Bảng 7, GEVFormer đạt điểm F1 trung bình 0,5439, cao hơn các mô hình cơ sở mà nhóm đem ra so sánh.",
    "Khi gộp hai góc quay để huấn luyện, kết quả ở từng góc không phải lúc nào cũng tốt hơn.",
    "Em sẽ thống kê riêng số lần đếm sai ở góc 45° và 90° để xem góc nào dễ bị sót hơn.")

paper("2.2. FormCoach: Lift Smarter, Not Harder (tháng 8/2025) [2]",
    "Giúp người tập ở nhà biết mình làm khác video mẫu ở chỗ nào và cần sửa ra sao.",
    "Chuyên gia nhận xét 1.700 cặp video người tập và video mẫu, gồm 22 bài tập sức mạnh và độ linh hoạt.",
    "Nhóm dùng các mô hình thị giác – ngôn ngữ (VLM) để so sánh hai video rồi chấm tự động lời góp ý theo cùng một bộ tiêu chí.",
    "GPT-4.1 đạt 94,4 điểm về mức độ dễ làm theo của lời nhắc, nhưng chỉ đạt 58,2 điểm về độ chính xác.",
    "Mô hình dễ bỏ sót lỗi khi các khớp bị che hoặc người tập đổi tư thế nhanh, chẳng hạn khi tập burpee.",
    "Em sẽ kiểm tra riêng xem chương trình bắt đúng lỗi chưa rồi mới xét lời nhắc có dễ hiểu không. Nếu không thấy rõ hông, em sẽ tránh nhắc người tập squat sâu thêm.")

paper("2.3. FitAQA (tháng 8/2026, đã được nhận tại AAAI 2027) [3]",
    "Tìm xem mô hình chấm sai vì nhìn nhầm tư thế hay vì áp dụng sai tiêu chí.",
    "FitAQA có 2.219 video và 5.512 mẫu hỏi đáp về 30 bài tập dùng trọng lượng cơ thể. Nhóm cùng chuyên gia chia 38 lỗi thường gặp thành sáu nhóm.",
    "Các mô hình ngôn ngữ lớn đa phương thức được kiểm tra riêng ở ba việc là nhận ra dấu hiệu trên video, xét đúng sai và tìm đoạn xảy ra lỗi.",
    "Khi nhóm cung cấp sẵn thông tin đúng về tư thế, độ chính xác ở bước xét đúng sai tăng rõ rệt.",
    "Các mô hình còn bỏ sót lỗi và khó xác định chính xác lúc lỗi bắt đầu và kết thúc.",
    "Nếu chương trình báo em squat chưa đủ sâu, em sẽ xem lại vị trí hông và gối trên hình trước khi sửa ngưỡng góc.")

paper("2.4. Fit-o3 (tháng 12/2026) [4]",
    "Tự tìm lỗi trong video, chỉ ra lỗi xảy ra lúc nào, ở phần nào trên cơ thể và gợi ý cách sửa.",
    "Nhóm dùng video từ EgoExo-Fitness và QEVD. Mỗi lỗi có mô tả, khoảng thời gian, khung bao vùng cơ thể và lời hướng dẫn sửa.",
    "Nhóm tinh chỉnh VLM có giám sát rồi dùng GRPO. Hàm thưởng GAR xét kết luận đạt hay chưa đạt, thời gian, vùng cơ thể và định dạng câu trả lời.",
    "Fit-o3 vượt các mô hình mã nguồn mở được so sánh khi phải xác định đồng thời thời gian và vùng cơ thể có lỗi. Lời góp ý cũng đạt điểm cao hơn ở hai trong ba tiêu chí.",
    "Dữ liệu đánh giá lấy từ hai bộ video có sẵn nên em chưa biết mô hình làm tốt đến đâu với clip tự quay của nhóm em.",
    "Khi báo võng lưng lúc chống đẩy, em muốn cho người tập xem lại đúng đoạn đó, có đánh dấu vai, hông và cổ chân.")

para("3. Đối chiếu với các nghiên cứu nền tảng và ứng dụng thực tế","h")
para("Pose Trainer (2020) dùng OpenPose để lấy vị trí khớp rồi kiểm tra tư thế bằng luật hình học và thử phân loại từ chuỗi chuyển động [5]. Fitness-AQA (2022) khai thác tính lặp của động tác để học từ video chưa gán nhãn, sau đó tinh chỉnh mô hình để nhận diện lỗi ở ba bài tập tạ [6].")
para("CFRep ghi từng lần tập hợp lệ hoặc không hợp lệ theo luật thi đấu [7]. Một lần squat bị loại có thể do xuống chưa đủ sâu hoặc chưa duỗi hết khi đứng lên. QEVD có lời nhận xét theo thời gian, nhưng lúc người hướng dẫn lên tiếng có thể muộn hơn lúc xảy ra lỗi [8]. PushUpBench dùng để kiểm tra khả năng đếm, có mẫu chấp nhận nhiều đáp án [9]. Vì vậy, em cần xem lại video khi gán nhãn từng lỗi.")
para("Kemtai và Kaia Health cung cấp sản phẩm thương mại. Em chưa thấy hai hãng công bố mã nguồn bộ chấm trên trang giới thiệu [10]. Trong ví dụ dùng MediaPipe trên GitHub [11], chương trình đếm squat theo ngưỡng góc gối. Phần mô tả chưa nêu rõ cách xử lý khi khớp bị che, nên em sẽ kiểm tra riêng trường hợp này.")
para("4. Hướng triển khai cho STREAK.FIT","h")
para("Em vừa thử trên 5 clip Push-up ở máy cá nhân. BlazePose 33 điểm đạt 18,57 FPS, nhanh hơn khoảng 84% so với Holistic 75 điểm (10,11 FPS) [12]. Cả hai đều đếm được tổng cộng 3 lần chống đẩy. Đây mới là kết quả sơ bộ, em chưa đủ căn cứ để so sánh độ chính xác khi chấm tư thế.")
para("Em sẽ tách điều kiện đếm khỏi điều kiện chấm. Khi chống đẩy, nếu vẫn thấy khuỷu gập rồi duỗi đủ một chu kỳ nhưng hông bị che, chương trình vẫn đếm lần đó và ghi “chưa đủ dữ liệu” ở tiêu chí thẳng thân. Em sẽ thống kê cả số lần không chấm được.")
para("Trong 30 ngày, em dự định tự quay 2–3 buổi mỗi tuần và nhờ sáu bạn quay độc lập ở hai góc 90° và 45°. Em sẽ so sánh luật cứng, Logistic Regression và LightGBM trên cùng các lần tập, tách người ở tập kiểm thử khỏi tập huấn luyện. Em xin thầy góp ý thêm về cách gán nhãn khi hai góc quay cho kết quả khác nhau. Phần nhảy theo mẫu có nhạc kiểu Audition em để lại cho hướng mở rộng.")
para("5. Tài liệu tham khảo","h")
refs = [
("EgoExo-Fitness, ECCV 2024.",(0,"arXiv:2406.08877"),(15,"Bảng 7")),
("FormCoach, 2025.",(1,"arXiv:2508.07501")),
("FitAQA, 2026.",(2,"arXiv:2608.08736"),(4,"Dữ liệu trên Hugging Face")),
("Fit-o3, 2026.",(3,"arXiv:2612.01826")),
("Chen và Yang, Pose Trainer, 2020.",(5,"arXiv:2006.11718")),
("Parmar và cộng sự, Fitness-AQA, 2022.",(6,"arXiv:2202.14019")),
("CFRep.",(7,"GitHub · lc-leonardo/CFRep")),
("Qualcomm Exercise Video Dataset.",(8,"QEVD trên Hugging Face")),
("PushUpBench.",(9,"Hugging Face · anonymousatom/pushupbench")),
("Ứng dụng thương mại.",(10,"Kemtai"),(11,"Kaia Health")),
("Ví dụ đếm squat.",(14,"GitHub · dev-ops-hub/posture-ai-assistant")),
("Theo dõi khớp.",(12,"BlazePose, 2020"),(13,"MediaPipe Holistic"))]
for i,(title,*links) in enumerate(refs,1):
    para(f"[{i}] {title}", "ref", links)
d.save(out)

check = Document(out)
sec = check.sections[0]
dims = [round(v.cm,2) for v in (sec.page_width,sec.page_height,sec.left_margin,sec.right_margin,sec.top_margin,sec.bottom_margin)]
assert dims == [21,29.7,3,2,2,2]
ps = check.paragraphs
for i in body:
    p = ps[i]
    assert all(r.font.name==font and r.font.size==Pt(13) for r in p.runs)
    assert round(p.paragraph_format.first_line_indent.cm,2)==1 and p.alignment==3
assert all(p.paragraph_format.line_spacing==1.25 for p in ps)
assert set(urls)=={r.target_ref for r in check.part.rels.values() if r.reltype==RT.HYPERLINK}
with ZipFile(out) as z:
    xml = z.read("word/document.xml").decode("utf8")
    assert 'w:type="page"' not in xml and "TOC " not in xml
texts = ["".join(t.text or "" for t in p._p.iter(qn("w:t"))) for p in ps]
full = "\n".join(texts)
bad = ["giải mã","bức tranh toàn cảnh","chìa khóa","đột phá","hệ sinh thái","tối ưu hóa toàn diện"]
assert not any(x in full.lower() for x in bad)
assert full.count("?")==0 and not any(c in full for c in ["�","á»","áº","Ã","ðŸ"])
assert "Lê Ngọc Minh" in full
from unicodedata import normalize
assert normalize("NFC", full) == full
assert len(check.element.xpath("//w:hyperlink")) == len(set(urls)) == 16
for r in check.element.xpath("//w:r[w:t]"):
    assert r.xpath("./w:rPr/w:sz/@w:val") == ["26"]
    assert r.xpath("./w:rPr/w:rFonts/@w:ascii") == [font]
starts = [i for i,p in enumerate(ps) if p.style.name == "Heading 2"]
assert len(starts) == 4
for n,i in enumerate(starts,1):
    assert texts[i].startswith(f"2.{n}.")
    for j,label in enumerate(labels,1):
        prefix = f"- {label}: "
        assert texts[i+j].startswith(prefix) and texts[i+j][len(prefix):].strip()
assert sum(t.startswith("- ") for t in texts) == 24
print("4 bài × 6 đầu mục, 16 liên kết, Unicode NFC")
print(out, dims, font, "13pt, dấu hỏi",full.count("?"),"từ cấm 0, số từ",len(full.split()),"thân bài",sum(len(texts[i].split()) for i in body))
# Ước tính theo độ rộng glyph và chiều cao dòng, đơn vị 1/2 pt.
height = 0
for i,p in enumerate(ps):
    r = p.runs[0]
    size = int(r.font.size.pt)
    face = ImageFont.truetype("timesbd.ttf" if r.bold else "times.ttf",size*2)
    limit = Cm(16).pt*2
    used = Cm(1).pt*2 if i in body else 0
    lines = 1
    for word in texts[i].split():
        width = face.getlength(word)
        if used+width > limit:
            lines += 1
            used = 0
        used += width+face.getlength(" ")
    height += lines*size*1.15*1.25+p.paragraph_format.space_before.pt+p.paragraph_format.space_after.pt
print("Ước tính",ceil(height/Cm(25.7).pt),"trang A4",round(height/Cm(25.7).pt,2))
