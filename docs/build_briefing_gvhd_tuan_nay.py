# -*- coding: utf-8 -*-
"""Build concise Advisor Review Briefing DOCX mapped 1-to-1 to GVHD's notes (DNU template, pure black TNR 13pt, zero popup)."""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
import re
from datetime import datetime, timezone
from lxml import etree as ET
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Cm
from docx.enum.style import WD_STYLE_TYPE as ST
from docx.enum.text import WD_TAB_ALIGNMENT

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "De_cuong_Do_an_tot_nghiep_LeNgocMinh.docx"
OUT = ROOT / "docs" / "Bao_Cao_Review_GVHD_Tuan_Nay.docx"
FONT = "Times New Roman"
BLACK = "000000"
W = lambda s: qn("w:" + s)


def child(el, tag, **attrs):
    n = OxmlElement("w:" + tag)
    for k, v in attrs.items():
        n.set(W(k), str(v))
    el.append(n)
    return n


def rm(n):
    n.getparent().remove(n)


def mono(r):
    for x in r.findall(W("rFonts")) + r.findall(W("color")):
        rm(x)
    f = child(r, "rFonts", ascii=FONT, hAnsi=FONT, cs=FONT, eastAsia=FONT)
    r.insert(int(r.find(W("rStyle")) is not None), f)
    c = child(r, "color", val=BLACK)
    for i, x in enumerate(r):
        if ET.QName(x).localname in (
            "spacing", "w", "kern", "position", "sz", "szCs",
            "highlight", "u", "shd", "vertAlign", "lang"
        ):
            r.insert(i, c)
            break


def add_p_border(p, edge, sz=6, space=4):
    pr = p._p.get_or_add_pPr()
    bd = pr.find(W("pBdr"))
    if bd is None:
        bd = child(pr, "pBdr")
        pr.insert(1 if pr.find(W("pStyle")) is not None else 0, bd)
    child(bd, edge, val="single", sz=sz, space=space, color=BLACK)


def define_style(d, name, size=13, bold=False, italic=False, align=0, line=1.35, before=0, after=6, keep=False):
    st = d.styles[name] if name in d.styles else d.styles.add_style(name, ST.PARAGRAPH)
    el = st.element
    for e in list(el):
        if e.tag in (W("pPr"), W("rPr"), W("semiHidden")):
            rm(e)
    if name != "Normal":
        st.base_style = d.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(size)
    st.font.bold = bold
    st.font.italic = italic
    pf = st.paragraph_format
    pf.alignment = align
    pf.line_spacing = line
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.keep_together = keep
    pf.keep_with_next = keep
    pf.widow_control = True
    return st


def rich(p, text):
    for j, chunk in enumerate(text.split("**")):
        if chunk:
            r = p.add_run(chunk)
            if j % 2 == 1:
                r.bold = True


def para(d, text="", style_name="Normal", page_break=False, first_indent=True):
    p = d.add_paragraph(style=style_name)
    if page_break:
        p.paragraph_format.page_break_before = True
    if style_name == "Normal" and first_indent:
        p.paragraph_format.first_line_indent = Cm(1.0)
    if text:
        rich(p, text)
    return p


def bullet(d, text):
    p = d.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Cm(1.0)
    p.paragraph_format.first_line_indent = Cm(-0.45)
    p.paragraph_format.space_after = Pt(4)
    rich(p, text)
    return p


def add_table(d, idx, caption, headers, rows, widths, col_aligns=None):
    cap = para(d, "", "Caption", first_indent=False)
    cap.paragraph_format.keep_with_next = True
    r1 = cap.add_run(f"Bảng {idx}. ")
    r1.bold = True
    cap.add_run(caption)

    all_rows = [headers] + rows
    tbl = d.add_table(rows=len(all_rows), cols=len(widths))
    tbl.autofit = False
    tbl.alignment = 1
    pr = tbl._tbl.tblPr
    for n in list(pr):
        if n.tag != W("tblW"):
            rm(n)
    w = pr.find(W("tblW"))
    w.set(W("type"), "dxa")
    w.set(W("w"), "9060")
    child(pr, "jc", val="center")
    borders = child(pr, "tblBorders")
    for name in ("top", "left", "bottom", "right", "insideH", "insideV"):
        outer = name in ("top", "bottom")
        child(borders, name, val="single", sz=8 if outer else 4, color=BLACK if outer else "BFBFBF")
    child(pr, "tblLayout", type="fixed")
    mar = child(pr, "tblCellMar")
    for side in ("top", "left", "bottom", "right"):
        child(mar, side, w=65 if side in ("top", "bottom") else 80, type="dxa")

    dxa_widths = [round(x * 9060 / sum(widths)) for x in widths]
    for col, bw in zip(tbl.columns, dxa_widths):
        col.width = Pt(bw / 20)

    for i, (row, vals) in enumerate(zip(tbl.rows, all_rows)):
        assert len(vals) == len(widths), f"Row {i} col mismatch in table {idx}"
        tr = row._tr.get_or_add_trPr()
        child(tr, "cantSplit")
        if i == 0:
            child(tr, "tblHeader")
        for j, (cell, val) in enumerate(zip(row.cells, vals)):
            cell.width = Pt(dxa_widths[j] / 20)
            if i == 0:
                child(cell._tc.get_or_add_tcPr(), "shd", val="clear", fill="E8E8E8")
            cell.vertical_alignment = 1
            p = cell.paragraphs[0]
            p.style = "Table text"
            if i == 0:
                p.alignment = 1
                p.paragraph_format.keep_with_next = True
            else:
                p.alignment = col_aligns[j] if col_aligns else 0
            rich(p, val)
            if i == 0:
                for run in p.runs:
                    run.bold = True
    return tbl


def build():
    d = Document(REF)
    ps = d.paragraphs
    en_title = ps[17].text.split(": ", 1)[1].rstrip(".")

    # Keep cover page elements from template (0..11) and remove body elements
    for e in list(d._element.body)[12:-1]:
        rm(e)
    for i in (9, 10):
        rm(ps[i]._p)

    for s in list(d.styles):
        if s.type == ST.TABLE and s.style_id not in ("TableNormal", "TableGrid"):
            s.delete()

    # Core academic styles (Times New Roman 13pt, pure black)
    for name in ("Normal", "Body Text", "List", "List Paragraph", "List Bullet", "List Number"):
        define_style(d, name, 13, False, False, 3, 1.35, 0, 6)
    for lvl in range(1, 10):
        st = define_style(
            d, f"Heading {lvl}", 13, True, lvl == 3, 0, 1.2,
            12 if lvl == 1 else 8, 5 if lvl == 1 else 4, True
        )
        child(st.element.find(W("pPr")), "outlineLvl", val=lvl - 1)
    define_style(d, "Title", 16, True, False, 1, 1.15, 6, 12, True)
    define_style(d, "Subtitle", 13, False, True, 1, 1.15, 0, 28)
    define_style(d, "Caption", 12, False, False, 1, 1.15, 8, 5, True)
    define_style(d, "Table text", 11.5, False, False, 0, 1.15, 0, 2)
    define_style(d, "Header", 10.5, False, True, 0, 1.0, 0, 0)
    define_style(d, "Footer", 11, False, False, 1, 1.0, 0, 0)
    define_style(d, "Cover", 13, False, False, 1, 1.15, 0, 8)
    define_style(d, "Bibliography", 12, False, False, 3, 1.25, 0, 5)
    for name in ("Hyperlink", "FollowedHyperlink"):
        st = d.styles[name] if name in d.styles else d.styles.add_style(name, ST.CHARACTER)
        st.font.underline = False

    # Format cover page from DNU template
    for i in (0, 1, 2, 4, 5, 6, 7, 8, 11):
        ps[i].style = "Cover"
    ps[3].clear()
    ps[3].style = "Title"
    ps[3].add_run("BÁO CÁO REVIEW NGHIÊN CỨU\nVÀ ĐỊNH HƯỚNG THỰC HIỆN (BẢN TÓM TẮT)")
    ps[4].paragraph_format.space_after = Pt(8)
    sub = ps[5].insert_paragraph_before(en_title, "Subtitle")
    sub.paragraph_format.left_indent = Cm(1.2)
    sub.paragraph_format.right_indent = Cm(1.2)
    note_p = ps[11].insert_paragraph_before(
        "Phục vụ buổi làm việc với Giảng viên hướng dẫn (Tuần 28/12/2026)", "Cover"
    )
    note_p.runs[0].italic = True
    note_p.paragraph_format.space_before = Pt(18)
    ps[11].paragraph_format.space_before = Pt(72)

    # Page numbering: hide on cover, start 1 on page 2, NO updateFields popup
    sec = d.sections[0]
    sec.different_first_page_header_footer = True
    pg_num = child(sec._sectPr, "pgNumType", start=0)
    sec._sectPr.find(W("cols")).addprevious(pg_num)
    pg_bdr = sec._sectPr.find(W("pgBorders"))
    if pg_bdr is not None:
        pg_bdr.set(W("display"), "firstPage")

    # Monochrome bilevel logo on cover
    for b in ps[2]._p.iter(qn("a:blip")):
        fx = OxmlElement("a:biLevel")
        fx.set("thresh", "88000")
        b.insert(0, fx)

    # Header
    hp = sec.header.paragraphs[0]
    hp.style = "Header"
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(15.95), WD_TAB_ALIGNMENT.RIGHT)
    hp.add_run("STREAK.FIT\tBáo cáo Review GVHD – Tuần 28/12/2026")
    add_p_border(hp, "bottom", sz=4, space=3)

    # Explicitly REMOVE updateFields so Word NEVER shows Yes/No prompt on open
    for n in list(d.settings.element.findall(W("updateFields"))):
        rm(n)

    # Core metadata
    cp = d.core_properties
    cp.created = cp.modified = datetime.now(timezone.utc)
    cp.author = cp.last_modified_by = "Lê Ngọc Minh"
    cp.title = "STREAK.FIT | Báo cáo Review GVHD (Bản tóm tắt theo ghi chú 16/12/2026)"
    cp.subject = ps[4].text
    cp.keywords = "STREAK.FIT, Review GVHD, Pose Estimation, Dataset 30 ngày, Hybrid ML"

    # ===================== PAGE 2: EXECUTIVE SUMMARY & MAPPING =====================
    p_abs_t = para(d, "**TÓM TẮT MỤC TIÊU BUỔI REVIEW**", "Normal", page_break=True, first_indent=False)
    p_abs_t.alignment = 1
    p_abs_t.paragraph_format.space_after = Pt(4)
    add_p_border(p_abs_t, "top", sz=6, space=4)

    p_abs = para(
        d,
        "Báo cáo tóm tắt này bám sát 1-1 toàn bộ các ý nhận xét của Giảng viên hướng dẫn (TS. Lê Trung Hiếu) "
        "tại buổi trao đổi ngày 16/12/2026 và hai bổ sung về thiết bị quay điện thoại, số điểm mốc cơ thể. "
        "Nội dung gồm 6 trọng tâm: (1) hiện trạng nghiên cứu quốc tế và nguồn Hugging Face; (2) đối chiếu các dự án liên quan "
        "theo đúng 3 trục dữ liệu – mô hình – kết quả; (3) giải mã vấn đề 33 mốc mã nguồn mở với 75/80–88/133 mốc và hướng đa khớp chi trên; "
        "(4) bài toán thực tế, lộ trình tập 30 ngày và lựa chọn triển khai cục bộ; (5) thiết kế Dataset A/B tránh học vẹt và mô hình học máy; "
        "(6) tiến độ đến hạn 08/03/2027 cùng 04 quyết định cần thầy chốt ngay để triển khai.",
        "Normal", first_indent=False
    )
    p_abs.paragraph_format.space_after = Pt(4)

    p_kw = para(
        d,
        "**Từ khóa:** Ước lượng tư thế; Đếm lần lặp; Đánh giá lỗi kỹ thuật; Dữ liệu 30 ngày; Học máy kết hợp (Hybrid ML); STREAK.FIT.",
        "Normal", first_indent=False
    )
    p_kw.paragraph_format.space_after = Pt(10)
    add_p_border(p_kw, "bottom", sz=6, space=4)

    add_table(
        d, 1,
        "Ánh xạ trực tiếp các ý nhận xét của GVHD với nội dung trình bày trong báo cáo",
        ["TT", "Ghi chú của GVHD (16/12 & bổ sung)", "Nội dung chuẩn bị & mục tương ứng"],
        [
            ["1", "Tìm hiểu thế giới đang làm thế nào, đọc bài báo, tham khảo Hugging Face", "Tổng hợp 8 công trình cốt lõi [1]–[8] theo 3 tầng nhiệm vụ và 3 kho dữ liệu Hugging Face [9]–[11] (Mục 1)."],
            ["2", "Dự án liên quan lấy dữ liệu thế nào, phân tích mô hình ra sao, cho ra kết quả gì", "Bảng đối chiếu trực diện 3 trục Dữ liệu – Mô hình – Kết quả và chẩn đoán mốc v2.2 (Mục 2)."],
            ["3", "Hướng phát triển 'audition đa khớp xương', mở rộng khớp tay; câu hỏi 33 vs 80–88 khớp", "So sánh 33 / 75 / 133 mốc, tách rõ kế thừa mã nguồn mở vs đóng góp sinh viên, đề xuất đa khớp chi trên + thử nghiệm 33/75 (Mục 3)."],
            ["4", "Tự tạo lộ trình 30 ngày; làm rõ dùng làm gì, có ích gì, nhận được gì; Online hay Offline", "Định vị bài toán tự tập tại nhà, khung 4 tuần (10–15 phút/ngày), chốt Local FastAPI + điện thoại sẵn có (Mục 4)."],
            ["5", "Tự tạo dataset 30 ngày tránh học vẹt, gán nhãn đúng/sai để mô hình học", "Thiết kế Dataset A (30 ngày) + Dataset B (6 người độc lập 2 góc vỗ tay đồng bộ), so sánh Rule / Logistic / LightGBM (Mục 5)."],
            ["6", "Đọc báo trước, tuần sau review và chốt hướng với thầy", "Tiến độ đến 08/03/2027 và đúng 04 câu hỏi xin ý kiến duyệt ngay trong buổi làm việc (Mục 6)."],
        ],
        [0.7, 4.3, 5.0],
        col_aligns=[1, 0, 0]
    )

    # ===================== SECTION 1 =====================
    para(d, "1. HIỆN TRẠNG NGHIÊN CỨU THẾ GIỚI VÀ NGUỒN HUGGING FACE", "Heading 1")

    para(d, "1.1. Ba tầng phương pháp đang được sử dụng trên thế giới", "Heading 2")
    para(
        d,
        "Khảo sát các công trình quốc tế giai đoạn 2020–2026 cho thấy các hệ thống đánh giá hoạt động thể chất "
        "từ camera đơn không giải quyết bài toán bằng một mô hình hộp đen duy nhất, mà phân tách thành ba tầng "
        "rõ ràng nhằm cân bằng giữa tốc độ thời gian thực và khả năng giải thích cho người tập:"
    )
    bullet(
        d,
        "**Tầng 1 – Ước lượng điểm mốc tư thế (Pose Estimation):** Nhóm nhẹ chạy trên thiết bị như **BlazePose [1]** "
        "(33 điểm mốc 3D) tối ưu cho độ trễ thấp trên CPU/laptop; nhóm toàn thân độ phân giải cao như **RTMW [2]** "
        "(133 điểm mốc theo chuẩn COCO-WholeBody gồm thân, chân, mặt và 42 điểm hai bàn tay) cho chi tiết bàn tay tốt hơn "
        "nhưng chi phí tính toán cao hơn."
    )
    bullet(
        d,
        "**Tầng 2 – Đếm số lần lặp (Repetition Counting):** Các mô hình học sâu không phụ thuộc bài tập như "
        "**RepNet [3]** (ma trận tự tương đồng thời gian) và **TransRAC [4]** (Transformer đa thang thời gian) "
        "đếm tốt video ngoài thực tế nhưng chỉ trả về số lần lặp, không chỉ ra lỗi kỹ thuật giải phẫu. Do đó, các ứng dụng "
        "sửa tư thế vẫn kết hợp máy trạng thái hữu hạn (FSM) theo góc khớp để tách rõ pha hạ – đáy – đẩy."
    )
    bullet(
        d,
        "**Tầng 3 – Đánh giá chất lượng và phát hiện lỗi kỹ thuật (Form / Action Quality Assessment):** "
        "Đi từ hệ luật hình học và so khớp chuỗi (**Pose Trainer [5]**), tiến lên học biểu diễn phát hiện lỗi "
        "cụ thể theo nhãn chuyên gia (**Fitness-AQA [6]**), nhãn hợp lệ từng rep đa góc quay (**CFRep [7]**), "
        "và gần đây là mô hình cây tăng cường trên đặc trưng dạng bảng (**LightGBM [8]**) hoặc mô hình đa phương thức "
        "để sinh nhận xét sửa lỗi."
    )

    para(d, "1.2. Khảo sát thực tế 03 nguồn dữ liệu trên Hugging Face", "Heading 2")
    add_table(
        d, 2,
        "Tổng hợp 03 nguồn dữ liệu trọng tâm trên Hugging Face và khả năng kế thừa",
        ["Nguồn trên Hugging Face", "Quy mô & cấu trúc nhãn", "Giá trị khai thác cho STREAK.FIT", "Hạn chế cần lưu ý"],
        [
            ["Voxel51 / QEVD-FIT-COACH-Benchmark [9]", "74 phiên tập thực tế đa bài; sự kiện chuyển bài, đếm và phản hồi theo thời gian.", "Dùng đối chứng ngoài miền (out-of-domain) cho bài Push-up và nghiên cứu phản hồi sửa lỗi.", "Mốc câu nói của HLV lệch với mốc kết thúc rep; cần xem hình gán biên riêng, chỉ dùng vai trò chẩn đoán."],
            ["anonymousatom / PushUpBench [10]", "446 clip đa động tác; đánh giá khả năng đếm của VLM, có cờ động tác mơ hồ/phức hợp.", "Tham khảo chuẩn độ đo MAE, Exact, OBO và các ca dễ nhầm biên khi đếm chống đẩy.", "Trọng tâm là đếm rep, không có hệ nhãn lỗi kỹ thuật giải phẫu chi tiết theo từng rep."],
            ["Kelly0510 / FitAQA (2026) [11]", "30 bài tập, 38 loại lỗi; câu hỏi quan sát, phán xét và định vị khoảng lỗi đa phương thức.", "Tham khảo bảng phân loại lỗi kỹ thuật chuẩn hóa để thiết kế danh mục mã lỗi.", "Chỉ phát hành metadata/chú thích (không kèm video gốc), có nguồn trùng QEVD; khác với Fitness-AQA 2022 [6]."],
        ],
        [2.3, 2.5, 2.6, 2.6]
    )

    # ===================== SECTION 2 =====================
    para(d, "2. ĐỐI CHIẾU CÁC DỰ ÁN LIÊN QUAN THEO 3 TRỤC VÀ HIỆN TRẠNG V2.2", "Heading 1")

    para(d, "2.1. Bảng so sánh 3 trục: Dữ liệu – Mô hình – Kết quả", "Heading 2")
    para(
        d,
        "Bảng 3 tổng hợp trực diện cách các dự án và công trình tiêu biểu tổ chức dữ liệu, lựa chọn mô hình phân tích "
        "và kết quả đầu ra, từ đó làm rõ khoảng trống nghiên cứu mà STREAK.FIT tập trung giải quyết."
    )
    add_table(
        d, 3,
        "Phân tích các dự án liên quan theo 3 trục Dữ liệu – Mô hình – Kết quả",
        ["Công trình / Dự án", "Cách lấy & gán nhãn dữ liệu", "Mô hình & Cách phân tích", "Kết quả đầu ra & Hạn chế"],
        [
            ["BlazePose (2020) [1]", "Ảnh người đa tư thế + mô phỏng che khuất; đánh giá định vị trên bộ AR và Yoga.", "CNN nhẹ kết hợp heatmap khi huấn luyện và hồi quy trực tiếp 33 mốc 3D.", "Tọa độ 33 điểm mốc thời gian thực. Chỉ là tầng trích xuất, chưa đánh giá kỹ thuật."],
            ["RTMW (2024) [2]", "Hợp nhất nhiều bộ dữ liệu whole-body theo chuẩn COCO-WholeBody (133 điểm).", "RTMPose + tháp đặc trưng + mã hóa phân cấp + chưng cất hai giai đoạn.", "133 mốc thân–chân–mặt–tay chính xác cao; nặng hơn trên CPU laptop không GPU."],
            ["RepNet (2020) [3] / TransRAC (2022) [4]", "Video lặp đa miền (Countix, RepCount); gán tổng số rep hoặc biên chu kỳ.", "Ma trận tự tương đồng thời gian (RepNet) hoặc Transformer đa thang (TransRAC).", "Số lần lặp và mật độ chu kỳ. Không phát hiện lỗi kỹ thuật hay chỉ ra khớp sai."],
            ["Pose Trainer (2020) [5]", "Tự quay hơn 100 video đúng/sai ở 4 bài gym cơ bản, nhãn cấp video.", "Trích 2D bằng OpenPose → tính góc hình học + luật ngưỡng hoặc DTW.", "Nhãn Đạt/Sai + gợi ý sửa. Chưa có cơ chế từ chối khi khuất khớp, nhạy góc quay."],
            ["Fitness-AQA (2022) [6]", "Video tập gym thực tế (Squat, Row, OHP); 2 HLV gán nhãn từng lỗi cụ thể theo rep.", "Học tự giám sát khai thác tính lặp trên video/pose, tinh chỉnh phân loại lỗi.", "Phát hiện lỗi cụ thể từng rep trong điều kiện thực. Chi phí huấn luyện và suy luận cao."],
            ["CFRep [7]", "64 video của 8 người ở 3 góc quay; trọng tài chứng nhận gán từng rep hợp lệ/lỗi.", "Bộ dữ liệu chuẩn đối chứng (Air Squat, Deadlift, Double-unders).", "Mốc thời gian + nhãn nhị phân từng rep. Nhãn không ghi đích danh lỗi giải phẫu."],
            ["STREAK.FIT (Đề xuất)", "Dataset A (30 ngày tập thật) + Dataset B (6 người, 2 điện thoại 90°/45°) + CFRep/QEVD.", "1 lõi Python: BlazePose + 1€ Filter + Occlusion Gate + FSM + so sánh Rule/LR/LightGBM.", "Số rep + Đạt/Lỗi (đa mã) + Không thể đánh giá + tiến bộ 30 ngày chạy cục bộ."],
        ],
        [1.9, 2.6, 2.7, 2.8]
    )

    para(d, "2.2. Mốc hiện trạng kiểm chứng được của STREAK.FIT v2.2", "Heading 2")
    para(
        d,
        "Đối chiếu trực tiếp kết quả lưu sẵn của bản v2.2 cho thấy hệ thống đã có nền tảng kiến trúc tốt (1 lõi Python, "
        "công cụ gán nhãn cục bộ, hỗ trợ đồng bộ 2 góc qua sync_sec và các script thử nghiệm học máy), nhưng bộc lộ "
        "rõ 4 vấn đề cần giải quyết trong giai đoạn tới:"
    )
    add_table(
        d, 4,
        "Tóm tắt các chỉ số hiện trạng đã kiểm chứng của hệ thống STREAK.FIT v2.2",
        ["Hạng mục kiểm chứng", "Kết quả đo thực tế trên v2.2", "Nhận định & hướng xử lý"],
        [
            ["Đếm rep Squat (15 clip CFRep, 184 rep)", "F1 sự kiện 90,00% (153 đúng, 3 dư, 31 sót); MAE 1,87 rep/video.", "Bộ đếm FSM hoạt động khá ổn định, cần giữ làm xương sống tách rep."],
            ["Độ phủ & đồng thuận chấm Squat CFRep", "Độ phủ 73,86% (113/153 rep); đồng thuận nhị phân 44/113 (38,94%), 69 bất đồng.", "Luật ngưỡng cứng không khớp tốt mọi tạng người/góc quay → cần mô hình học máy trên dữ liệu tự gán nhãn."],
            ["Phát hiện rep Push-up QEVD (đoạn 83–100,3 s)", "Bỏ sót 8/8 rep ở bảng hiện tại (một thử nghiệm neo cổ tay trước đó giữ được 8 rep).", "Ưu tiên điều tra sau buổi review: kiểm tra chiều xoay, điểm cổ tay và chuyển pha FSM."],
            ["Hiệu năng webcam giả (640×360, chậm 2×)", "5,3 FPS; trung vị 143 ms, trong đó suy luận Pose 113,71 ms, toán học chỉ 1,03 ms.", "Nút thắt nằm ở suy luận Pose chứ không phải WebSocket → giữ kiến trúc cục bộ, đo webcam thật."],
        ],
        [2.7, 3.3, 4.0]
    )

    # ===================== SECTION 3 =====================
    para(d, "3. MỞ RỘNG ĐA KHỚP XƯƠNG, KHỚP TAY VÀ ĐÓNG GÓP NGHIÊN CỨU", "Heading 1")

    para(d, "3.1. Giải mã vấn đề '33 khớp mã nguồn mở' với 75 / 80–88 / 133 mốc", "Heading 2")
    para(
        d,
        "Về mặt thuật ngữ, các thư viện thị giác máy tính trả về **điểm mốc cơ thể (landmarks/keypoints)**, "
        "không đồng nhất hoàn toàn với khớp xương giải phẫu (vì bao gồm cả mũi, mắt, gót chân). "
        "Bảng 5 đối chiếu các cấu hình phổ biến để làm rõ phạm vi kỹ thuật và khả năng mở rộng lên khớp tay."
    )
    add_table(
        d, 5,
        "Đối chiếu số điểm mốc và phạm vi theo dõi giữa các cấu hình ước lượng tư thế",
        ["Cấu hình / Họ mô hình", "Số điểm mốc", "Thành phần bao phủ", "Đánh giá tính khả thi trong ĐATN"],
        [
            ["MediaPipe BlazePose [1] (đang dùng)", "33", "Thân người, vai (11–12), khuỷu (13–14), cổ tay (15–16), 3 mốc thô mỗi bàn tay.", "Chạy thời gian thực trên CPU; đủ khai thác chuỗi đa khớp chi trên (vai–khuỷu–cổ tay)."],
            ["MediaPipe Holistic (bỏ lưới mặt)", "75", "33 mốc cơ thể + 21 mốc mỗi bàn tay (42 điểm bàn tay/ngón tay).", "Phù hợp làm thí nghiệm nhỏ so sánh trực tiếp 33 vs 75 mốc trên bài Push-up/Pike Push-up."],
            ["COCO-WholeBody / RTMW [2]", "133", "17 thân + 6 chân + 68 mặt + 42 hai bàn tay.", "68 mốc mặt ít phục vụ bài tập thể hình; chi phí CPU cao → đưa vào khảo sát & hướng phát triển."],
            ["Cấu hình ~80–88 mốc thầy nhắc", "Chưa xác định", "Cần xin thầy tên mô hình hoặc bài báo cụ thể để đối chiếu chính xác.", "Không tự suy đoán hay làm tròn 75 thành 80; sẽ bổ sung khảo sát ngay khi thầy cung cấp tên."],
        ],
        [2.4, 1.2, 3.0, 3.4],
        col_aligns=[0, 1, 0, 0]
    )

    para(d, "3.2. Tách bạch phần kế thừa mã nguồn mở và đóng góp của sinh viên", "Heading 2")
    para(
        d,
        "Nhận xét của thầy về việc '33 khớp là mã nguồn mở' là lời nhắc rất đúng rằng đồ án không thể chỉ dừng ở "
        "gọi thư viện có sẵn. Do đó, báo cáo phân định minh bạch giữa hai phần:"
    )
    bullet(
        d,
        "**Thành phần kế thừa mã nguồn mở:** Mô hình ước lượng tư thế MediaPipe BlazePose, nguyên lý bộ lọc 1€ Filter, "
        "thư viện thuật toán Logistic Regression / LightGBM và các tập video công khai đối chứng (CFRep, QEVD)."
    )
    bullet(
        d,
        "**Đóng góp kỹ thuật và nghiên cứu của sinh viên:** (1) Thiết kế giao thức thu thập và gán nhãn bộ dữ liệu thực tế "
        "30 ngày (Dataset A) kết hợp bộ kiểm thử chéo 6 người 2 góc (Dataset B); (2) Thiết kế đặc trưng **phối hợp đa khớp chi trên** "
        "(góc vai–khuỷu–cổ tay, độ rộng đặt tay chuẩn hóa, độ trôi cổ tay dựa trên wrist_anchor/wrist_drift đã có trong pushup.py, "
        "độ đối xứng khuỷu trái–phải và trục vai–hông–cổ chân); (3) Cơ chế phát hiện che khuất và từ chối an toàn có giải thích; "
        "(4) Thực nghiệm đối chứng công bằng giữa Luật hình học và Học máy trên người chưa từng thấy; và (5) **Thí nghiệm đối chứng nhỏ "
        "33 mốc vs 75 mốc** trên khoảng 10 clip phát triển Push-up/Pike Push-up để có bằng chứng thực nghiệm về lợi ích khớp tay và chi phí FPS."
    )

    # ===================== SECTION 4 =====================
    para(d, "4. BÀI TOÁN THỰC TẾ, LỘ TRÌNH 30 NGÀY VÀ KIẾN TRÚC TRIỂN KHAI", "Heading 1")

    para(d, "4.1. Trả lời 03 câu hỏi thực tế: Dùng làm gì – Có ích gì – Nhận được gì?", "Heading 2")
    bullet(
        d,
        "**Dùng để làm gì?** Hỗ trợ người tự tập các bài trọng lượng cơ thể (nòng cốt Squat, Push-up; mở rộng Sit-up, "
        "Pike Push-up, Good Morning) tại nhà không có huấn luyện viên, chỉ cần đặt **01 điện thoại sẵn có** (không cần mua camera rời) "
        "quay hiệp tập rồi mở phân tích trên máy tính cá nhân hoặc tập trực tiếp qua webcam."
    )
    bullet(
        d,
        "**Có ích gì?** Khắc phục điểm mù tự quan sát ở góc ngang/chéo, chỉ ra kịp thời các lỗi kỹ thuật dễ dẫn tới "
        "tập kém hiệu quả hoặc sai trục khớp (thiếu sâu, đổ lưng, võng/nhổng hông, đặt tay sai trục), đồng thời phát hiện "
        "rõ các đoạn khuất khớp để người tập chỉnh lại góc đặt máy thay vì nhận kết luận sai."
    )
    bullet(
        d,
        "**Người dùng nhận được gì?** (1) Lịch tập 30 ngày có cấu trúc; (2) Tổng số rep kèm thẻ phân tích từng rep "
        "(Đạt / Lỗi cụ thể / Không thể đánh giá) có tua video đến đúng rep lỗi; (3) Lịch sử tiến bộ cá nhân sau 30 ngày "
        "(tỷ lệ rep đạt, độ phủ quan sát và nhóm lỗi giảm dần qua 4 tuần)."
    )

    para(d, "4.2. Thiết kế Lộ trình tập luyện 30 ngày (dự kiến 04/01/2027 – 02/02/2027)", "Heading 2")
    add_table(
        d, 6,
        "Khung lộ trình tập luyện 30 ngày (10–15 phút/ngày) kết hợp thu thập dữ liệu",
        ["Chặng", "Mục tiêu rèn luyện", "Nội dung buổi tập (luân phiên góc 90°/45°)", "Vai trò dữ liệu"],
        [
            ["Ngày 1–7", "Làm quen kỹ thuật, đo nền tự nhiên", "Squat & Push-up (hiệp ngắn 5–8 rep vừa sức) + xoay tua bài mở rộng.", "Tập Train (chứa nhiều lỗi tự nhiên ban đầu)."],
            ["Ngày 8–14", "Ổn định nhịp, tăng dần biên độ", "Duy trì 2 bài chính, thay đổi ánh sáng/trang phục tự nhiên theo ngày.", "Tập Train (tăng đa dạng bối cảnh, chống học vẹt)."],
            ["Ngày 15–21", "Kiểm soát pha hạ–đẩy, giữ trục khi mệt", "Tăng nhẹ số rep/hiệp có xen ngày nhẹ giảm tải.", "Ngày 15–17 chốt Train; Ngày 18–21 làm Validation."],
            ["Ngày 22–30", "Duy trì kỹ thuật chuẩn & tổng kết 30 ngày", "Thực hiện trọn chu kỳ theo quy trình đã khóa, lặp điều kiện Ngày 1–2.", "Tập Temporal Test (khóa kín, đo tiến bộ 30 ngày)."],
        ],
        [1.5, 2.5, 3.3, 2.7]
    )

    para(d, "4.3. Quyết định nền tảng: Online hay Offline/Local?", "Heading 2")
    para(
        d,
        "Trong phạm vi đồ án, hệ thống chọn kiến trúc **Web App chạy cục bộ bằng Local FastAPI + Python (Offline-capable)**. "
        "So với dịch vụ Online xử lý trên máy chủ từ xa, hướng cục bộ giải quyết đồng thời bốn vấn đề thực tiễn: "
        "(1) giữ hoàn toàn quyền riêng tư cho video tập luyện trong nhà; (2) không tốn chi phí thuê máy chủ GPU hay nghẽn băng thông upload; "
        "(3) dùng chung một lõi Python cho cả webcam và video quay bằng điện thoại; và (4) vận hành ổn định ngay cả khi ngắt mạng lúc bảo vệ. "
        "Bốn tuyến API lưu lịch sử và lộ trình 30 ngày đang trả mã 410 trong server/app.py sẽ được khôi phục ở mức tối giản."
    )

    # ===================== SECTION 5 =====================
    para(d, "5. THIẾT KẾ DATASET 30 NGÀY, GÁN NHÃN VÀ MÔ HÌNH HỌC MÁY", "Heading 1")

    para(d, "5.1. Tại sao cần kết hợp hai tập bổ trợ Dataset A và Dataset B?", "Heading 2")
    para(
        d,
        "Tự quay một người tập thật suốt 30 ngày tạo ra biến thiên tự nhiên rất tốt về ánh sáng, trang phục, vị trí máy "
        "và lỗi mệt mỏi cuối hiệp – khắc phục tình trạng diễn lỗi giả tạo trong một buổi. Tuy nhiên, nếu chỉ kiểm thử "
        "trên cùng một người (kể cả chia ngày 1–21 và 22–30), hội đồng vẫn có thể đặt câu hỏi liệu mô hình có học thuộc "
        "tỷ lệ cơ thể riêng của người đó hay không. Do đó, đề xuất **hai tập dữ liệu bổ trợ (~92 clip chính, vượt mức tối thiểu 80 video)** "
        "sử dụng hoàn toàn **camera điện thoại (1280×720 @ 30 FPS)**:"
    )
    add_table(
        d, 7,
        "Thiết kế hai tập dữ liệu tự thu thập bằng camera điện thoại (đề xuất xin duyệt)",
        ["Tiêu chí", "Dataset A (Dọc thời gian 30 ngày)", "Dataset B (Kiểm thử người chưa từng thấy)"],
        [
            ["Người tham gia", "Lê Ngọc Minh (S01)", "6 tình nguyện viên độc lập (S02–S07)"],
            ["Thiết bị & góc quay", "01 điện thoại; luân phiên 90° (ngày lẻ) và 45° (ngày chẵn)", "02 điện thoại mượn quay đồng thời 90° và 45° (vỗ tay đầu/cuối đồng bộ vào sync_sec)"],
            ["Quy mô dự kiến", "~60 clip chính (Squat, Push-up; 5–10 rep/clip) + bài mở rộng", "24 clip bài tập (6 người × 2 bài × 2 góc) + 8 clip ngoại lệ (khuất khớp, chính diện, không tập)"],
            ["Cách chia & kỷ luật", "Ngày 1–17 Train / Ngày 18–21 Val / Ngày 22–30 Temporal Test", "Khóa kín hoàn toàn đến khi chốt mô hình; 2 góc của cùng 1 rep luôn ở cùng tập; báo cáo riêng từng người"],
        ],
        [2.2, 3.8, 4.0]
    )
    para(
        d,
        "Quy trình đồng bộ hai điện thoại bằng **hai lần vỗ tay (đầu và cuối hiệp)** hoàn toàn miễn phí và đã được mã nguồn v2.2 "
        "hỗ trợ sẵn qua trường sync_sec (annotate.html, annotation_api.py và run_chapter4_experiments.py). Nhãn được gán cuốn chiếu "
        "theo từng rep (mốc bắt đầu – đáy – kết thúc, trạng thái Đạt / Lỗi / Không thể đánh giá, danh sách mã lỗi cụ thể) "
        "trên công cụ /annotate cục bộ và kiểm tra chéo tối thiểu 20% số rep."
    )

    para(d, "5.2. Mô hình học máy: Đối sánh 03 nhánh công bằng trên cùng bộ tách rep", "Heading 2")
    para(
        d,
        "Để tận dụng tốt bộ dữ liệu cỡ vừa (~vài trăm rep) và đảm bảo tính giải thích sinh cơ học trước hạn 08/03/2027, "
        "đồ án giữ nguyên đường ống BlazePose + 1€ Filter + Occlusion Gate + FSM tách rep, sau đó so sánh công bằng **3 nhánh chấm lỗi** "
        "trên cùng tập rep và cùng bộ kiểm thử:"
    )
    bullet(d, "**Nhánh 1 – Rule-based FSM:** Bộ luật ngưỡng hình học hiện tại của v2.2 làm mốc chuẩn so sánh.")
    bullet(d, "**Nhánh 2 – Logistic Regression:** Kế thừa trực tiếp mã train_core_form.py và train_squat_reps.py, mở rộng sang phân loại từng mã lỗi.")
    bullet(d, "**Nhánh 3 – LightGBM [8]:** Mô hình cây tăng cường trên vector đặc trưng sinh cơ học theo từng rep (góc cực trị, biên độ, thời gian pha, độ trôi cổ tay, độ nghiêng thân). Ưu tiên huấn luyện ML cho **2–3 lỗi có đủ mẫu dương/âm**, các lỗi hiếm giữ nguyên luật; tạm hoãn BiLSTM/ST-GCN vào hướng phát triển.")

    # ===================== SECTION 6 =====================
    para(d, "6. TIẾN ĐỘ ĐẾN 08/03/2027 VÀ 04 NỘI DUNG XIN Ý KIẾN GVHD", "Heading 1")

    add_table(
        d, 8,
        "Lộ trình triển khai gọn từ 21/12/2026 đến hạn hoàn thành 08/03/2027",
        ["Giai đoạn", "Thời gian", "Công việc trọng tâm", "Sản phẩm nghiệm thu"],
        [
            ["Tuần 1 (Hiện tại)", "21/12 – 27/12/2026", "Đọc sâu 5 nguồn cốt lõi, hoàn thiện hồ sơ review. Chưa sửa code.", "Báo cáo tổng quan & bản tóm tắt trình bày GVHD."],
            ["Tuần 2", "28/12 – 03/01/2027", "Review chốt phạm vi với thầy; cập nhật manifest/annotate; quay thử 2 ngày.", "Biên bản chốt hướng + kiểm thử FPS điện thoại."],
            ["Tuần 3 – 6 (30 ngày)", "04/01 – 02/02/2027", "Quay & gán nhãn Dataset A (30 ngày); song song sửa lỗi QEVD Push-up, đo webcam thật, quay Dataset B (6 người), thử 33 vs 75 mốc, dựng 3 nhánh ML.", "Dataset A + B đủ nhãn, lõi ổn định và baseline ML."],
            ["Tuần 7 – 8", "03/02 – 16/02/2027", "Khóa mô hình, mở khóa Dataset B đánh giá độc lập; chạy toàn bộ bảng/biểu đồ Chương 4 & khôi phục lịch sử 30 ngày.", "Bộ số liệu Chương 4 tái lập được."],
            ["Tuần 9 – 11", "17/02 – 08/03/2027", "Hoàn thiện báo cáo 4 chương, kiểm thử cài đặt sạch, làm slide và diễn tập bảo vệ.", "Nộp báo cáo ĐATN và bản demo hoàn chỉnh."],
        ],
        [1.7, 2.0, 3.8, 2.5]
    )

    para(d, "Bốn câu hỏi xin GVHD xác nhận trong buổi review tuần này:", "Heading 2")
    bullet(d, "**Câu 1 (Thiết kế dữ liệu):** Thầy có đồng ý điều chỉnh phương án từ 88 video dàn dựng (8 người) sang **Dataset A (30 ngày tập thật, ~60 clip) + Dataset B (6 người độc lập 2 góc bằng điện thoại, 24 clip + 8 ngoại lệ; tổng ~92 clip chính)** hay không?")
    bullet(d, "**Câu 2 (Thuật ngữ và phạm vi khớp tay):** Cụm **'bài tập audition đa khớp xương'** thầy ghi hướng tới bài tập thể chất đa khớp chi trên (vai–khuỷu–cổ tay), hay có thêm yêu cầu theo dõi khớp ngón tay / tập khớp nhịp theo bài mẫu?")
    bullet(d, "**Câu 3 (Mô hình ~80–88 mốc):** Em xin thầy tên mô hình hoặc bài báo khoảng **80–88 điểm mốc** mà thầy từng nhắc để bổ sung khảo sát đúng đối tượng, song song với thử nghiệm so sánh 33 mốc (BlazePose) và 75 mốc (Holistic)?")
    bullet(d, "**Câu 4 (Mức độ mô hình học máy):** Việc so sánh công bằng **Rule-based FSM vs Logistic Regression vs LightGBM** trên đặc trưng sinh cơ học (đủ giải thích lỗi từng rep và phù hợp cỡ dữ liệu trước hạn 08/03/2027) đã đạt yêu cầu học thuật của thầy chưa?")

    # ===================== SECTION 7: REFERENCES =====================
    para(d, "7. TÀI LIỆU THAM KHẢO", "Heading 1")
    refs = [
        "[1] V. Bazarevsky, I. Grishchenko, K. Raveendran, T. Zhu, F. Zhang, and M. Grundmann, 'BlazePose: On-device Real-time Body Pose Tracking,' arXiv:2006.10204, 2020. https://arxiv.org/abs/2006.10204",
        "[2] T. Jiang, X. Xie, and Y. Li, 'RTMW: Real-Time Multi-Person 2D and 3D Whole-body Pose Estimation,' arXiv:2407.08634, 2024. https://arxiv.org/abs/2407.08634",
        "[3] D. Dwibedi et al., 'Counting Out Time: Class Agnostic Video Repetition Counting in the Wild,' in Proc. IEEE/CVF CVPR, 2020. https://openaccess.thecvf.com/content_CVPR_2020/papers/Dwibedi_Counting_Out_Time_Class_Agnostic_Video_Repetition_Counting_in_the_CVPR_2020_paper.pdf",
        "[4] H. Hu et al., 'TransRAC: Encoding Multi-Scale Temporal Correlation With Transformers for Repetitive Action Counting,' in Proc. IEEE/CVF CVPR, 2022. https://openaccess.thecvf.com/content/CVPR2022/papers/Hu_TransRAC_Encoding_Multi-Scale_Temporal_Correlation_With_Transformers_for_Repetitive_Action_CVPR_2022_paper.pdf",
        "[5] S. Chen and R. R. Yang, 'Pose Trainer: Correcting Exercise Posture using Pose Estimation,' arXiv:2006.11718, 2020. https://arxiv.org/abs/2006.11718",
        "[6] P. Parmar, A. Gharat, and H. Rhodin, 'Domain Knowledge-Informed Self-Supervised Representations for Workout Form Assessment,' in Proc. ECCV, 2022 (arXiv:2202.14019). https://arxiv.org/abs/2202.14019",
        "[7] L. C. Leonardo, 'CFRep: CrossFit Repetition Counting and Form Assessment Dataset,' GitHub Repository. https://github.com/lc-leonardo/CFRep",
        "[8] G. Ke et al., 'LightGBM: A Highly Efficient Gradient Boosting Decision Tree,' in Proc. NeurIPS, 2017. https://proceedings.neurips.cc/paper/2017/hash/6449f44a102fde848669bdd9eb6b76fa-Abstract.html",
        "[9] Voxel51 / Qualcomm AI Research, 'QEVD-FIT-COACH-Benchmark,' Hugging Face Datasets. https://huggingface.co/datasets/Voxel51/qualcomm-exercise-video-dataset-benchmark",
        "[10] anonymousatom, 'PushUpBench,' Hugging Face Datasets. https://huggingface.co/datasets/anonymousatom/pushupbench",
        "[11] Z. Zheng et al., 'FitAQA: Benchmarking Multimodal Exercise Action Quality Assessment,' arXiv:2608.08736 / Hugging Face Datasets (Kelly0510/FitAQA), 2026. https://huggingface.co/datasets/Kelly0510/FitAQA",
    ]
    for ref in refs:
        p = para(d, ref, "Bibliography", first_indent=False)
        p.paragraph_format.left_indent = Cm(0.85)
        p.paragraph_format.first_line_indent = Cm(-0.85)

    # Save into memory and run strict OOXML monochrome + Times New Roman pass
    buf = BytesIO()
    d.save(buf)
    buf.seek(0)
    with ZipFile(buf) as src_z, ZipFile(REF) as base_z, ZipFile(OUT, "w", ZIP_DEFLATED) as dst_z:
        for key in src_z.namelist():
            content = src_z.read(key)
            if re.match(r"word/(document|styles|header\d+|footer\d+|numbering)\.xml", key):
                doc = ET.fromstring(content)
                for el in doc.iter(W("r")):
                    if el.find(W("rPr")) is None:
                        el.insert(0, OxmlElement("w:rPr"))
                for st_el in doc.iter(W("style")):
                    if st_el.find(W("rPr")) is None:
                        st_el.append(OxmlElement("w:rPr"))
                for rpr in doc.iter(W("rPr")):
                    mono(rpr)
                for n in doc.iter():
                    for a in list(n.attrib):
                        if "theme" in ET.QName(a).localname.lower():
                            del n.attrib[a]
                    if n.tag == W("color"):
                        n.set(W("val"), BLACK)
                    if n.tag == W("rFonts"):
                        n.attrib.clear()
                        for slot in ("ascii", "hAnsi", "cs", "eastAsia"):
                            n.set(W(slot), FONT)
                    if n.tag == W("shd") and n.get(W("color")) == "auto":
                        n.set(W("color"), BLACK)
                    if n.tag == W("shd") and n.get(W("fill")) not in ("D9D9D9", "E8E8E8", "FFFFFF"):
                        n.set(W("fill"), "FFFFFF")
                content = ET.tostring(doc, encoding="UTF-8", xml_declaration=True, standalone=True)
            elif key == "word/theme/theme1.xml":
                doc = ET.fromstring(content)
                for el in doc.iter():
                    if "typeface" in el.attrib:
                        el.set("typeface", FONT)
                    if ET.QName(el).localname in ("accent1", "accent2", "accent3", "accent4", "accent5", "accent6", "hlink", "folHlink"):
                        for ch in el:
                            ch.set("val", BLACK)
                content = ET.tostring(doc, encoding="UTF-8", xml_declaration=True, standalone=True)
            elif key == "word/settings.xml":
                doc = ET.fromstring(content)
                for uf in list(doc.findall(W("updateFields"))):
                    rm(uf)
                content = ET.tostring(doc, encoding="UTF-8", xml_declaration=True, standalone=True)
            elif key in base_z.namelist() and key not in (
                "[Content_Types].xml", "word/_rels/document.xml.rels", "docProps/core.xml", "word/settings.xml", "docProps/app.xml"
            ):
                content = base_z.read(key)
            dst_z.writestr(key, content)


def audit():
    z = ZipFile(OUT)
    assert z.testzip() is None
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    errors = dict(color=0, theme=0, font=0, markdown=0, links=0, updateFields=0)
    for key in z.namelist():
        if key == "word/settings.xml":
            doc = ET.fromstring(z.read(key))
            errors["updateFields"] += len(doc.findall(".//w:updateFields", ns))
        if not re.match(r"word/(document|styles|header\d+|footer\d+|numbering)\.xml", key):
            continue
        raw = z.read(key)
        doc = ET.fromstring(raw)
        errors["theme"] += len(re.findall(r"w:\w*theme\w*=", raw.decode("utf-8"), re.I))
        errors["links"] += len(doc.xpath("//w:hyperlink", namespaces=ns))
        errors["color"] += sum(x.get(W("val")) != BLACK for x in doc.iter(W("color")))
        errors["font"] += sum(
            any(n.get(W(slot)) != FONT for slot in ("ascii", "hAnsi", "cs", "eastAsia"))
            for n in doc.iter(W("rFonts"))
        )
        for p in doc.iter(W("p")):
            txt = "".join(x.text or "" for x in p.iter(W("t")))
            errors["markdown"] += len(re.findall(r"\*\*|##|<div|\]\(|★|\x60", txt))
        if key == "word/document.xml":
            body = doc

    headings = body.xpath('//w:p[w:pPr/w:pStyle[starts-with(@w:val,"Heading")]]', namespaces=ns)
    tables = body.xpath("//w:tbl", namespaces=ns)
    rows = body.xpath("//w:tr", namespaces=ns)
    assert not any(errors.values()), f"Audit errors: {errors}"
    assert len(tables) == 8
    assert all(t.xpath("w:tr[1]/w:trPr/w:tblHeader", namespaces=ns) for t in tables)
    assert all(r.xpath("w:trPr/w:cantSplit", namespaces=ns) for r in rows)
    print(f"AUDIT PASS: {OUT.name} | Headings={len(headings)} | Tables={len(tables)} | Rows={len(rows)} | Errors={errors}")


if __name__ == "__main__":
    build()
    audit()
