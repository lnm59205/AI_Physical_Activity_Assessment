from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from docx import Document
from docx.shared import Cm, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

out = Path(__file__).with_name("Bao_Cao_Tim_Hieu_Nghien_Cuu_LeNgocMinh.docx")
d = Document()
s = d.sections[0]
s.page_width, s.page_height = Cm(21), Cm(29.7)
s.left_margin = Cm(3)
s.right_margin = s.top_margin = s.bottom_margin = Cm(2)
n = d.styles["Normal"]
n.font.name, n.font.size = "Times New Roman", Pt(13)
n.paragraph_format.line_spacing = 1.25
n.paragraph_format.space_after = Pt(8)

def p(t, bold=False, center=False, reference=False):
    a = d.add_paragraph()
    run = a.add_run(t)
    run.bold = bold
    if bold and center:
        run.font.size = Pt(15)
    elif reference:
        run.font.size = Pt(12)
    a.alignment = 1 if center else (0 if bold or reference else 3)
    if not (bold or center or reference):
        a.paragraph_format.first_line_indent = Cm(1)
    a.paragraph_format.keep_with_next = bold
    if bold and not center:
        a.paragraph_format.space_before = Pt(8)

p("Đại học Đại Nam - Khoa CNTT", False, True)
p("BÁO CÁO TÌM HIỂU TÀI LIỆU VÀ ĐỊNH HƯỚNG ĐỀ TÀI", True, True)
p("SV Lê Ngọc Minh (1771020471, CNTT 17-02)     |     GVHD TS. Lê Trung Hiếu", False, True)
p("1. Tìm hiểu các nghiên cứu trên thế giới và nguồn Hugging Face", True)
p("Khi thử STREAK.FIT, em thấy có lần người tập chưa xuống đủ sâu nhưng phần mềm vẫn đếm được một lần Squat. Em tìm đọc các bài về đếm động tác và chấm tư thế để xem từng bài xử lý trường hợp này đến đâu.")
p("Em chia cách làm thành ba bước. Đầu tiên, em lấy tọa độ các điểm khớp trên từng khung hình. Tiếp theo, em theo dõi lúc người tập hạ xuống rồi trở lên để đếm một lần tập (rep). Cuối cùng, em xem lại các góc khớp trong rep đó để chấm từng lỗi nếu nhìn rõ phần cơ thể cần kiểm tra.")
rows = [
("Nguồn/Dự án","Dữ liệu","Mô hình/Cách làm","Đầu ra & Hạn chế"),
("RepNet / TransRAC","Countix và RepCount","So sánh các thời điểm, ước lượng chu kỳ hoặc mật độ lặp","Đếm rep, chưa cho biết người tập sai ở đâu."),
("Pose Trainer","Hơn 100 video tự quay, 4 bài","OpenPose, luật hình học và phân loại chuỗi","Gợi ý sửa tư thế, mới thử trên ít bài."),
("Fitness-AQA","3 bài tập tạ","Học tự giám sát rồi tinh chỉnh để tìm lỗi","Chỉ ra lỗi. Tiêu chí BackSquat có tải khó áp thẳng cho Squat tay không."),
("CFRep","64 video, 8 người, 3 góc","Giám khảo chấm theo chuẩn thi đấu","Biết rep hợp lệ hay không, thiếu lý do cụ thể."),
("QEVD / PushUpBench / FitAQA","Buổi tập, clip ngắn và câu hỏi","Tra mốc phản hồi, đối chiếu số đếm, tìm đoạn có lỗi","Có mốc thời gian hoặc đáp án. Cần kiểm tra clip trùng và nhãn mơ hồ.")]
t = d.add_table(rows=0, cols=4)
t.style = "Table Grid"
t.autofit = False
for c,w in zip(t.columns,[3.15,3.05,4.55,5.25]):
    c.width = Cm(w)
for i,row in enumerate(rows):
    for c,v in zip(t.add_row().cells,row):
        a = c.paragraphs[0]
        a.paragraph_format.space_after = Pt(2)
        a.paragraph_format.space_before = Pt(2)
        run = a.add_run(v)
        run.font.size = Pt(11.5)
        run.bold = i == 0
        if not i:
            shade = OxmlElement("w:shd")
            shade.set(qn("w:fill"),"E3EAF0")
            c._tc.get_or_add_tcPr().append(shade)
p("Trên Hugging Face, em dùng QEVD-FIT-COACH-Benchmark để tìm đoạn có phản hồi của huấn luyện viên. Với PushUpBench, một clip có thể có vài số đếm được chấp nhận nên em cần xem cả danh sách đáp án.")
p("FitAQA có chú thích và hướng dẫn lấy video nguồn. Một số câu hỏi dùng lại video QEVD. Em sẽ đối chiếu mã phiên và thời gian bắt đầu, kết thúc để tránh tính cùng một lần tập thành hai mẫu kiểm thử độc lập.")
p("2. Đối chiếu bản v2.2 và hướng theo dõi nhiều khớp chi trên", True)
p("Em kiểm tra 15 video Squat của CFRep với 184 rep tham chiếu. Khi ghép mỗi lần phát hiện với một rep trong khoảng lệch cho phép ±0,5 giây, F1 đếm đạt 90%. Ở bước chấm lỗi, luật cứng cho kết luận trùng nhãn CFRep ở 44/113 rep đã chấm (38,94%). Còn 69 trường hợp bất đồng.")
p("Em cần xem lại cả lúc xuống thấp nhất và lúc đứng lên. Chẳng hạn, một người xuống đủ sâu nhưng chưa duỗi hết khi đứng lên vẫn có thể bị CFRep chấm không hợp lệ. Nếu chỉ kiểm tra độ sâu thì em sẽ bỏ qua trường hợp này.")
p("Ở đoạn Push-up của QEVD từ giây 83 đến 100,3, bản cũ bỏ sót 8/8 rep vì bước kiểm tra che khuất yêu cầu phải thấy cổ chân mới cho đếm. Em vừa tách điều kiện đếm khỏi điều kiện chấm tư thế plank. Chạy lại đúng đoạn đó, em đếm được 8/8 rep. Khi chân khuất, phần mềm vẫn từ chối chấm plank.")
p("MediaPipe BlazePose trả về 33 điểm mốc. Em dùng tọa độ thô của vai, khuỷu và cổ tay để tính góc khuỷu, theo dõi vai hạ xuống đến đâu và đo độ trôi của cổ tay so với đầu rep. Nếu cổ tay dịch nhiều, em sẽ xem lại video để phân biệt tay đổi chỗ với điểm mốc bị nhận nhầm.")
p("Em dự định thử thêm MediaPipe Holistic trên khoảng 10 clip Push-up và Pike Push-up. Bỏ lưới mặt, em giữ 33 điểm cơ thể và 21 điểm mỗi bàn tay, tổng cộng 75 điểm. Em muốn xem các điểm bàn tay có giúp theo dõi cổ tay khi chống xuống sàn hay không. RTMW có 133 điểm nhưng nặng hơn khi chạy trên máy cá nhân.")
p("Em sẽ tự quay, đánh dấu đầu và cuối từng rep, ghi lỗi nhìn thấy được và lý do từ chối chấm. Em giữ nguyên bộ đếm, dùng cùng các rep để so sánh luật cứng với Logistic Regression và LightGBM. Với mỗi cách, em sẽ báo cả số rep chấm được và số lần báo sai để thầy xem mức chênh lệch.")
p("3. Bài toán thực tế, cách chạy trên máy và kế hoạch dữ liệu 30 ngày", True)
p("Người tự tập ở nhà có thể mở ứng dụng trên trình duyệt, chọn video vừa quay rồi xem số rep, lỗi và mốc cần xem lại. Nếu khung hình cắt mất chân, người tập biết cần đặt máy xa hơn ở buổi sau. Em chọn Web App chạy Local/Offline bằng FastAPI và Python để video ở lại máy, không phải thuê máy chủ GPU và vẫn dùng được khi mất mạng.")
p("Em tập trung vào Squat và Push-up. Ba bài Sit-up, Pike Push-up và Good Morning đã có code, em để dành cho phần mở rộng.")
p("Dataset A theo dõi 30 ngày. Em dự kiến tập linh hoạt 2–3 buổi/tuần, tổng 10–12 buổi, nghỉ ít nhất 48 giờ giữa hai buổi. Mỗi buổi em quay một clip Squat và một clip Push-up, mỗi bài 5–8 rep. Như vậy mỗi người có 20–24 clip. Em có thể rủ thêm một bạn tập cùng.")
p("Nếu đủ 12 buổi, em dùng 6 buổi đầu để huấn luyện, 2 buổi tiếp để chọn ngưỡng và khóa kín 4 buổi cuối để kiểm thử. Nếu chỉ quay được 10–11 buổi, em ghi đúng số buổi còn lại sau buổi 8. Em chia theo buổi để các rep trong cùng một clip luôn ở cùng nhóm.")
p("Dataset B dùng để thử trên 6 bạn khác, độc lập với nhóm A. Mỗi bạn tập hai bài, dùng hai điện thoại quay cùng lúc ở góc 90° và 45°, vỗ tay để đồng bộ. Em có 24 clip từ hai góc quay, thêm 8 clip ngoại lệ thành 32 clip. Em khóa kín cả bộ để xem cùng một rep đổi góc quay có bị chấm khác đi không.")
p("4. Bốn câu hỏi em xin ý kiến thầy", True)
p("1) Thầy cho em chốt hai bộ A và B với hai bài chính là Squat và Push-up được không ạ?")
p("2) Với cụm “bài tập audition đa khớp xương”, ý thầy là động tác theo nhạc hay theo dõi nhiều khớp cùng lúc trong một bài tập ạ?")
p("3) Thầy cho em xin tên mô hình có khoảng 80–88 điểm mốc thầy từng nhắc để em tìm đúng tài liệu được không ạ?")
p("4) Phần học máy em so sánh luật cứng với Logistic Regression và LightGBM trên cùng dữ liệu thì đã đủ cho đồ án chưa ạ?")
p("5. Tài liệu tham khảo chính", True)
for r in [
"[1] Dwibedi và cộng sự, RepNet, CVPR 2020.     [2] Hu và cộng sự, TransRAC, CVPR 2022.",
"[3] Chen và Yang, Pose Trainer, 2020.     [4] Parmar và cộng sự, Fitness-AQA, ECCV 2022.",
"[5] GitHub, lc-leonardo/CFRep.     [6] Hugging Face, QEVD-FIT-COACH-Benchmark.",
"[7] Hugging Face, anonymousatom/pushupbench.     [8] Hugging Face, Kelly0510/FitAQA."]:
    p(r, reference=True)
d.save(out)
with ZipFile(out) as z:
    parts = [ET.fromstring(z.read(f)) for f in z.namelist() if f.startswith("word/") and f.endswith(".xml")]
    content = " ".join(x.text or "" for root in parts for x in root.iter(qn("w:t")))
check = Document(out)
print("Số dấu hỏi:", content.count("?"), "Số từ:", len(content.split()), "Số bảng:", len(check.tables))
for a in check.paragraphs[:3]:
    print(a.text)
qmarks = content.count("?")
assert qmarks == 4 and len(check.tables) == 1
normal = check.styles["Normal"]
assert normal.font.name == "Times New Roman" and normal.font.size == Pt(13)
assert not check.element.body.xpath('.//w:pageBreakBefore | .//w:br[@w:type="page"]')
