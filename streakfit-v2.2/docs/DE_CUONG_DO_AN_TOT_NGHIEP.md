# ĐỀ CƯƠNG ĐỒ ÁN TỐT NGHIỆP

**ĐẠI HỌC ĐẠI NAM**  
**KHOA CÔNG NGHỆ THÔNG TIN**

---

**TÊN ĐỀ TÀI:** NGHIÊN CỨU VÀ XÂY DỰNG HỆ THỐNG PHÂN TÍCH, ĐÁNH GIÁ HOẠT ĐỘNG THỂ CHẤT THỜI GIAN THỰC BẰNG THỊ GIÁC MÁY TÍNH VÀ SINH CƠ HỌC (STREAK.FIT)

- **Giảng viên hướng dẫn:** Thầy Lê Trung Hiếu
- **Sinh viên thực hiện:** Lê Ngọc Minh
- **Mã sinh viên:** 1771020471
- **Lớp:** CNTT 17-02
- **Địa điểm – Năm:** HÀ NỘI – 2026

---

## 1. THÔNG TIN CHUNG

- **Tên đề tài tiếng Việt:** Nghiên cứu và xây dựng hệ thống phân tích, đánh giá hoạt động thể chất thời gian thực bằng thị giác máy tính và sinh cơ học (STREAK.FIT).
- **Tên đề tài tiếng Anh:** Research and Development of a Real-Time Physical Activity Analysis and Assessment System Using Computer Vision and Biomechanics (STREAK.FIT).
- **Sinh viên thực hiện:** Lê Ngọc Minh – 1771020471.
- **Lớp/Ngành:** CNTT 17-02 – Ngành Công nghệ thông tin.
- **Giảng viên hướng dẫn:** Thầy Lê Trung Hiếu.
- **Thời gian thực hiện:** Từ ngày 01/10/2026 đến ngày 15/12/2026.

---

## 2. LÝ DO CHỌN ĐỀ TÀI

Nhu cầu tự tập luyện thể chất tại nhà ngày càng phổ biến đối với sinh viên và người đi làm vì tiết kiệm thời gian và chi phí. Tuy nhiên, khi tự tập mà không có huấn luyện viên quan sát, người tập rất dễ thực hiện sai kỹ thuật ở hai bài tập cơ bản là Squat và Push-up. Các lỗi thường gặp như hạ người chưa đủ sâu, đổ lưng về phía trước quá nhiều gây áp lực lên vùng thắt lưng L4–L5, chụm hai đầu gối vào trong gây hại cho dây chằng khớp gối, hoặc võng hông khi chống đẩy đều làm giảm hiệu quả rèn luyện và dễ dẫn đến chấn thương nếu kéo dài [1, 2, 3].

Các giải pháp hỗ trợ tập luyện hiện nay vẫn còn nhiều hạn chế. Chi phí thuê huấn luyện viên cá nhân khá cao đối với đa số người dùng phổ thông. Các ứng dụng tập luyện trên điện thoại chủ yếu phát video mẫu để người dùng tự bắt chước chứ chưa quan sát và nhắc lỗi trực tiếp được. Trong khi đó, đồng hồ thông minh hay vòng đeo tay chỉ đo được nhịp tim và đếm bước chân, không thể đánh giá tư thế khớp gối, khuỷu tay hay độ thẳng của cột sống. Vì vậy, xây dựng một hệ thống phân tích và góp ý kỹ thuật từng động tác theo thời gian thực ngay trên webcam máy tính hoặc camera điện thoại đặt trên giá đỡ là bài toán có giá trị ứng dụng thiết thực.

Khi đưa bài toán nhận diện tư thế người từ camera thường vào sử dụng thực tế, hệ thống phải xử lý nhiều khó khăn về mặt kỹ thuật. Trước hết, camera máy tính, webcam và điện thoại có tỷ lệ khung hình khác nhau như 16:9, 4:3 hoặc 9:16. Nếu tính góc khớp trực tiếp trên tọa độ ảnh chuẩn hóa từ 0 đến 1, góc đo được sẽ bị méo đáng kể theo khung hình. Thứ hai, tọa độ khớp trả về từ các mô hình gọn nhẹ thường bị rung khi người tập giữ nguyên tư thế, nhưng nếu làm mượt quá mạnh bằng bộ lọc thông thường thì góc khớp lại bị trễ khi người tập hạ hoặc đẩy nhanh. Thứ ba, ở góc quay ngang hoặc góc chéo, tay chân ở phía xa dễ bị thân người che khuất gây nhảy góc bất thường; ở góc quay chính diện, chuyển động gập gối diễn ra theo chiều sâu nên đo góc 2D không còn chính xác; còn khi có người đi ngang phía sau, khung xương có thể bị bắt nhầm sang người khác.

Bên cạnh đó, các bộ đếm góc đơn giản rất dễ bị đánh lừa bởi những cử động không phải bài tập như ngồi trên ghế gập tay, đứng vẫy tay hoặc chuyển từ tư thế chống cẳng tay sang chống tay. Các mô hình học sâu phân loại cả đoạn video tuy có thể đưa ra nhãn đúng hoặc sai, nhưng khó giải thích cụ thể người tập sai ở khớp nào, sai bao nhiêu độ và thường giảm độ chính xác khi đổi người tập hoặc đổi góc máy. Ngoài ra, cách tính thời gian phạm lỗi theo số lượng khung hình cũng gây sai lệch khi thiết bị ghi hình chạy ở các tốc độ khác nhau như 24, 30 hay 60 khung hình/giây.

Từ các vấn đề trên, đề tài chọn hướng kết hợp mô hình nhận diện 33 điểm mốc cơ thể MediaPipe BlazePose [4] với tầng xử lý tín hiệu và đánh giá sinh cơ học theo thời gian thực. Hướng làm này giúp hệ thống vừa chỉ ra rõ từng lỗi kỹ thuật theo chuẩn NSCA, IPF và ACSM [2, 3], vừa chạy trực tiếp trên trình duyệt web để giữ riêng tư hình ảnh của người tập mà không cần đầu tư máy chủ cấu hình cao.

---

## 3. MỤC TIÊU ĐỀ TÀI

### 3.1. Mục tiêu tổng quát
Nghiên cứu, thiết kế và xây dựng hệ thống STREAK.FIT hỗ trợ phân tích, đếm số lần lặp lại và đánh giá kỹ thuật từng cử động theo thời gian thực cho hai bài tập Squat và Push-up bằng camera thông thường, đồng thời kiểm chứng định lượng độ chính xác và giới hạn theo góc quay trên các bộ dữ liệu thực tế công khai.

### 3.2. Mục tiêu cụ thể
- Khảo sát các công trình liên quan về ước lượng tư thế người, phương pháp lọc nhiễu tín hiệu khớp theo vận tốc, máy trạng thái hữu hạn có trễ và các tiêu chuẩn sinh cơ học của Squat và Push-up.
- Thiết kế và cài đặt lõi phân tích sinh cơ học thời gian thực chạy đồng nhất trên cả trình duyệt web và máy chủ Python từ cùng một tệp cấu hình ngưỡng, bao gồm: quy đổi tọa độ chống méo khung hình, lọc nhiễu 1€ Filter có tự đặt lại khi mất dấu khớp, hợp nhất góc hai bên mượt kết hợp chặn xung nhảy góc, khóa đúng người tập chính, tự chọn phép đo 2D hoặc 3D theo góc quay, máy trạng thái 5 pha, kiểm soát chuyển động giả, đánh giá lỗi tư thế theo thời gian thực và tách riêng các lần tập bị che khuất không đủ dữ liệu để chấm.
- Xây dựng hoàn chỉnh ứng dụng web có cấu trúc tách rời phần lõi xử lý AI khỏi giao diện hiển thị, hỗ trợ tập trực tiếp qua webcam, tải video lên để phân tích và xuất video gắn khung xương cùng chi tiết lỗi từng lần lặp, nhắc lỗi bằng giọng nói tiếng Việt, lưu lịch sử tập luyện và quản trị người dùng.
- Xây dựng bộ kiểm thử tự động và quy trình thực nghiệm tái lập để đánh giá hiệu quả từng thuật toán, kiểm tra sự đồng nhất giữa hai môi trường Python và JavaScript, đo tốc độ xử lý thực tế và phân tích rõ các trường hợp sai số theo góc quay.

---

## 4. ĐỐI TƯỢNG VÀ PHẠM VI

### 4.1. Đối tượng nghiên cứu và đối tượng sử dụng
Đối tượng nghiên cứu của đề tài là luồng hình ảnh màu từ camera đơn, chuỗi 33 điểm mốc giải phẫu 2D và 3D theo thời gian, các góc động học khớp xương (khớp gối, khớp hông, khớp khuỷu tay, độ nghiêng thân người, trục vai – hông – cổ chân và độ dịch chuyển cổ tay), các thuật toán lọc tín hiệu, máy trạng thái sinh cơ học và phương pháp đánh giá định lượng theo từng lần lặp.

Đối tượng sử dụng của hệ thống bao gồm người tự tập luyện tại nhà hoặc phòng tập (sử dụng webcam trực tiếp hoặc tải video lên để kiểm tra kỹ thuật), quản trị viên hệ thống (quản lý tài khoản và cấu hình thử thách luyện tập) và giảng viên hoặc người nghiên cứu cần kiểm chứng số liệu theo góc quay.

### 4.2. Phạm vi đề tài
- Phạm vi chuyên môn: Tập trung phân tích từng cử động theo thời gian thực cho hai bài tập Squat và Push-up, gồm đếm số lần lặp, phân loại ba mức kết quả cho từng lần lặp (đạt chuẩn, phạm lỗi kèm lý do cụ thể, chưa đủ dữ liệu quan sát), lọc các hành vi chuyển động giả và ước lượng lượng calo tiêu hao theo hệ số MET. Ứng dụng đi kèm các chức năng phân tích video tải lên, đăng ký xác thực OTP, lưu lịch sử tập, xếp hạng ELO, chuỗi ngày tập liên tục và gợi ý giáo án tập luyện.
- Phạm vi người dùng và môi trường quay: Theo dõi một người tập chính trong khung hình dưới điều kiện ánh sáng sinh hoạt thông thường, có cơ chế khóa thân người nhằm hạn chế bắt nhầm khi có người đi ngang phía sau.
- Phạm vi dữ liệu: Kết hợp dữ liệu mô phỏng có kiểm soát nhiễu và các tập video người thật công khai có kiểm tra toàn vẹn tệp bằng mã băm SHA-256 gồm CFRep [5], Qualcomm QEVD-FIT-COACH [6], PushUpBench, Kaggle Push-up và Mendeley v3, cùng một số video kiểm thử đa góc quay thực tế.
- Phạm vi công nghệ: Phát triển trên nền tảng web sử dụng Python, FastAPI, OpenCV, MediaPipe BlazePose (bản Python và bản WebGL), JavaScript, HTML5 Canvas, SQLite và Node.js phục vụ kiểm thử đối chiếu.
- Nội dung chưa thực hiện: Chưa chấm điểm đồng thời nhiều người tập cùng lúc; chưa theo dõi dụng cụ tạ rời; chưa phát triển ứng dụng di động riêng cho iOS và Android; không thay thế đánh giá y khoa chuyên sâu; chưa xây dựng chế độ tập theo nhịp nhạc tương tác và chưa tổ chức gán nhãn đồng thuận quy mô lớn bởi hai chuyên gia thể thao độc lập. Các nội dung này được định hướng cho giai đoạn phát triển tiếp theo.

---

## 5. PHƯƠNG PHÁP VÀ CÔNG NGHỆ DỰ KIẾN

### 5.1. Phương pháp thực hiện
Đề tài được thực hiện theo năm bước chính:
- Khảo sát tài liệu và các nghiên cứu trước đây về ước lượng tư thế và chấm điểm bài tập như OpenPose, MediaPipe BlazePose, Pose Trainer và RepNet; tìm hiểu nguyên lý bộ lọc 1€ Filter và chuẩn sinh cơ học NSCA, IPF, ACSM, MET.
- Thu thập và phân tích yêu cầu bài toán: liệt kê các lỗi kỹ thuật thường gặp của Squat và Push-up, các góc quay hay gây che khuất và các tình huống dễ gây đếm nhầm, từ đó viết tài liệu đặc tả yêu cầu phần mềm và đặc tả ngưỡng sinh cơ học.
- Phân tích và thiết kế giải pháp: thiết kế kiến trúc gồm hai động cơ chạy song song trên trình duyệt và máy chủ, tách rời phần lõi AI khỏi giao diện web; thiết kế công thức hình học, thuật toán lọc nhiễu, hợp nhất hai bên, khóa người tập, máy trạng thái 5 pha, cơ sở dữ liệu SQLite và hệ thống API.
- Cài đặt hệ thống và tổ chức thực nghiệm: lập trình đồng bộ lõi phân tích trên Python và JavaScript dùng chung tệp cấu hình; hoàn thiện giao diện tập trực tiếp và xử lý video tải lên; xây dựng kịch bản tải dữ liệu cố định và lưu đệm tọa độ khớp để các cấu hình thử nghiệm dùng chung một đầu vào.
- Kiểm thử, đánh giá và phân tích lỗi: viết bộ kiểm thử tự động cho thuật toán và bảo mật máy chủ, đối chiếu sự trùng khớp giữa Python và JavaScript, chạy thử nghiệm so sánh khi bật hoặc tắt từng thành phần, đo tốc độ khung hình trên trình duyệt và phân tích nguyên nhân các ca sai số.

### 5.2. Công nghệ, công cụ dự kiến

| Hạng mục | Công nghệ / công cụ dự kiến | Mục đích sử dụng |
| :--- | :--- | :--- |
| Ngôn ngữ lập trình | Python 3.10+, JavaScript (ES6+), HTML5, CSS3 | Xây dựng lõi phân tích sinh cơ học trên máy chủ và trình duyệt, phát triển máy chủ web và giao diện hiển thị. |
| Cơ sở dữ liệu | SQLite | Lưu trữ hồ sơ người dùng, nhật ký buổi tập, điểm kỹ thuật, điểm ELO, chuỗi ngày tập, mã OTP và thông tin sự kiện. |
| Framework / nền tảng | FastAPI, Uvicorn, MediaPipe BlazePose (Python & WebGL), OpenCV, WebSocket, Web Speech API, Groq LLM API | Nhận diện 33 điểm mốc cơ thể thời gian thực; cung cấp API, kênh truyền dự phòng WebSocket, xuất video H.264 gắn khung xương và phản hồi giọng nói hoặc giáo án. |
| Thiết kế / kiểm thử | Python unittest, Node.js, Chrome Headless, Matplotlib, FFmpeg, Mermaid | Chạy kiểm thử tự động, đối chiếu Python với JavaScript, kiểm thử bảo mật, đo hiệu năng trên trình duyệt, vẽ biểu đồ kết quả và sơ đồ kiến trúc. |
| Quản lý mã nguồn | Git, GitHub | Quản lý phiên bản mã nguồn, lưu trữ tài liệu và các kịch bản tái lập thực nghiệm. |

*Công nghệ và công cụ có thể được điều chỉnh trong quá trình thực hiện sau khi thống nhất với giảng viên hướng dẫn.*

---

## 6. NỘI DUNG THỰC HIỆN

- Tìm hiểu cơ sở lý thuyết và các giải pháp liên quan: nghiên cứu mô hình 33 điểm mốc 2D và 3D của MediaPipe BlazePose, phép quy đổi tọa độ đẳng hướng, bộ lọc thích nghi vận tốc 1€ Filter, các chuẩn sinh cơ học NSCA, IPF, ACSM và so sánh giữa hướng luật sinh cơ học minh bạch với mô hình học sâu hộp đen.
- Khảo sát và phân tích yêu cầu: xác định yêu cầu chức năng, yêu cầu phi chức năng, vai trò người dùng, danh sách lỗi kỹ thuật cần bắt và các chuyển động giả cần chặn; hoàn thiện tài liệu đặc tả yêu cầu và đặc tả sinh cơ học.
- Thiết kế giải pháp: xây dựng kiến trúc tổng thể tách rời lõi và giao diện; thiết kế tệp cấu hình tham số dùng chung; thiết kế thuật toán lọc nhiễu, hợp nhất góc hai bên, khóa người tập, tự chuyển đổi 2D và 3D theo góc quay, máy trạng thái 5 pha, kiểm soát chuyển động giả, chấm lỗi theo thời gian và phân loại trạng thái thiếu dữ liệu; thiết kế cơ sở dữ liệu và giao tiếp API.
- Xây dựng và triển khai: cài đặt lõi phân tích bằng Python và JavaScript, máy chủ FastAPI, cơ sở dữ liệu SQLite, giao diện tập trực tiếp qua webcam, chức năng tải video phân tích xuất tệp H.264 gắn thông số và các màn hình quản trị, bảng xếp hạng.
- Kiểm thử và thực nghiệm: chạy bộ kiểm thử tự động, kiểm chứng sự đồng nhất giữa Python và JavaScript, đánh giá hiệu quả từng mô-đun trên dữ liệu mô phỏng và dữ liệu video người thật công khai, đồng thời đo tốc độ xử lý thực tế trên CPU và trình duyệt WebGL.
- Hoàn thiện sản phẩm và báo cáo: tổng hợp số liệu, biểu đồ, phân tích các hạn chế theo góc quay, viết báo cáo đồ án tốt nghiệp 5 chương và chuẩn bị tài liệu hướng dẫn cài đặt, sử dụng.

---

## 7. SẢN PHẨM DỰ KIẾN

- ☐ Báo cáo đồ án tốt nghiệp gồm 5 chương theo quy chuẩn của Khoa Công nghệ thông tin, Đại học Đại Nam, kèm tài liệu đặc tả yêu cầu phần mềm và đặc tả sinh cơ học.
- ☐ Mã nguồn chương trình gồm lõi phân tích bằng Python và JavaScript, máy chủ FastAPI, giao diện web, bộ kiểm thử tự động và kịch bản đánh giá thực nghiệm, bàn giao qua kho lưu trữ GitHub.
- ☐ Ứng dụng web STREAK.FIT chạy cục bộ, hỗ trợ phân tích trực tiếp qua webcam, tải video lên để xuất tệp H.264 gắn khung xương cùng thông số từng lần lặp và bảng quản trị.
- ☐ Cơ sở dữ liệu SQLite gồm 5 bảng chính và bộ danh sách dữ liệu kiểm chứng cố định mã băm SHA-256 phục vụ tái lập kết quả thực nghiệm.
- ☐ Bộ kết quả thực nghiệm và đánh giá gồm các bảng đối chứng, biểu đồ, nhật ký đo hiệu năng trình duyệt và phần phân tích sai số theo góc quay.
- ☐ Tài liệu hướng dẫn cài đặt, khởi chạy hệ thống, chạy kiểm thử và tái lập thực nghiệm.
- ☐ Bài trình chiếu bảo vệ, kịch bản chạy thử trực tiếp qua webcam hoặc video và công cụ hỗ trợ tạo phiếu chấm kỹ thuật độc lập.

---

## 8. TIÊU CHÍ ĐÁNH GIÁ KẾT QUẢ

Kết quả của đồ án được kiểm chứng theo ba nhóm tiêu chí định lượng cụ thể gắn với mục tiêu đề tài:

1. Độ chính xác đếm chu kỳ, nhận diện lỗi và chống đếm nhầm: Trên dữ liệu mô phỏng có ghép mốc thời gian, hệ thống cần đếm đúng và nhận diện đúng toàn bộ mã lỗi kỹ thuật. Trên các tập video người thật công khai có nhãn từng lần lặp, chỉ số F1 phát hiện chu kỳ đạt từ 0,85 trở lên ở góc quay phù hợp hoặc khi có hỗ trợ 3D ở góc chính diện; tỷ lệ báo động giả trên nhóm video không phải bài tập đạt 0%; đồng thời tách đúng trạng thái chưa đủ dữ liệu khi các khớp quan trọng bị che khuất. Tiêu chí được kiểm tra bằng chương trình so khớp tự động theo cửa sổ thời gian.
2. Tính đồng nhất giữa hai môi trường thực thi và hiệu quả từng cải tiến thuật toán: Lõi Python và lõi JavaScript phải cho kết quả trùng khớp 100% về số lần lặp, mã lỗi và điểm kỹ thuật trên các kịch bản kiểm thử và video đối chứng, đồng thời nhất quán giữa chạy dòng lệnh và chạy qua API tải video. Các thực nghiệm so sánh phải chứng minh được việc khử sai số góc do tỷ lệ khung hình, giảm rõ rệt nhiễu rung khi giữ tư thế tĩnh, giữ kết quả chấm võng hông ổn định giữa các mức 24, 30 và 60 khung hình/giây, và giữ khóa đúng người tập chính khi có người đi ngang.
3. Hiệu năng thời gian thực, độ ổn định ứng dụng và bảo mật: Thời gian xử lý riêng của phần toán học, bộ lọc và máy trạng thái dưới 1 ms mỗi khung hình; luồng phân tích webcam trên trình duyệt bằng WebGL đạt tối thiểu 20 khung hình/giây ở độ phân giải 640 × 360 trên máy tính có đồ họa tích hợp phổ thông và có cơ chế chuyển dự phòng sang WebSocket; chức năng tải video xuất được tệp H.264 phát ổn định trên trình duyệt; các kiểm thử bảo mật về đăng nhập, băm mật khẩu và an toàn đường dẫn tệp đều đạt.

---

## 9. KẾ HOẠCH THỰC HIỆN

| Tuần / Giai đoạn | Nội dung công việc | Kết quả dự kiến | Xác nhận GVHD |
| :--- | :--- | :--- | :--- |
| Tuần 1 | Tìm hiểu đề tài, đọc tài liệu về ước lượng tư thế, lọc tín hiệu vận tốc và chuẩn sinh cơ học thể thao. | Đề cương đề tài, danh mục tài liệu tham khảo và bản mô tả bài toán. | |
| Tuần 2 – 3 | Khảo sát, phân tích yêu cầu chức năng và phi chức năng; tổng hợp các lỗi kỹ thuật và tình huống chuyển động giả. | Tài liệu đặc tả yêu cầu phần mềm và đặc tả quy tắc sinh cơ học. | |
| Tuần 4 – 5 | Thiết kế kiến trúc hệ thống tách rời lõi và giao diện, lược đồ cơ sở dữ liệu SQLite, API và thuật toán lõi. | Sơ đồ kiến trúc, thiết kế cơ sở dữ liệu và tài liệu thiết kế thuật toán. | |
| Tuần 6 – 7 | Lập trình lõi phân tích bằng Python và JavaScript, máy chủ FastAPI, giao diện webcam trực tiếp và xử lý video tải lên. | Phiên bản ứng dụng chạy ổn định cả chế độ webcam trực tiếp và tải video. | |
| Tuần 8 | Viết kiểm thử tự động, đối chiếu Python với JavaScript, chạy thực nghiệm trên video công khai, đo hiệu năng và hiệu chỉnh ngưỡng. | Bộ số liệu thực nghiệm, biểu đồ và bảng phân tích sai số. | |
| Tuần 9 | Hoàn thiện mã nguồn, chỉnh sửa giao diện trình diễn và viết hoàn chỉnh báo cáo đồ án tốt nghiệp 5 chương. | Sản phẩm hoàn thiện và bản thảo báo cáo đồ án tốt nghiệp. | |
| Tuần 10 | Chỉnh sửa báo cáo theo góp ý của giảng viên hướng dẫn; chuẩn bị slide và chạy thử kịch bản trình diễn trực tiếp. | Báo cáo chính thức, bài trình chiếu và kịch bản bảo vệ. | |

*Kế hoạch trên có thể điều chỉnh theo lịch học kỳ và trao đổi định kỳ với giảng viên hướng dẫn.*

---

## 10. DỰ KIẾN BỐ CỤC BÁO CÁO

Báo cáo đồ án tốt nghiệp gồm 05 chương theo đúng khung quy định của Khoa Công nghệ thông tin, Đại học Đại Nam:

- **Chương 1. Giới thiệu đề tài:** Trình bày bối cảnh thực tiễn, lý do chọn đề tài, mục tiêu tổng quát và cụ thể, đối tượng nghiên cứu, phạm vi và giới hạn đề tài, phương pháp thực hiện và bố cục báo cáo.
- **Chương 2. Cơ sở lý thuyết và các công trình liên quan:** Tổng quan các công trình trước đây về ước lượng tư thế và đánh giá bài tập; trình bày nền tảng lý thuyết về mô hình 33 điểm mốc MediaPipe BlazePose, không gian tọa độ đẳng hướng, bộ lọc 1€ Filter, máy trạng thái hữu hạn có trễ và chuẩn sinh cơ học NSCA, IPF, ACSM, MET.
- **Chương 3. Phân tích và thiết kế giải pháp:** Trình bày phân tích yêu cầu hệ thống, kiến trúc tổng thể tách lớp lõi và giao diện, thiết kế cơ sở dữ liệu SQLite, giao tiếp API và thiết kế chi tiết các thuật toán xử lý tín hiệu, khóa đối tượng, tự thích ứng 2D/3D, máy trạng thái 5 pha, kiểm soát chuyển động giả và phân loại thiếu dữ liệu quan sát.
- **Chương 4. Xây dựng, thực nghiệm và triển khai:** Mô tả quá trình cài đặt các phân hệ phần mềm và giao diện; trình bày bộ dữ liệu kiểm chứng công khai và cách tái lập; báo cáo kết quả kiểm thử đồng nhất hai lõi, thực nghiệm so sánh từng thành phần, đánh giá trên video người thật, kiểm chứng ngoài miền và đo tốc độ xử lý thực tế.
- **Chương 5. Đánh giá kết quả và kết luận:** Đối chiếu kết quả đạt được với các tiêu chí của đề cương, phân tích khách quan những sai số và giới hạn hiện có, đề xuất hướng phát triển tiếp theo và kết luận chung của đồ án.

---

## 11. TÀI LIỆU THAM KHẢO DỰ KIẾN

[1] R. F. Escamilla, “Knee biomechanics of the dynamic squat exercise,” *Medicine & Science in Sports & Exercise*, vol. 33, no. 1, pp. 127–141, Jan. 2001.

[2] G. G. Haff and N. T. Triplett, Eds., *Essentials of Strength Training and Conditioning*, 4th ed. Champaign, IL, USA: National Strength and Conditioning Association (NSCA), Human Kinetics, 2016.

[3] G. Liguori and American College of Sports Medicine (ACSM), *ACSM's Guidelines for Exercise Testing and Prescription*, 11th ed. Philadelphia, PA, USA: Wolters Kluwer, 2021.

[4] V. Bazarevsky, I. Grishchenko, K. Raveendran, T. Zhu, F. Zhang, and M. Grundmann, “BlazePose: On-device Real-time Body Pose Tracking,” in *CVPR Workshop on Computer Vision for Augmented and Virtual Reality*, Seattle, WA, USA, 2020, arXiv:2006.10204.

[5] L. C. Leonardo *et al.*, “CFRep: CrossFit Repetition Counting and Form Assessment Dataset,” https://github.com/lc-leonardo/CFRep (truy cập tháng 12/2026).

[6] Qualcomm AI Research, “QEVD-FIT-COACH: Qualcomm Exercise Video Dataset Benchmark for Real-Time Fitness Coaching,” https://www.qualcomm.com/developer/software/qevd-dataset (truy cập tháng 12/2026).

[7] Z. Cao, T. Simon, S.-E. Wei, and Y. Sheikh, “Realtime Multi-Person 2D Pose Estimation using Part Affinity Fields,” in *Proc. IEEE Conference on Computer Vision and Pattern Recognition (CVPR)*, Honolulu, HI, USA, 2017, pp. 7291–7299.

[8] S. Chen and R. R. Yang, “Pose Trainer: Correcting Exercise Posture using Pose Estimation,” Technical Report, Department of Computer Science, Stanford University, arXiv:2006.11718, 2020.

[9] D. Dwibedi, Y. Aytar, J. Tompson, P. Sermanet, and A. Zisserman, “Counting Out Time: Class Agnostic Video Repetition Counting in the Wild,” in *Proc. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 2020, pp. 10387–10396.

[10] Google AI Edge, “MediaPipe Pose Landmarker Documentation,” https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker (truy cập tháng 12/2026).

[11] G. Casiez, N. Roussel, and D. Vogel, “1€ Filter: A Simple Speed-based Low-pass Filter for Noisy Input in Interactive Systems,” in *Proc. ACM SIGCHI Conference on Human Factors in Computing Systems (CHI)*, Austin, TX, USA, 2012, pp. 2527–2530.

[12] B. E. Ainsworth *et al.*, “2011 Compendium of Physical Activities: A Second Update of Codes and MET Values,” *Medicine & Science in Sports & Exercise*, vol. 43, no. 8, pp. 1575–1581, Aug. 2011.

---

## 12. CAM KẾT VỀ HỌC THUẬT VÀ VIỆC SỬ DỤNG CÔNG CỤ AI

Sinh viên Lê Ngọc Minh (MSV: 1771020471) cam kết nội dung đề cương và quá trình thực hiện đồ án tốt nghiệp được làm trung thực, có trích dẫn đầy đủ tài liệu tham khảo, tiêu chuẩn chuyên môn và nguồn dữ liệu công khai đã sử dụng.

Trong quá trình thực hiện, sinh viên có sử dụng công cụ AI hỗ trợ lập trình và rà soát tài liệu với mục đích gợi ý bộ kiểm thử tự động, hỗ trợ sắp xếp mã nguồn, kiểm tra lỗi cú pháp và rà soát lỗi trình bày văn bản. Sinh viên tự chịu trách nhiệm kiểm tra lại độ chính xác của toàn bộ công thức, mã nguồn và kết quả thực nghiệm chạy trên máy, đồng thời tuân thủ quy định về bản quyền và bảo mật dữ liệu.

---

## 13. XÁC NHẬN

| SINH VIÊN THỰC HIỆN | GIẢNG VIÊN HƯỚNG DẪN |
| :---: | :---: |
| *(Ký và ghi rõ họ tên)* | *(Ký và ghi rõ họ tên)* |
| | |
| **Lê Ngọc Minh** | **Lê Trung Hiếu** |
