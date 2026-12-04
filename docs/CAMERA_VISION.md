# MILO Camera Vision V1 – Hướng dẫn module

## 1. Phạm vi đã triển khai
- Bật/tắt webcam bằng thao tác của phụ huynh; trình duyệt hỏi quyền camera.
- Phát hiện số khuôn mặt (không nhận diện danh tính) bằng MediaPipe Face Detector chạy trong trình duyệt.
- Vẽ khung quanh khuôn mặt, hiển thị số khuôn mặt và trạng thái hiện diện.
- Chào một lần khi phát hiện sự hiện diện ổn định; không chào lặp lại trong cùng lượt. Khi vắng mặt liên tục 8 giây, lượt hiện diện kết thúc.
- Cấu hình mixed: chào theo tình huống khi trẻ xuất hiện và ưu tiên lời chào theo khung giờ 19:00–19:30. Có thể sửa trong `frontend/js/camera-config.js`.
- Adapter đọc khả năng zoom từ webcam và bật thanh zoom nếu thiết bị hỗ trợ.
- Tự dừng camera khi bấm Tắt camera hoặc rời trang.

## 2. Giới hạn quan trọng về PTZ
Web V1 chưa thể xoay/nghiêng mô-tơ của mọi webcam PTZ. Trình duyệt chỉ cung cấp các điều khiển camera tiêu chuẩn mà driver công bố; pan/tilt cơ học thường cần SDK/HTTP API/ONVIF riêng theo hãng và model. File `frontend/js/ptz-adapter.js` là điểm mở rộng để tích hợp adapter hãng sau khi xác định model camera. Nếu status báo `Cần SDK hãng cho PTZ cơ học`, camera vẫn hoạt động để phát hiện trẻ.

## 3. Cài đặt và chạy
1. Dùng Windows 10/11, Python 3.10+ và Chrome/Edge mới.
2. Kết nối Internet trong lần đầu để tải MediaPipe WASM và model Face Detector từ CDN.
3. Chạy `run.bat`.
4. Mở `http://127.0.0.1:8765`. Camera chỉ có thể xin quyền trên localhost/HTTPS; không mở file `index.html` trực tiếp bằng `file://`.
5. Trong mục Camera Vision, bấm **Bật camera**, sau đó chọn **Cho phép**.
6. Đưa một người vào khung hình, kiểm tra khung nhận diện và số khuôn mặt. Thử thêm người thứ hai.
7. Bấm **Tắt camera** để kết thúc.

## 4. Cấu hình
Sửa `frontend/js/camera-config.js`:
- `detectionIntervalMs`: chu kỳ phát hiện, mặc định 450ms.
- `presenceConfirmFrames`: số lần phát hiện liên tiếp để xác nhận có người.
- `absenceGraceMs`: thời gian vắng mặt trước khi kết thúc lượt.
- `greetingCooldownMs`: thời gian chống chào lặp giữa các lượt.
- `scheduleStart`, `scheduleEnd`, `scheduleEnabled`: khung giờ chào theo lịch.
- `greetingStableMs`: thời gian cần hiện diện ổn định trước lời chào.

## 5. Kiểm thử từng bước
| ID | Thao tác | Kết quả mong đợi |
|---|---|---|
| CV-01 | Mở trang, chưa bấm Bật camera | Camera vẫn tắt, không có đèn/luồng webcam do MILO khởi tạo |
| CV-02 | Bấm Bật camera và từ chối quyền | Hiện hướng dẫn cấp quyền; không crash |
| CV-03 | Bấm Bật camera và cho phép | Video hiện trong khung preview |
| CV-04 | Đưa một người vào khung hình | Hiện một khung khuôn mặt và số đếm 1 |
| CV-05 | Đưa hai người vào khung hình | Hiện hai khung nếu cả hai khuôn mặt rõ và nằm trong vùng nhìn |
| CV-06 | Giữ nguyên người trước camera 1 phút | MILO không liên tục chào lại |
| CV-07 | Rời khỏi khung hình trên 8 giây | Trạng thái chuyển về Chưa thấy trẻ |
| CV-08 | Trở lại sau khi lượt trước kết thúc | MILO có thể chào lại theo quy tắc cooldown/lịch |
| CV-09 | Bấm Tắt camera | Video dừng, preview tắt, số đếm về 0 |
| CV-10 | Kiểm tra zoom | Thanh zoom chỉ hoạt động nếu driver công bố zoom |
| CV-11 | Đóng tab/trình duyệt | Luồng camera được dừng |
| CV-12 | Mất Internet ở lần đầu | Có thể không tải được model; hiện lỗi, không bật phát hiện |
| CV-13 | Một người lớn đứng một mình trước camera | Sau vài giây, ô "Nhận diện" hiện "người lớn · ~X tuổi" và MILO chào lễ phép kiểu người lớn |
| CV-14 | Ông/bà đứng một mình trước camera | Ô "Nhận diện" hiện "ông bà · ~X tuổi" và MILO chào kính trọng "Cháu chào ông/bà ạ…" |

## 6. Xử lý lỗi
- **Không thấy camera:** đóng ứng dụng đang chiếm webcam; kiểm tra Windows Settings > Privacy & security > Camera; tải lại trang.
- **Không có nút cho phép:** kiểm tra URL là `http://127.0.0.1:8765`, không phải `file://` hoặc địa chỉ LAN.
- **Model tải lỗi:** kiểm tra Internet/firewall, sau đó tải lại trang.
- **Camera chạy nhưng không nhận diện:** đủ sáng, nhìn rõ khuôn mặt, đứng gần camera hơn; kiểm tra Console (F12).
- **PTZ không xoay/nghiêng:** đây là giới hạn tích hợp theo hãng; cung cấp hãng/model chính xác để viết adapter cơ học.

## 7. Quyền riêng tư và an toàn
- Mặc định KHÔNG nhận diện danh tính: MILO chỉ đếm khuôn mặt và ước lượng nhóm tuổi xấp xỉ. Nhận diện "đây là ai" chỉ bật khi phụ huynh chủ động đăng ký hồ sơ khuôn mặt (xem mục 9) và chỉ lưu dãy số đặc trưng trên máy nhà.
- Không lưu video hoặc ảnh; không gửi khung hình tới server MILO. Model/runtime được tải từ CDN; suy luận hình ảnh diễn ra trong trình duyệt trên máy.
- Chỉ bật camera khi phụ huynh bấm nút và cấp quyền. Có thể tắt ngay bằng nút Tắt camera hoặc thu hồi quyền ở trình duyệt.
- Nên đặt webcam ở vị trí chung, thông báo rõ cho trẻ khi camera hoạt động.

## 8. Ước lượng nhóm tuổi (để chào hỏi đúng lễ phép)
- Module `frontend/js/age.js` dùng face-api.js (ageGenderNet + tinyFaceDetector) chạy **ngay trong trình duyệt trên máy nhà**, ước lượng tuổi của khuôn mặt lớn nhất trong khung hình mỗi ~2,5 giây.
- Phân nhóm: **bé** (< 13 tuổi), **người lớn** (13–59), **ông bà** (≥ 60). Kết quả lấy trung vị trượt của 5 lần ước lượng gần nhất và phải lặp lại 2 lần liên tiếp mới đổi nhóm, tránh nhảy nhóm do một lần đoán sai.
- Ước lượng chỉ là **xấp xỉ** (hiển thị dạng "~X tuổi" ở ô "Nhận diện" trong panel Camera Vision) — KHÔNG phải tuổi thật và **không bao giờ được ghi vào não trí nhớ SQLite** như một sự kiện thật.
- Mục đích duy nhất: chọn cách xưng hô khi chào một người mới xuất hiện một mình trước camera — bé giữ nguyên lời chào vui nhộn như cũ; người lớn được chào lễ phép ("Chào anh/chị! MILO đang chơi cùng các bé ạ."); ông bà được chào kính trọng ("Cháu chào ông/bà ạ!…"). Khi có từ 2 khuôn mặt trở lên hoặc chưa rõ nhóm tuổi, MILO giữ nguyên hành vi chào các bé như trước.
- Trọng số model nằm sẵn trong repo tại `frontend/models/` (tải kèm ứng dụng, không cần Internet khi chạy); nếu thiếu, module tự tải từ CDN jsDelivr, và nếu vẫn lỗi thì **tự tắt lặng lẽ** — mọi tính năng vision khác vẫn hoạt động bình thường.
- Không lưu ảnh/khung hình, không gửi dữ liệu đi đâu; suy luận tuổi diễn ra hoàn toàn trên máy.

## 9. Nhận diện khuôn mặt (Face ID — phụ huynh chủ động đăng ký)
- Panel **Hồ sơ khuôn mặt** cho phép phụ huynh "dạy" MILO nhận ra từng người thân: nhập tên (tên thật của bé, hoặc "Bố", "Mẹ", "Ông", "Bà"…), bấm **Chụp mẫu** khi người đó đang đứng trước camera; MILO chụp 5 mẫu trong vài giây (nhìn thẳng, hơi nghiêng trái/phải) và tính một **vector đặc trưng 128 số** trung bình cho người đó.
- Nhận diện chạy bằng face-api.js (faceRecognitionNet + faceLandmark68Net) **ngay trong trình duyệt**, mỗi ~3 giây, so khớp vector của khuôn mặt lớn nhất với các hồ sơ đã lưu; khoảng cách Euclid < 0,6 và lặp lại 2 lần liên tiếp mới xác nhận danh tính, tránh nhận nhầm do một khung hình nhiễu.
- Khi nhận ra người quen, MILO **chào bằng tên** (ví dụ "Hello Bin! Bạn đi học về rồi à?"). Danh tính đã đăng ký được ưu tiên hơn nhóm tuổi khi chọn cách xưng hô: hồ sơ tên "Ông"/"Bà" được chào kính trọng, "Bố"/"Mẹ" được chào lễ phép theo tên. Nếu người được nhận ra trùng tên một trong hai bé trong trí nhớ của MILO, hồ sơ bé đang chọn sẽ **tự chuyển** sang bé đó (nút chọn Bé 1/Bé 2 thủ công vẫn là cách dự phòng/ghi đè của phụ huynh). Người lạ hiện nhãn "Khách" và đi theo luồng chào theo nhóm tuổi như mục 8.
- **Riêng tư — đọc kỹ:**
  - Việc đăng ký là **hoàn toàn tự nguyện (opt-in)** do phụ huynh thực hiện; không đăng ký thì MILO không nhận diện ai, chỉ biết "có người" và nhóm tuổi xấp xỉ.
  - MILO **chỉ lưu dãy số đặc trưng + tên** trong file `data/faces.json` trên chính máy nhà (cùng thư mục dữ liệu với não trí nhớ, tôn trọng biến `MILO_DATA_DIR`). **Không bao giờ lưu ảnh hay video**, không gửi dữ liệu khuôn mặt lên server ngoài, không đồng bộ đám mây.
  - Xoá hồ sơ bất cứ lúc nào bằng nút **Xoá** cạnh tên trong panel; xoá là mất hẳn vector của người đó.
  - Trọng số model nhận diện nằm trong `frontend/models/` cùng các model ở mục 8 (hoặc tải từ CDN jsDelivr nếu thiếu); lỗi tải model thì tính năng tự tắt lặng lẽ, các tính năng vision khác không bị ảnh hưởng.
- V1 không phát hiện tiếng gọi/tầm nhìn mắt chính xác; tính năng phản hồi khi trẻ gọi MILO cần tích hợp microphone ở giai đoạn âm thanh.

## 8. Phân tích ngữ cảnh thực tế (Context Vision)
MILO không chỉ đếm khuôn mặt: module `frontend/js/context.js` theo dõi liên tục
vị trí, kích thước khuôn mặt (khoảng cách) và điểm mũi/mắt (hướng đầu) để đoán
trẻ đang làm gì và **hỏi theo đúng ngữ cảnh thật**:
- Cử động nhiều → "Bạn đang nhảy hay đang chơi gì vậy? Are you dancing?"
- Ngồi yên lâu → "Are you doing your homework? Bạn đang làm bài tập hay đọc gì vậy?"
- Nhìn sang chỗ khác → "Bạn đang nhìn gì ở đằng kia vậy?"
- Lại rất gần camera / ở xa → hỏi/kêu lại gần theo tình huống
- Hai khuôn mặt → rủ cả hai cùng chơi

Quy tắc lịch sự: không hỏi trong những giây đầu của lượt (lời chào xử lý trước),
tối đa 1 câu hỏi ngữ cảnh mỗi 2,5 phút, cùng một ngữ cảnh 5 phút mới hỏi lại,
và câu hỏi ngữ cảnh cũng kích hoạt cơ chế hỏi lại "nhõng nhẽo" nếu trẻ không trả lời.
Tất cả xử lý tại trình duyệt, không ghi hình, không gửi đi đâu.
Giới hạn trung thực: đây là suy đoán từ khuôn mặt (chưa có phân tích toàn thân/
đồ vật), nên MILO hỏi dạng câu hỏi mở để trẻ xác nhận, không khẳng định chắc chắn.
