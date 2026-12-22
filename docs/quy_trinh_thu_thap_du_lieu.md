# STREAK.FIT · Sổ tay quay điện thoại và gán nhãn

**Phụ trách** Lê Ngọc Minh · **GVHD** TS. Lê Trung Hiếu · **Phiên bản đề xuất** 21/12/2026

Áp dụng sau khi thống nhất quy mô trong [kế hoạch điều hành](ke_hoach_datn_2026_2027.md). Mục tiêu là để một người khác có thể bố trí máy, tìm lại cùng một rep và kiểm tra nhãn mà không cần xem dự đoán. Mọi con số về quy mô dưới đây là dự kiến. Chỉ kiểm kê tệp đã quay, giải mã được, có đồng ý và đã kiểm tra.

> **Điểm cần nhớ tại hiện trường.** Dùng điện thoại sẵn có. Quay ngang, camera sau 1×, 1280 × 720, 30 FPS. Kiểm tra toàn thân ở cả hai tư thế biên. Với hai máy, vỗ tay một lần ở đầu và một lần ở cuối, giữ nguyên bản gốc. Không cần mua camera rời hoặc thiết bị đồng bộ.

## 1. Danh sách buổi và cách chọn đoạn

### 1.1. Dataset A · Minh, S01, một điện thoại

Dự kiến 04/01/2027 – 02/02/2027. Trong 30 ngày, người đi làm tập linh hoạt 2–3 buổi/tuần, tổng 10–12 buổi, xen ngày nghỉ phục hồi ít nhất 48 giờ giữa hai buổi. Mỗi buổi 10–15 phút, quay một clip Squat và một clip Push-up, 5–8 rep/bài. S01 dùng 1 điện thoại cho cả hai bài, góc 90° ở buổi lẻ và 45° ở buổi chẵn. Các buổi khác nhau không tạo cặp đồng bộ.

Dataset A dự kiến 20–24 clip cho S01 hoặc 40–48 clip nếu có thêm một người đồng hành cùng lịch 30 ngày. Cộng 32 clip khóa kín của Dataset B, tổng tự quay tương ứng là 52–56 clip hoặc 72–80 clip. Người đồng hành dùng mã S08, quay riêng và chia theo thứ tự buổi của mình.

| Chặng | Trọng tâm | Phân bổ dữ liệu |
|---|---|---|
| Tuần 1–2 · Buổi 1–6 | Làm quen vị trí máy và ổn định nhịp | Train · 12 clip/người |
| Tuần 3 · Buổi 7–8 | Kiểm soát pha hạ và đẩy | Validation · 4 clip/người để chọn cấu hình |
| Tuần 4 · Buổi 9–12 | Duy trì kỹ thuật, lặp điều kiện ban đầu | Temporal Test khóa kín · 4–8 clip/người |

Tuần 4 gồm cả hai ngày cuối của chu kỳ. Nếu tập đủ 12 buổi, bố trí buổi 12 vào ngày 29 hoặc 30, vẫn cách buổi trước ít nhất 48 giờ. Nếu dừng ở buổi 10 hoặc 11, chỉ tính các buổi đã quay. Ghi ngày thực tế, mã buổi, tình trạng nhãn và lý do thiếu. Không dồn buổi hoặc diễn lỗi nguy hiểm.

### 1.2. Dataset B · Sáu tình nguyện viên, S02–S07

Từng người thực hiện một hiệp Squat và một hiệp Push-up theo khả năng. Hai điện thoại quay đồng thời **cùng hiệp**. Mỗi người có hai cặp, bốn tệp. Sáu người tạo 12 cặp, 24 tệp. Không dùng S02–S07 trong A, thử máy để phát triển mô hình hoặc thử Holistic. Tập B gồm cả ngoại lệ được giữ kín đến khi khóa mô hình.

Tám clip ngoại lệ dưới đây là **tám tệp riêng**, mỗi kịch bản ghi một máy. Không tính hai lần một tệp đã dùng ở 24 clip chính. Phân công là gợi ý, có thể đổi giữa sáu người nếu ghi lại mã thật.

| Mã | Người dự kiến | Bài tham chiếu và tình huống | Trường cần lưu và phép kiểm tra |
|---|---|---|---|
| E01 | S02 | Squat, khuất gối | `occluded`, khoảng khó thấy gối |
| E02 | S03 | Push-up, khuất khuỷu | `occluded`, khoảng khó thấy khuỷu |
| E03 | S04 | Squat, mất chân ở mép ảnh | `occluded`, ghi phụ “ngoài khung” |
| E04 | S05 | Push-up, cổ tay ngoài ảnh | `occluded`, ghi phụ “ngoài khung” |
| E05 | S06 | Squat, camera chính diện | `frontal_0`, kiểm tra khả năng nhìn độ sâu |
| E06 | S07 | Push-up, camera chính diện | `frontal_0`, kiểm tra khả năng nhìn pha hạ |
| E07 | S03 | Chọn Squat, chỉ đi ngang | `non_exercise`, đếm số rep giả |
| E08 | S04 | Chọn Push-up, chỉ vẫy tay | `non_exercise`, đếm số rep giả |

Dùng vật che sát máy, không đặt vật cản trên đường vận động. Ghi khoảng ngoại lệ `[a,b)` theo giây từ đầu tệp. Góc chính diện chưa đủ để khẳng định mất bằng chứng. Người chấm phải xác nhận điều gì quan sát được. Tách đoạn còn chấm được ra khỏi mẫu số đoạn cần từ chối.

**Kiểm kê dự kiến.** Dataset A dự kiến 20–24 clip cho S01 hoặc 40–48 clip nếu có thêm một người đồng hành cùng lịch 30 ngày. Cộng 32 clip khóa kín của Dataset B, tổng tự quay tương ứng là 52–56 clip hoặc 72–80 clip. Tách riêng 10 clip thăm dò 33/75 và dữ liệu công khai. Không dùng B hoặc A test để thăm dò.

### 1.3. Chọn đoạn trước khi xem kết quả

1. Chọn trước hiệp làm việc đầu tiên sau chuẩn bị cho mỗi bài. Quay một tệp ngắn gồm đầu chờ, hiệp, cuối chờ. Ưu tiên khoảng 3–5 rep liên tiếp vừa sức. Đây là gợi ý giảm tải gán nhãn, không phải điều kiện một clip được nhận.
2. Gán toàn bộ rep trong hiệp đã chọn kể cả rep lỗi, chậm và khó chấm. Không lọc theo độ đẹp hoặc dự đoán. Nếu tệp dài ngoài dự kiến, xác định cửa sổ trước khi chạy máy, ghi `start_sec` và `end_sec`, áp cùng cửa sổ vật lý cho cả hai góc. Chỉ sử dụng khi công cụ đã đọc đúng cửa sổ.
3. Không cắt qua một rep. Ghi đoạn chuyển tư thế hoặc lần bỏ dở riêng. Nếu không có chu kỳ hoàn chỉnh, xác minh nguyên nhân trước khi ghi 0 rep. Không coi một đoạn chưa gán là âm tính.
4. Gán theo lô ngắn, ví dụ 15–20 phút rồi nghỉ. Đánh dấu tệp đang làm dở, chưa xác nhận. Nếu lỗi hiếm, ghi thiếu mẫu và giữ luật. Không yêu cầu tập tới kiệt sức để lấy nhãn dương.

## 2. Đồng ý và quyền riêng tư trước khi bấm quay

- [ ] Giải thích mục đích đồ án, hai góc quay, âm thanh, nhãn, ai được xem, nơi lưu, ngày dự kiến xóa và cách liên hệ rút đồng ý. Ghi sự đồng ý tự nguyện trước buổi.
- [ ] Tách riêng lựa chọn dùng để phân tích, cho GVHD xem, trình chiếu bảo vệ và chia sẻ công khai. Chỉ dùng trong phạm vi người tham gia đồng ý. Có thể dừng bất cứ lúc nào.
- [ ] Dùng S01–S07 và S08 nếu có trên tệp. Cất bảng nối mã với danh tính và phiếu đồng ý riêng, giới hạn quyền đọc. Tránh người ngoài khung tập, gương, tài liệu, biển số và thông tin gia đình.
- [ ] Kiểm tra đồng bộ ảnh lên đám mây, lưu vị trí và âm thanh trước khi quay. Giữ dữ liệu trong vùng lưu trữ cục bộ có kiểm soát và bản sao lưu được bảo vệ. Không đưa video riêng, phiếu đồng ý hoặc khóa định danh vào Git.
- [ ] Khi cần minh họa, tạo bản đã che thông tin nhận diện theo phạm vi cho phép, tách khỏi bản gốc. Khi có yêu cầu rút, tra mã, ngừng sử dụng và xử lý cả bản sao, đoạn cắt, đặc trưng và nhãn liên quan theo thỏa thuận. Ghi lại việc xử lý.

## 3. Dựng máy tại nhà

| Hạng mục | Thao tác | Kiểm tra ngay |
|---|---|---|
| Không gian | Sàn trống, phông dễ phân biệt, đủ sáng đều, tránh cửa sổ ngược sáng | Chỉ một người trong vùng tập, nhìn được khớp xa |
| Vị trí | Đặt máy ngang ổn định trên giá hoặc kệ chắc, ống kính cao khoảng **0,9 m**, cách tâm vùng tập **2,2–2,8 m** | Điều chỉnh theo chiều cao người, ghi khoảng cách thực. Đủ đầu, gót, bàn tay và khoảng trống khi xuống thấp |
| Góc | Quy ước 0° là trước mặt. 90° ở bên hông, 45° ở giữa hướng trước và bên, cùng phía | Đánh dấu hướng nhìn của người lúc chuẩn bị, tâm thảm và hai chân máy. Không đổi hướng giữa hai lần quay |
| Camera | Camera sau **1×**, 16:9 ngang, **1280 × 720 @ 30 FPS**, tốc độ thường | Tắt auto-FPS và chế độ chống rung làm đổi góc/cắt khung nếu có. Tránh zoom số, quay chậm, bộ lọc |
| Tệp | Ưu tiên MP4 H.264 nếu máy hỗ trợ, pin và bộ nhớ đủ, tránh thông báo chen ngang | Mở thử trên máy tính. Xem đầu, giữa và cuối, kiểm tra hướng ảnh sau giải mã |

Quay thử 10–15 giây bằng người thuộc nhóm phát triển. Với Squat kiểm tra đầu khi đứng và gót khi xuống. Với Push-up kiểm tra đầu, khuỷu, cổ tay, hông và cổ chân ở pha thấp nhất. Nếu một máy thiếu vùng quan trọng, chỉnh trước buổi chính. Khi quay B chỉ kiểm tra kỹ thuật ghi hình, không dùng kết quả mô hình để chỉ đạo quay lại.

**Lưu ý về FPS.** [check_dataset.py](../streakfit-v2.2/check_dataset.py#L29) lấy kích thước, FPS và số khung từ OpenCV, báo lỗi nếu kích thước khác 1280 × 720 hoặc `abs(fps - 30) > 0.1`. Dung sai là **30 ± 0,1 FPS**. Ví dụ 29,97 nằm trong khoảng, 25 hoặc 60 nằm ngoài. FPS trung bình đạt yêu cầu vẫn có thể đi kèm tốc độ khung biến thiên. Đối chiếu cả hai tiếng vỗ. Nếu không đạt, thử lại thiết lập, đánh dấu tệp không đạt và quay lại khi phù hợp. Không sửa metadata để qua kiểm tra.

## 4. Đồng bộ miễn phí bằng hai lần vỗ tay

1. Bật cả hai máy, chờ ổn định. Đứng trong vùng cả hai máy nhìn thấy, **vỗ tay một lần rõ ở đầu**. Đợi một nhịp rồi bắt đầu. Kết thúc hiệp, dừng động tác, **vỗ một lần ở cuối** trước khi tắt cả hai máy.
2. Với mỗi tệp, xác định khung đầu tiên hai lòng bàn tay chạm nhau ở lần vỗ đầu. Có thể dùng đỉnh âm thanh để tìm nhanh, dùng cùng quy tắc hình ảnh trên hai máy. Ghi số giây từ đầu **chính tệp đó** làm `sync_sec`, không nhập hiệu hai thời điểm vào cả hai ô.
3. Ghi thời điểm vỗ cuối trong nhật ký riêng. Độ trôi = trị tuyệt đối của chênh lệch giữa hai khoảng từ vỗ đầu tới vỗ cuối. Nếu lệch rõ, rà lại nhầm mốc, khung rơi hoặc FPS thay đổi. Đề xuất kiểm tra thủ công khi trôi quá 0,10 giây, đây là mức cảnh báo thực hành riêng.
4. Kiểm tra cùng số rep và thứ tự ở hai góc. Mốc tương đối của rep là `t_end − sync_sec`. Nếu thiếu tiếng vỗ nhưng có khung chạm tay rõ vẫn có thể dùng hình. Nếu không xác định được mốc chung, đánh dấu cặp chưa đạt, không gán 0 tùy ý.

**Ví dụ minh họa, đơn vị giây** (dùng dấu chấm khi nhập số trong ví dụ).

| Tệp | Vỗ đầu = `sync_sec` | Vỗ cuối | Thời lượng giữa hai lần vỗ | `t_end` rep 1 | Kết thúc tương đối |
|---|---:|---:|---:|---:|---:|
| 90° | 2.100 | 27.100 | 25.000 | 6.400 | 4.300 |
| 45° | 3.000 | 28.033 | 25.033 | 7.333 | 4.333 |

Độ trôi cuối là 0,033 giây. Rep 1 lệch 0,033 giây sau đồng bộ. [check_dataset.py](../streakfit-v2.2/check_dataset.py#L85) kiểm tra cặp, thứ tự và chênh lệch mốc cuối. [run_chapter4_experiments.py](../streakfit-v2.2/run_chapter4_experiments.py#L264) ghép theo người, bài, `pair_id` và `rep_id`, bỏ ghép nếu lệch quá **0,5 giây**. Đây là giới hạn ghép rep, khác với dung sai FPS và mức cảnh báo trôi đồng hồ. Vỗ cuối chỉ phục vụ kiểm tra, chưa có hiệu chỉnh trôi tự động.

## 5. Chép tệp, mã phiên và mã cặp

Chép **bản gốc** qua cáp hoặc truyền tệp giữ nguyên dữ liệu, không nén qua Zalo/Messenger. Giữ tên gốc của máy trong nhật ký, tạo tên nghiên cứu trên bản sao làm việc. So dung lượng và SHA-256 trước/sau chép nếu có thể. Đổi tên không đổi nội dung. Giữ đúng đuôi tệp thực, không đổi đuôi MOV thành MP4. Nếu cần chuyển mã, lưu riêng bản dẫn xuất và kiểm lại toàn bộ mốc.

| Trường | Quy ước đề xuất | Ví dụ |
|---|---|---|
| `subject_id` | S01 là Minh, S02–S07 là sáu người B, S08 là người đồng hành tùy chọn của A | `S03` |
| `day_id` | Chỉ A, hai chữ số D01–D30, kèm ngày lịch trong sổ | `D07` |
| `session_id` | Tập, người, ngày nếu có, phiên P01, P02… tăng theo buổi | `A_S01_D07_P03` hoặc `B_S03_P01` |
| `pair_id` | Chỉ B hai góc, mã phiên + bài + lần quay T01… Không chứa góc | `B_S03_P01_pushup_T01` |
| `video_id` | Ghép mã hiệp với góc, duy nhất cho từng tệp. Ngoại lệ thêm E01–E08 | `B_S03_P01_pushup_T01_90_side` |
| `rep_id` | Đánh 1, 2, 3… trong hiệp. Hai góc của một lần dùng chung số | `1` ở cả hai tệp |

**Ví dụ tên làm việc**

- A dùng `A_S01_D07_P03_squat_T01_90_side.mp4`. Để `pair_id` và `sync_sec` trống cho một máy.
- B dùng `B_S03_P01_pushup_T01_90_side.mp4` và `B_S03_P01_pushup_T01_45_oblique.mp4`. Hai tệp chung mã cặp, khác `video_id` và mốc vỗ đầu.
- Ngoại lệ dùng `B_S03_P01_E02_pushup_occluded.mp4`, ghi `tier=exception`, khoảng và người thật theo mã. Không tạo cặp giả.
- Nếu quay lại, đổi T01 thành T02 cho cả hai máy. Không ghép T01 của máy này với T02 của máy kia. Lưu lý do loại và lần được chọn trước khi chạy mô hình.

Nhật ký tối thiểu gồm mã trên, ngày, bài, góc, máy, phiên bản giao thức, đường dẫn, kích thước, FPS, thời lượng, mã băm, mốc đầu/cuối, tình trạng đồng ý, người chấm, tập, tình trạng kiểm tra và lý do loại. Bảng kê tệp và siêu dữ liệu được gọi là **manifest**. Các mã mới là thiết kế sau review, chưa tự động được tạo bởi mã v2.2.

## 6. Gán nhãn từng rep trên /annotate

### 6.1. Mở và nhập

1. Dùng máy chạy FastAPI, vào `/annotate` trên cùng địa chỉ cục bộ với ứng dụng. [server/app.py](../streakfit-v2.2/server/app.py#L101) giới hạn truy cập trang và API gán nhãn từ máy cục bộ. Xác nhận đúng phiên bản manifest, đúng `video_id` và đúng người trước khi lưu.
2. Xem bản gốc trước mọi gợi ý máy. Nhập mã người chấm, ví dụ `R01`. Với cặp B, điền **Mốc đồng bộ (s)** riêng cho từng video. [annotate.html](../streakfit-v2.2/public/annotate.html#L87) có ô bước 0,001 giây, [đọc lại](../streakfit-v2.2/public/annotate.html#L172) và [gửi sync_sec](../streakfit-v2.2/public/annotate.html#L287). [annotation_api.py](../streakfit-v2.2/server/annotation_api.py#L195) yêu cầu mốc hợp lệ khi có cặp và [lưu cùng nhãn](../streakfit-v2.2/server/annotation_api.py#L234).
3. Dừng ở đáy, chọn **+ Thêm rep**. Sửa cả ba mốc mặc định, chọn trạng thái và đánh dấu tất cả lỗi thấy rõ. Đơn vị là giây tính từ đầu tệp gốc, không trừ `sync_sec` trước khi nhập.
4. Ngoại lệ nhập mã người và khoảng, ví dụ `2.5,6.0` nghĩa là từ giây 2,5 tới trước giây 6. Chỉ chọn **Xác nhận 0 rep** khi đã xem và xác minh thực sự không có rep. Nếu khuất nhưng vẫn xác định được chu kỳ, ghi chu kỳ và trạng thái tương ứng.
5. Soát thứ tự, nhãn và thời gian rồi chọn **Lưu & Xác nhận**. Mở lại để đối chiếu. API lưu nhãn vào manifest, vì vậy cần bản độc lập cho người thứ hai. Không ghi chồng khi chưa lưu nhãn ban đầu.

### 6.2. Quy ước thời gian

| Mốc | Squat | Push-up |
|---|---|---|
| `t_start` | Bắt đầu hạ hông từ tư thế trên | Bắt đầu gập khuỷu hạ thân |
| `t_peak` | Điểm thấp nhất trước khi đứng lên | Điểm thấp nhất trước pha đẩy |
| `t_end` | Kết thúc đi lên, trước lần hạ kế tiếp | Kết thúc đẩy, trước lần gập kế tiếp |

Nếu đáy kéo dài, lấy khung cuối ở đáy trước khi đi lên. Dùng cùng quy tắc cho cả hai máy. Duy trì `0 ≤ t_start < t_peak < t_end ≤ thời lượng` trong cửa sổ được chọn. Lần kế tiếp không bắt đầu trước khi lần trước kết thúc. Với lần hạ nông nhưng quay về rõ, vẫn ghi rep và xem xét lỗi.

Không tự tạo mốc ở một góc khi mất toàn bộ chu kỳ. Nếu đối chiếu cặp giúp xác định cùng sự kiện, ghi nguồn hỗ trợ và giữ trạng thái không đủ bằng chứng ở góc khuất. Nếu không khôi phục được thời gian đáng tin cậy, loại khỏi phân tích cặp hoàn chỉnh, báo số thiếu và lý do.

### 6.3. Trạng thái, mã lỗi và giới hạn quan sát

| Giá trị | Quyết định của người chấm | `gt_faults` |
|---|---|---|
| `valid` · Đạt | Quan sát đủ các tiêu chí áp dụng cho bài và góc, không thấy lỗi | `[]` |
| `fault` · Lỗi | Có ít nhất một dấu hiệu rõ, ghi mọi lỗi xác nhận được | Danh sách mã đúng bài, không rỗng |
| `unassessable` · Không chấm | Nhận ra rep nhưng thiếu bằng chứng để kết luận do khuất, mờ, ngoài khung hoặc góc không phù hợp | `[]` và ghi lý do riêng |

| Bài | Mã theo [danh mục v2.2](../streakfit-v2.2/datasets_benchmark/build_ground_truth_manifest.py#L18) | Dấu hiệu cần xem lại |
|---|---|---|
| Squat | `shallow_squat`, `forward_lean` | Độ sâu hông so với gối ở đáy, trục vai–hông nghiêng về trước quá mức theo mẫu chuẩn |
| Squat | `knee_valgus`, `heel_rise` | Gối dịch vào trong khi quan sát được ở góc 45°, gót nhấc khỏi sàn |
| Push-up | `shallow_pushup` | Pha hạ ngắn so với mẫu chuẩn, khuỷu chưa gập đủ ở đáy |
| Push-up | `hip_sag`, `hip_pike` | Hông thấp hoặc cao rõ so với đường vai–cổ chân trong pha tương ứng |

Trước khi thu chính thức, hai người chấm thống nhất ví dụ đạt, lỗi và sát biên cho mỗi mã trên clip phát triển. Ghi phiên bản tiêu chí và khung minh họa. Không dùng ngưỡng mô hình làm đáp án. Nếu rep vừa hạ nông vừa võng hông, ghi `["shallow_pushup", "hip_sag"]`. Mỗi góc có nhãn quan sát riêng. Một lỗi không nhìn được cần ghi là chưa quan sát, không dùng như mẫu âm cho lỗi đó. Lưu riêng danh sách thiếu quan sát cho tới khi manifest hỗ trợ. [Bộ tính chỉ số](../streakfit-v2.2/run_chapter4_experiments.py#L224) hiện giới hạn đánh giá `knee_valgus` ở `45_oblique`.

### 6.4. Kiểm tra chéo độc lập tối thiểu 20%

- Lập danh sách rep vật lý, tính mỗi cặp hai góc một lần. Chọn ngẫu nhiên có phân tầng theo tập, người, bài, ngày và trạng thái. Ghi hạt giống và danh sách chọn. Lấy ít nhất `ceil(0,20 × N)` rep vật lý trong từng tập, kiểm cả hai góc nếu có. Ví dụ 41 rep cần ít nhất 9. Kiểm riêng cả tám khoảng ngoại lệ.
- R02 chấm bản trống, không thấy nhãn R01 hoặc gợi ý. Giữ hai phiên bản, mã người chấm và ngày chấm. Không dùng nút lưu hai lần trên cùng bản để thay cho kiểm tra độc lập.
- Trước phân xử, báo tỷ lệ đồng thuận ba trạng thái, bất đồng từng mã lỗi và chênh lệch tuyệt đối mốc cuối. Soát các rep thiếu/dư, khác trạng thái, khác mã hoặc lệch quá 0,5 giây. Nếu có thể, báo thêm Cohen’s kappa cho trạng thái.
- Xem lại cùng nhau, ghi lý do và nhãn cuối, nhờ người có chuyên môn khi còn tranh chấp. Nếu thiếu bằng chứng, giữ Không chấm. Không dùng dự đoán để phân xử.

## 7. Chia tập và khóa dữ liệu

| Phần | Mốc | Tệp dự kiến | Quyền sử dụng |
|---|---|---:|---|
| A Train | Buổi 1–6 | 12/người | Học tham số, chuẩn hóa và thống kê lớp |
| A Validation | Buổi 7–8 | 4/người | Chọn ngưỡng, siêu tham số và mô hình |
| A Temporal Test khóa kín | Buổi 9–12 nếu có | 4–8/người | Kiểm tra các buổi sau của cùng người |
| B test kín | S02–S07 | 24 + 8 | Kiểm tra người mới, góc và ngoại lệ, báo riêng từng người |

- Gán tập theo người và số thứ tự buổi gốc trước khi cắt, trích mốc hoặc tạo bản dẫn xuất. Hai góc cùng rep, mọi đoạn cắt và bản chuyển mã luôn ở cùng tập. Kiểm cả SHA-256, phiên, mã cặp và khoảng thời gian vì bản mã hóa lại có thể khác mã băm.
- Không dùng A test hoặc B để chọn đặc trưng, thống kê chuẩn hóa, thay đổi luật, chỉnh ngưỡng, thử Holistic hoặc dừng huấn luyện. Cho phép kiểm kê, kiểm tra đồng bộ và gán nhãn độc lập trong kho kín. Khóa danh sách tệp, nhãn, phiên bản mã và cấu hình trước khi đánh giá.
- Tách báo cáo A và B. Trong B ghi S02…S07, bài, góc, số cặp đủ, số rep, lỗi, độ phủ và lý do loại. Không cộng hai góc thành hai động tác độc lập. Báo riêng số rep giả ở đoạn không tập và quyết định thiếu căn cứ ở đoạn mất quan sát. N/A nếu không có mẫu.
- Sau mở test, mọi thay đổi phải ghi phiên bản và lý do. Nếu chạy lại để chỉnh mô hình, phân biệt kết quả thăm dò với lần đánh giá khóa đầu tiên.

## 8. Công cụ cần cập nhật sau tuần nghiên cứu

**Không dùng nguyên bộ sinh manifest cũ cho A/B.** Từ 21–27/12 chỉ nghiên cứu và soạn tài liệu. Các thay đổi dưới đây là việc sau buổi review. Sao lưu nhãn hiện có, dùng manifest phiên bản mới, không ghi đè dữ liệu lịch sử.

| Tệp | Hành vi đã kiểm tra | Việc cần làm và ca thử |
|---|---|---|
| [build_ground_truth_manifest.py](../streakfit-v2.2/datasets_benchmark/build_ground_truth_manifest.py#L107) | Tạo thiết kế 8 người, 5 bài, 20 ngoại lệ, S01–S02 hiệu chuẩn. Tập hợp lệ hiện là `calibration` và `test` | Bổ sung A/B, ngày, phiên, lần quay, tập train/val/test theo thời gian hoặc người, trường thiếu quan sát. A không có cặp. Thử hai ngày cùng bài không trùng ID |
| [check_dataset.py](../streakfit-v2.2/check_dataset.py#L62) | Lọc nguồn `self_collected_dual_cam` và yêu cầu cặp cho bài tập tự quay, kiểm kích thước, FPS, mã băm và đồng bộ | Nhận diện cả A một máy, kiểm ngày, người, cặp B, ngoại lệ và rò rỉ. Thử 29,97/25 FPS, thiếu một góc, khác tập và lặp tệp |
| [annotation_api.py](../streakfit-v2.2/server/annotation_api.py#L195) | Đã hỗ trợ `sync_sec` và xác minh tệp. Logic ngoại lệ cũ loại S01 và S02. Lưu nhãn vào bản đang mở | Xác thực theo nhóm mới để S02 hợp lệ ở B. Hỗ trợ hai lượt chấm riêng, lý do thiếu quan sát và dữ liệu vỗ cuối. Thử lưu độc lập không ghi đè |

Khi đổi tên tập, rà cả [run_chapter4_experiments.py](../streakfit-v2.2/run_chapter4_experiments.py#L353) vì mã hiện loại `calibration` theo tên. Chỉ cho phép đúng danh sách kiểm thử đã khóa vào bảng kết quả. Kiểm tra lại [annotate.html](../streakfit-v2.2/public/annotate.html) nếu thêm trường. Trong lúc chờ cập nhật, không dựng cặp giả cho A, không đổi mã S02 để lách kiểm tra và không chạy báo cáo chính thức.

## 9. Checklist rời buổi quay

- [ ] Xác nhận phạm vi đồng ý, mã người và ngày. Giữ phiếu riêng.
- [ ] Đã kiểm tra bản gốc mở được, đủ khung, đúng góc, FPS và hướng. Nếu là B hai góc, có hai lần vỗ, hai mốc đầu và số đo trôi.
- [ ] Mỗi tệp có mã riêng, cặp đúng hiệp, đường dẫn, mã băm, bản sao lưu và trạng thái gán nhãn. Tệp lỗi có lý do.
- [ ] Khóa đúng tập. Không để người phát triển xem điểm test trước khi khóa mô hình.
- [ ] Trước khi nghiệm thu, đối chiếu số thực thu với 12 clip Train, 4 Validation và 4–8 Temporal Test mỗi người ở A, cùng 24 + 8 ở B, hoàn tất kiểm tra chéo, lưu biên bản phân xử và danh sách loại.
