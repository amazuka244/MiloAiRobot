# Nghiên cứu Xiaozhi — vì sao nó nói đến đâu nhận đến đó

Ngày: 20/12/2026. Nguồn: xiaozhi-esp32 (78/xiaozhi-esp32),
xiaozhi-esp32-server (xinnan-tech), tài liệu giao thức WebSocket.

## Xiaozhi làm gì

1. **WakeNet trên chip (ESP-SR):** mạng nơ-ron nhỏ nghe liên tục
   trên ESP32-S3, chỉ khi nghe đúng tên gọi mới mở kết nối.
   Kèm AFE: khử ồn, khử vọng loa (AEC), VAD trên chip. Không tốn
   lượt AI kiểm tra tên, không nghe lỏm tivi.
2. **Opus streaming qua WebSocket:** micro 16kHz nén Opus khung
   60ms, gửi từng khung ngay trong lúc nói qua kết nối thường
   trực (hoặc MQTT + UDP). Server nhận dần, không chờ trọn câu.
3. **VAD phía server (Silero):** mô hình VAD nghe dòng audio,
   chốt câu chính xác khi dứt tiếng (ngưỡng kép 0.5/0.2).
4. **ASR streaming:** nhận diện dần theo khung, có chữ từng phần
   trước khi nói xong.
5. **LLM streaming token:** chữ sinh đến đâu, server gom đủ một
   câu là đẩy sang TTS ngay, không chờ trọn câu trả lời.
6. **TTS tách câu + phát theo nhịp 60ms:** câu đầu kêu trong lúc
   câu sau đang tạo; robot giải mã Opus phát luôn, ngắt được khi
   người nói chen vào.

Kết quả: tiếng đầu khoảng 1 giây sau khi dứt lời, cảm giác
"tức thì" vì mọi khâu chồng chéo nhau thay vì nối đuôi.

## Milu hiện tại thiếu gì

| Khâu | Xiaozhi | Milu |
|---|---|---|
| Gọi tên | WakeNet trên chip | VAD năng lượng + server kiểm tra tên |
| Gửi tiếng | Opus 60ms WebSocket | WAV trọn câu, POST một cục |
| Chốt câu | Silero VAD server + AFE chip | VAD RMS trên chip (2.8.6) |
| Nghe chữ | ASR streaming | Whisper trọn câu (~0,9s) |
| Nghĩ | LLM stream token | Đã stream từ server 1.3.8 |
| Đọc tiếng | TTS tách câu, Opus 60ms | TTS tách câu, WAV từng câu |
| Ngắt lời | Có (AEC) | Chưa |

## Đã áp dụng (server 1.3.8, 20/12/2026)

- **LLM streaming:** Groq chat `stream=true` (SSE); câu đầu của
  trường `reply` vừa đủ là TTS câu đó ở luồng nền song song,
  robot nhận câu đầu từ cache. Test stub: TTS bắt đầu sau
  0,02s, LLM xong 0,62s — chồng chéo thật.
- Trước đó đã có: TTS tách câu + `/talk/next`, câu đệm tức thì,
  VAD thích ứng.

## Để sau (theo thứ tự đáng làm)

1. **Gửi audio theo đoạn nhỏ trong lúc nói** (firmware + server):
   robot POST từng đoạn PCM 0,5s kèm mã phiên, server ghép dần;
   dứt tiếng là Whisper chạy ngay, tiết kiệm thời gian tải WAV
   và cho phép VAD phía server. Không cần WebSocket/Opus ngay.
2. **Silero VAD phía server** khi đã có audio theo đoạn: chốt câu
   chuẩn hơn VAD năng lượng, bớt nghe lỏm tivi.
3. **WakeNet/MultiNet trên chip:** cần chuyển firmware sang
   ESP-IDF (Arduino không có ESP-SR), phân vùng model, tên gọi
   tùy chỉnh "Milu" qua MultiNet pinyin. Việc lớn, làm khi chốt
   bán hàng.
4. **WebSocket + Opus hai chiều + ngắt lời (barge-in):** đích
   cuối như Xiaozhi, đi kèm bước 3.

## Bổ sung 20/12/2026 — các dự án khác + đã áp dụng 2.9.0/1.3.9

- **Willow** (ESP32-S3, ESP-ADF/ESP-SR): AFE trên chip gồm AEC
  (khử vọng loa), NS (khử ồn), VAD, WakeNet; gửi tiếng lên
  Willow Application Server / Home Assistant. Bài học: ngắt lời
  bằng giọng nói chỉ an toàn khi có AEC, nếu không micro nghe
  tiếng loa của chính robot và tự ngắt nham.
- **Home Assistant Assist / Wyoming**: giao thức Wyoming truyền
  PCM theo dòng tới pipeline wake word → STT → intent → TTS,
  mỗi khâu là service riêng, sự kiện bắt đầu/kết thúc câu rõ
  ràng. Bài học: tách khâu + dòng audio, không chờ trọn câu.
- **Realtime API (server VAD + barge-in)**: server tự phát hiện
  dứt tiếng, người nói chen vào thì hủy phản hồi đang phát
  (cancel) và bỏ phần chưa phát. Bài học: cancel phải hủy cả
  hàng TTS phía server, không chỉ dừng loa phía robot.

### Đã áp dụng (firmware 2.9.0 / server 1.3.9)

1. **Gửi audio theo đoạn trong lúc nói**: firmware POST từng
   đoạn PCM16 16kHz 0,5s tới `/talk/chunk` (seq + mã phiên)
   bằng task gửi riêng core 0 + queue, song song lúc ghi;
   dứt tiếng `/talk/finish` kèm đoạn cuối, xử lý y hệt `/talk`
   (quota/rate/wake/204/phát theo dòng). Lỗi chunk lui `/talk`
   trọn câu, firmware cũ dùng `/talk` như cũ.
2. **VAD phía server (RMS)**: khung 20ms, ghi speech/silence,
   gợi ý chốt câu khi dứt tiếng ≥450ms. Chưa phải Silero,
   nhưng đã có dữ liệu đoạn để nâng cấp sau.
3. **Ngắt lời (barge-in)**: bấm BOOT khi đang phát dừng loa,
   bỏ hàng câu, POST `/talk/cancel` hủy phiên nhận + hàng TTS
   + lượt AI đang xử lý (kết quả bị bỏ, không tính lượt).
   Giọng nói ngắt lời có code nhưng tắt mặc định
   (`FEATURE_VOICE_BARGE_IN 0`) vì chưa có AEC như Willow.
4. **Kiến trúc bất đồng bộ**: vòng lặp chính giữ micro/nút,
   task gửi giữ mạng gửi, task phát giữ I2S loa + queue câu
   (tải câu sau lúc phát câu trước); hủy tác vụ cũ bằng số
   thế hệ; timeout mọi đường mạng/chờ phát; bỏ delay thừa.

### Để sau

1. **WakeNet/AFE trên chip (ESP-SR)**: cần chuyển ESP-IDF,
   Arduino không có ESP-SR; model "Milu" tùy chỉnh qua
   MultiNet, kèm AEC mới bật ngắt lời bằng giọng nói an toàn.
2. **Silero VAD phía server** thay VAD RMS khi đóng gói được
   model gọn cho Windows; **ASR streaming** (Whisper hiện
   trọn câu ~0,9s là khâu chậm còn lại).
3. **WebSocket + Opus hai chiều** như Xiaozhi khi bán hàng:
   khung 60ms thay POST 0,5s, phát TTS theo khung nhỏ.
