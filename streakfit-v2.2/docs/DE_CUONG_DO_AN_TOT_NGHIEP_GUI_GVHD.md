# ĐỀ CƯƠNG ĐỒ ÁN TỐT NGHIỆP

**ĐẠI HỌC ĐẠI NAM**  
**KHOA CÔNG NGHỆ THÔNG TIN**

---

**TÊN ĐỀ TÀI:** XÂY DỰNG HỆ THỐNG PHÂN TÍCH VÀ ĐÁNH GIÁ HOẠT ĐỘNG THỂ CHẤT BẰNG THỊ GIÁC MÁY TÍNH

- **Giảng viên hướng dẫn:** TS. Lê Trung Hiếu
- **Sinh viên thực hiện:** Lê Ngọc Minh
- **Mã sinh viên:** 1771020471
- **Lớp:** CNTT 17-02
- **Địa điểm – Năm:** HÀ NỘI – 2026

---

## 1. THÔNG TIN CHUNG

- **Tên đề tài tiếng Việt:** Xây dựng hệ thống phân tích và đánh giá hoạt động thể chất bằng thị giác máy tính.
- **Tên đề tài tiếng Anh:** Development of a Computer Vision-Based System for Physical Activity Analysis and Assessment.
- **Sinh viên thực hiện:** Lê Ngọc Minh – 1771020471.
- **Lớp/Ngành:** CNTT 17-02 – Ngành Công nghệ thông tin.
- **Giảng viên hướng dẫn:** TS. Lê Trung Hiếu.
- **Thời gian thực hiện:** Từ ngày 01/10/2026 đến ngày 15/12/2026.

---

## 2. LÝ DO CHỌN ĐỀ TÀI

Khi tự tập Squat và Push-up tại nhà, người tập khó quan sát vị trí của các khớp trong lúc vận động. Chẳng hạn, ở điểm thấp nhất của Squat, người tập cần biết hông đã ngang gối hay chưa. Khi thực hiện Push-up, họ cần biết hông có lệch khỏi trục vai – hông – cổ chân trong lúc đẩy lên hay không. Đây là những đặc điểm kỹ thuật có thể phân tích thông qua chuyển động của các khớp [1, 2, 3].

Video hướng dẫn giúp người tập quan sát động tác mẫu, nhưng người tập vẫn phải tự đối chiếu với tư thế của mình. Số lần lặp cũng chưa cho biết lần nào đạt yêu cầu và lần nào cần điều chỉnh. Đề tài đặt ra bài toán dùng camera thông thường để phản hồi ngay trong lúc tập, chỉ rõ vị trí cần điều chỉnh và giải thích căn cứ của từng nhận xét.

Khi đưa bài toán nhận diện tư thế người từ camera thường vào sử dụng thực tế, hệ thống phải xử lý nhiều khó khăn về mặt kỹ thuật. Trước hết, camera máy tính, webcam và điện thoại có tỷ lệ khung hình khác nhau như 16:9, 4:3 hoặc 9:16. Nếu tính góc khớp trực tiếp trên tọa độ ảnh chuẩn hóa từ 0 đến 1, góc đo được sẽ bị méo đáng kể theo khung hình. Thứ hai, tọa độ khớp trả về từ các mô hình gọn nhẹ thường bị rung khi người tập giữ nguyên tư thế, nhưng nếu làm mượt quá mạnh bằng bộ lọc thông thường thì góc khớp lại bị trễ khi người tập hạ hoặc đẩy nhanh. Thứ ba, ở góc quay ngang hoặc góc chéo, tay chân ở phía xa dễ bị thân người che khuất gây nhảy góc bất thường; ở góc quay chính diện, chuyển động gập gối diễn ra theo chiều sâu nên đo góc 2D không còn chính xác; còn khi có người đi ngang phía sau, khung xương có thể bị bắt nhầm sang người khác.

Bên cạnh đó, các bộ đếm góc đơn giản rất dễ bị đánh lừa bởi những cử động không phải bài tập như ngồi trên ghế gập tay, đứng vẫy tay hoặc chuyển từ tư thế chống cẳng tay sang chống tay. Các mô hình học sâu phân loại cả đoạn video tuy có thể đưa ra nhãn đúng hoặc sai, nhưng khó giải thích cụ thể người tập sai ở khớp nào, sai bao nhiêu độ và thường giảm độ chính xác khi đổi người tập hoặc đổi góc máy. Ngoài ra, cách tính thời gian phạm lỗi theo số lượng khung hình cũng gây sai lệch khi thiết bị ghi hình chạy ở các tốc độ khác nhau như 24, 30 hay 60 khung hình/giây.

Đề tài sử dụng MediaPipe BlazePose để ước lượng 33 điểm mốc cơ thể [4]. Từ các mốc này, hệ thống tính góc khớp và theo dõi từng pha chuyển động. Đề tài tham khảo tài liệu của NSCA và ACSM [2, 3] để xây dựng quy tắc đánh giá cho người tự tập. Các ngưỡng do đề tài lựa chọn được kiểm chứng bằng video có nhãn. Trình duyệt ưu tiên xử lý webcam tại chỗ. Máy chủ xử lý video tải lên và tiếp nhận khung hình khi cần dùng chế độ dự phòng.

---

## 3. MỤC TIÊU ĐỀ TÀI

### 3.1. Mục tiêu tổng quát
Xây dựng hệ thống phân tích và đánh giá hoạt động thể chất bằng thị giác máy tính, hỗ trợ nhận diện tư thế, đếm số lần lặp và đánh giá kỹ thuật thực hiện bài tập theo thời gian thực. Sản phẩm của đề tài là ứng dụng web STREAK.FIT. Hệ thống sử dụng camera thông thường, kết hợp xử lý tín hiệu và phân tích sinh cơ học. Đề tài kiểm chứng độ chính xác và giới hạn theo góc quay trên hai bài tập Squat và Push-up.

### 3.2. Mục tiêu cụ thể
- Khảo sát các công trình liên quan về ước lượng tư thế người, phương pháp lọc nhiễu tín hiệu khớp theo vận tốc, máy trạng thái hữu hạn có trễ và các tiêu chuẩn sinh cơ học của Squat và Push-up.
- Xây dựng hai phiên bản lõi phân tích bằng Python và JavaScript với các ngưỡng được đối chiếu tự động. Hệ thống hiệu chỉnh tọa độ theo tỷ lệ ảnh, lọc rung bằng bộ lọc 1€, kết hợp số đo hai bên và chọn cách đo 2D hoặc 3D theo góc quay. Máy trạng thái hữu hạn theo dõi tư thế sẵn sàng, pha hạ, đáy và pha đẩy lên để nhận diện từng lần lặp, loại chuyển động giả và phát hiện các lỗi kỹ thuật.
- Xây dựng hoàn chỉnh ứng dụng web có cấu trúc tách rời phần lõi xử lý AI khỏi giao diện hiển thị, hỗ trợ tập trực tiếp qua webcam, tải video lên để phân tích và xuất video gắn khung xương cùng chi tiết lỗi từng lần lặp, nhắc lỗi bằng giọng nói tiếng Việt, lưu lịch sử tập luyện và quản trị người dùng.
- Xây dựng bộ kiểm thử tự động và quy trình thực nghiệm tái lập để đánh giá hiệu quả từng thuật toán, kiểm tra sự đồng nhất giữa hai môi trường Python và JavaScript, đo tốc độ xử lý thực tế và phân tích rõ các trường hợp sai số theo góc quay.

---

## 4. ĐỐI TƯỢNG VÀ PHẠM VI

### 4.1. Đối tượng nghiên cứu và đối tượng sử dụng
Đối tượng nghiên cứu của đề tài là luồng hình ảnh màu từ camera đơn, chuỗi 33 điểm mốc giải phẫu 2D và 3D theo thời gian, các góc động học khớp xương (khớp gối, khớp hông, khớp khuỷu tay, độ nghiêng thân người, trục vai – hông – cổ chân và độ dịch chuyển cổ tay), các thuật toán lọc tín hiệu, máy trạng thái sinh cơ học và phương pháp đánh giá định lượng theo từng lần lặp.

Đối tượng sử dụng của hệ thống bao gồm người tự tập luyện tại nhà hoặc phòng tập (sử dụng webcam trực tiếp hoặc tải video lên để kiểm tra kỹ thuật), quản trị viên hệ thống (quản lý tài khoản và cấu hình thử thách luyện tập) và giảng viên hoặc người nghiên cứu cần kiểm chứng số liệu theo góc quay.

### 4.2. Phạm vi đề tài
- Phạm vi chuyên môn: Đề tài lựa chọn hai bài tập để triển khai và kiểm chứng hệ thống gồm Squat với trọng lượng cơ thể và Push-up trên sàn. Độ sâu Squat đạt khi hông ước tính ngang hoặc thấp hơn gối ở đáy. Hệ thống còn xét độ nghiêng thân, hướng gối và dấu hiệu nhấc gót khi góc quay cho phép. Với Push-up, hệ thống theo dõi góc khuỷu tay và trục vai – hông – cổ chân. Mỗi lần lặp có một trong ba kết quả gồm đạt, chưa đạt kèm lý do hoặc chưa đủ dữ liệu để chấm. Năng lượng tiêu hao được ước tính sơ bộ theo số lần đạt và hệ số riêng của từng bài. Các chức năng hỗ trợ gồm xác thực OTP, lịch sử tập, xếp hạng ELO, chuỗi ngày tập và gợi ý giáo án.
- Phạm vi người dùng và môi trường quay: Hệ thống theo dõi một người tập chính trong điều kiện ánh sáng sinh hoạt. Vị trí và kích thước thân người qua các khung hình giúp hạn chế chuyển nhầm sang người đi ngang. Thực nghiệm kiểm tra cả trường hợp che khuất và khả năng theo dõi lại khi người tập trở vào khung hình.
- Phạm vi dữ liệu: Kết hợp dữ liệu mô phỏng có kiểm soát nhiễu và các tập video người thật công khai có kiểm tra toàn vẹn tệp bằng mã băm SHA-256 gồm CFRep [5], Qualcomm QEVD-FIT-COACH [6], PushUpBench, Kaggle Push-up và Mendeley v3, cùng một số video kiểm thử đa góc quay thực tế.
- Phạm vi công nghệ: Phát triển trên nền tảng web sử dụng Python, FastAPI, OpenCV, MediaPipe BlazePose (bản Python và bản WebGL), JavaScript, HTML5 Canvas, SQLite và Node.js phục vụ kiểm thử đối chiếu.
- Nội dung chưa thực hiện: Chưa chấm điểm đồng thời nhiều người tập cùng lúc; chưa theo dõi dụng cụ tạ rời; chưa phát triển ứng dụng di động riêng cho iOS và Android; không thay thế đánh giá y khoa chuyên sâu; chưa xây dựng chế độ tập theo nhịp nhạc tương tác và chưa tổ chức gán nhãn đồng thuận quy mô lớn bởi hai chuyên gia thể thao độc lập. Các nội dung này được định hướng cho giai đoạn phát triển tiếp theo.

---

## 5. PHƯƠNG PHÁP VÀ CÔNG NGHỆ DỰ KIẾN

### 5.1. Phương pháp thực hiện
Đề tài được thực hiện theo năm bước chính:
- Khảo sát các công trình về ước lượng tư thế và đếm lần lặp như OpenPose, BlazePose, Pose Trainer và RepNet. Nghiên cứu bộ lọc 1€ và các hướng dẫn kỹ thuật Squat, Push-up để chọn đại lượng có thể quan sát bằng camera đơn.
- Thu thập và phân tích yêu cầu bài toán: liệt kê các lỗi kỹ thuật thường gặp của Squat và Push-up, các góc quay hay gây che khuất và các tình huống dễ gây đếm nhầm, từ đó viết tài liệu đặc tả yêu cầu phần mềm và đặc tả ngưỡng sinh cơ học.
- Phân tích và thiết kế giải pháp: Tách giao diện khỏi lõi phân tích. Xác định luồng xử lý webcam trên trình duyệt, luồng phân tích video trên máy chủ và cơ chế dự phòng qua WebSocket. Thiết kế các phép đo hình học, bộ lọc, máy trạng thái hữu hạn, cơ sở dữ liệu SQLite và API.
- Cài đặt và tổ chức thực nghiệm: Xây dựng hai phiên bản lõi, đối chiếu tham số và phát lại cùng chuỗi tọa độ khớp theo cùng mốc thời gian. Lưu đầu vào để so sánh kết quả khi bật hoặc tắt từng thành phần mà không phải chạy lại mô hình nhận diện tư thế.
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

- Tìm hiểu cơ sở lý thuyết và các giải pháp liên quan: Nghiên cứu cách ước lượng điểm mốc 2D và 3D, quy đổi tỷ lệ khung hình và lọc tín hiệu theo vận tốc. Đối chiếu quy tắc đánh giá dựa trên góc khớp với cách phân loại động tác bằng mô hình học sâu về khả năng giải thích lỗi cho người tập.
- Khảo sát và phân tích yêu cầu: xác định yêu cầu chức năng, yêu cầu phi chức năng, vai trò người dùng, danh sách lỗi kỹ thuật cần bắt và các chuyển động giả cần chặn; hoàn thiện tài liệu đặc tả yêu cầu và đặc tả sinh cơ học.
- Thiết kế giải pháp: Xác định cách chọn phép đo theo góc quay và giữ nguồn đo góc gối trong từng lần Squat. Khi một bên bị che, kiểm tra độ tin cậy và tính nhất quán của các mẫu bên còn rõ. Ghi nhận nguyên nhân nếu thiếu dữ liệu hoặc các phép đo mâu thuẫn. Thiết kế luồng phản hồi, cơ sở dữ liệu và giao tiếp API.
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

Đề tài đặt ra ba nhóm mục tiêu định lượng. Báo cáo thực nghiệm sẽ trình bày kết quả đo, điều kiện thử nghiệm và mức độ đạt từng mục tiêu.

1. Đếm lần lặp và đánh giá kỹ thuật. Trên dữ liệu mô phỏng, mục tiêu là đếm đúng và nhận diện đúng mã lỗi của từng kịch bản. Trên video có nhãn, ghép các lần lặp theo mốc thời gian và tính F1 riêng theo bài tập và góc quay. Mục tiêu F1 phát hiện lần lặp từ 0,85 ở góc quay phù hợp và tỷ lệ báo động giả 0% trên bộ video đối chứng không có động tác tập. Báo cáo riêng tỷ lệ chưa chấm trên tổng số lần ghi nhận và tỷ lệ đạt trên số lần đã chấm. Lần thiếu dữ liệu không tính là lỗi kỹ thuật.
2. Tính nhất quán và hiệu quả thuật toán. Với cùng chuỗi điểm khớp và mốc thời gian, mục tiêu là hai lõi Python và JavaScript trùng khớp 100% về số lần lặp, kết luận và mã lỗi. Điểm kỹ thuật tổng hợp được phép chênh tối đa 0,2 điểm trên thang 100. Đối chiếu kết quả giữa dòng lệnh và API. So sánh độ rung khi đứng yên, độ trễ khi tập nhanh, kết quả phát hiện võng hông ở 24, 30 và 60 khung hình/giây và số lần chuyển nhầm người khi có người đi ngang.
3. Hiệu năng và độ ổn định. Mục tiêu là xử lý phép tính hình học, lọc tín hiệu và cập nhật trạng thái trong thời gian dưới 1 ms mỗi khung hình. Với luồng webcam WebGL ở độ phân giải 640 × 360 trên máy dùng đồ họa tích hợp, mục tiêu là đạt trung bình ít nhất 20 khung hình/giây sau khởi động. Ghi rõ thiết bị, trình duyệt, tốc độ từng lần chạy và độ trễ. Kiểm tra luồng dự phòng WebSocket, khả năng phát video H.264, xác thực đăng nhập, băm mật khẩu và kiểm soát đường dẫn tệp.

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
- **Chương 2. Cơ sở lý thuyết và các công trình liên quan:**  Tổng quan các công trình liên quan, mô hình MediaPipe BlazePose, phép quy đổi tọa độ, bộ lọc 1€ và máy trạng thái hữu hạn. Trình bày cơ sở lựa chọn tiêu chí đánh giá từng bài tập và phân biệt hệ số năng lượng theo lần lặp với phương pháp ước tính theo MET [12].
- **Chương 3. Phân tích và thiết kế giải pháp:**  Mô tả kiến trúc hệ thống, cơ sở dữ liệu, API và thuật toán theo dõi người tập. Trình bày cách chọn phép đo 2D hoặc 3D, nhận diện các pha vận động, kiểm soát chuyển động giả và xử lý dữ liệu bị che khuất.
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

Sinh viên sử dụng công cụ AI để hỗ trợ viết và chỉnh sửa mã nguồn, xây dựng bộ kiểm thử, phân tích lỗi và biên tập đề cương. Sinh viên chịu trách nhiệm đối chiếu tài liệu, kiểm tra công thức, mã nguồn và kết quả thực nghiệm, đồng thời tuân thủ quy định về bản quyền và bảo mật dữ liệu.

---

## 13. XÁC NHẬN

| SINH VIÊN THỰC HIỆN | GIẢNG VIÊN HƯỚNG DẪN |
| :---: | :---: |
| *(Ký và ghi rõ họ tên)* | *(Ký và ghi rõ họ tên)* |
| | |
| **Lê Ngọc Minh** | **TS. Lê Trung Hiếu** |
