# STREAK.FIT · Phân tích bài tập bằng camera đơn

Đồ án tốt nghiệp CNTT của Lê Ngọc Minh, CNTT 17-02. Giảng viên hướng dẫn Lê Trung Hiếu.

## Khởi động trên Windows

Dùng Python 3.12 x64. Mở PowerShell trong thư mục `streakfit-v2.2` sau khi clone hoặc giải nén.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe run_server.py
```

Mở [demo](http://127.0.0.1:8000/demo). Máy chủ mặc định chỉ nghe trên máy này. Không cần tài khoản. CSS đã đóng gói cục bộ. Máy khác không cần sao chép môi trường ảo. Tệp `requirements.txt` dành cho chạy ứng dụng, `requirements-lock.txt` là bộ phiên bản đã cài thử, gồm cả phụ thuộc kiểm thử.

## Trình diễn

1. Chọn bài trước khi tập. Chọn 640 × 360 nếu máy chậm. Bật camera, cấp quyền và đứng một mình trong khung. WebSocket chuyển từng ảnh JPEG tới máy chủ. Khung xương và kết luận đến từ cùng lõi Python với chế độ tải video.
2. Giữ tư thế ban đầu, thực hiện trọn chu kỳ, mở thẻ rep để đọc số đo, lỗi và tiêu chí bị khuất. Tỷ lệ đạt bằng số rep đạt chia cho số đã chấm. Không có mẫu thì hiển thị “Chưa đủ dữ liệu”.
3. Ra khỏi khung hơn một giây rồi quay lại, bấm **Chọn lại người tập**. Rep đã hoàn thành được giữ. Đổi bài hoặc **Đặt lại phiên** sẽ xóa kết quả phiên. Khi mất máy chủ, khởi động lại và bật lại camera.
4. Trước khi tắt webcam, bấm **Lưu số liệu phiên** để xuất thời gian xử lý, mã khung, FPS và số khung bỏ qua. Lặp lại ở 720p. Tệp chỉ chứa số liệu. Ghi riêng nguồn camera, cấu hình máy, độ trễ quan sát và lần mất dấu.
5. **Video kiểm thử** cho phép chọn bài, chọn tệp tối đa 150 MB, xem lại MP4 H.264 và bấm tiêu đề thẻ để tua tới thời điểm kết thúc rep. Máy chủ dọn video đã xử lý khi khởi động và khi tải lên theo tuổi và số lượng tệp.

| Bài | Số đo | Lỗi mục tiêu |
|---|---|---|
| Squat | Hông so với gối, góc gối, nghiêng thân | Thiếu sâu, nghiêng thân, chụm gối khi góc chéo đủ rõ, nhấc gót |
| Push-up | Khuỷu, trục vai–hông–cổ chân | Thiếu sâu, võng hông, nhổng hông |
| Sit-up | Gập thân, nâng chân so với chiều dài thân | Thiếu biên độ, nhấc chân |
| Pike Push-up | Khuỷu và hông | Thiếu sâu, mất chữ V |
| Good Morning | Hông và gối | Gập hông chưa đủ, khuỵu gối quá mức |

## Kiểm thử và tái lập

Các lệnh sau dùng môi trường trên. Node.js 22+ và Chrome cần cho kiểm thử giao diện.

```powershell
$env:PATH = (Resolve-Path .venv\Scripts).Path + ";" + $env:PATH
python -m unittest -v test_stage1_pipeline test_stage2_exercises test_stage3_manifest test_stage4_experiments test_annotation_tool test_acceptance
python test_pipeline.py
python test_pose_target.py
python test_research.py
python test_core_form.py
python test_server_security.py
node --check public/app.js
node --check public/core/ws_studio_engine.js
node --check public/core/ui_adapter.js
node test_studio_live.mjs
python review_cfrep.py
python check_dataset.py
```

Đối chứng CSV chạy được ngay sau khi clone. Kiểm thử so sánh cache với video cần tệp gốc và tự báo bỏ qua nếu thiếu. Dữ liệu video và cache không đưa lên Git. Trên máy có quyền sử dụng video, đặt lại `research_data/cfrep_sources` và `research_data/qevd_sources` đúng tên theo `datasets_benchmark/evaluation_manifest.json`. Các tệp nguồn phải khớp SHA-256.

```powershell
$env:STREAKFIT_BROWSER_OUTPUT = "docs/browser-local.json"
node measure_browser.mjs research_data/cfrep_sources/squat_diag_m1_6_7.mp4
python cache_landmarks.py --skip-existing
$out = "docs/run-" + (Get-Date -Format yyyyMMdd-HHmmss)
python run_chapter4_experiments.py --out-dir $out
python render_chapter4_figures.py --results "$out/CHAPTER4_RESULTS.json" --out-dir $out
```

Có thể thêm `--timing session360.json session720.json` vào lệnh thực nghiệm để nhập hai lượt đo trình duyệt cho Bảng 4.7. Chỉ dùng số đo camera vật lý trên máy bảo vệ cho nghiệm thu. Kiểm thử Chrome dùng camera giả từ tệp, mặc định tốc độ gốc. Biến `STREAKFIT_SIZE` nhận `640:360`, `1280:720` hoặc `640:480`. Đặt `STREAKFIT_SLOWDOWN=2` khi cần thử chu kỳ chậm ở máy yếu. Kết quả ghi rõ hệ số phát lại.

## Thu thập và gán nhãn

- Xem [kế hoạch](../docs/ke_hoach_hoan_thien.md) và [bàn giao](../docs/ban_giao.md). 88 vị trí quay có đường dẫn trong `datasets_benchmark/evaluation_manifest.json`. Chỉ quay khi người tham gia đồng ý. Giữ bản gốc riêng. Hai máy quay đồng bộ 90° và 45° ở 1280 × 720, 30 FPS. Bắt đầu với S01 và mười video thử.
- [Gán nhãn tại máy](http://127.0.0.1:8000/annotate). Ghi mã người chấm, giây đồng bộ, thứ tự rep và ba mốc bắt đầu, đỉnh, kết thúc. Khi không tập phải xác nhận riêng 0 rep. Với ngoại lệ, ghi mã người tham gia và khoảng theo giây. Kiểm tra chéo nhãn trước khi xem gợi ý. Mỗi lần lưu giữ bản cũ trong `annotation_history`.
- `python check_dataset.py --lock calibration.lock.json` chỉ tạo tệp mới khi đã đủ hiệu chuẩn. Lưu phiên bản cấu hình và mã cùng lần khóa. Không dùng dữ liệu chẩn đoán để chọn ngưỡng. Tạo mẫu manifest mới bằng `python datasets_benchmark/build_ground_truth_manifest.py --out candidate.json`. Không ghi đè nhãn đã kiểm tra.
- [Báo cáo sơ bộ](docs/acceptance/CHAPTER4_TABLES.md) và [kiểm kê dữ liệu](docs/data_audit.json). Các báo cáo cũ chỉ có giá trị lịch sử. Chưa được coi dữ liệu công khai đã mở xem là tập nghiệm thu độc lập.

Khi sửa giao diện, tái tạo CSS bằng `npx tailwindcss@3.4.17 --config tailwind.config.cjs -o public/utilities.css --minify`. Tạo bản chuyển máy bằng `python package_delivery.py ../streakfit-source.zip` với tên tệp mới.
