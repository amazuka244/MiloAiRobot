# CHANGELOG — Robot mini Milu

Version hiện hành xem file `VERSION` (firmware 2.9.7 / server 1.3.20; mốc beta1 là 2.9.3 / 1.3.17).

> Quy tắc của Richard (20/12/2026): **mỗi lần nâng cấp phiên bản phải
> ghi log vào đây** — ngày, version firmware/server, thay đổi gì, lỗi
> đã sửa. Bản mới nhất ở trên cùng. File này đi kèm mọi gói zip.

## 20/12/2026 — Backup firmware 2.9.7 / server 1.3.20

Richard: "Ok backup lên git đi". Đồng bộ bản mới nhất sau mốc
beta1 (2.9.3/1.3.17) lên GitHub: sửa lệnh ngủ dậy sai
(2.9.4/1.3.18), ngủ sâu tiết kiệm pin (2.9.5), sửa ngủ sâu
không vào được (2.9.6), tính cách chủ động tự nói tiếp không
hỏi lại trống (server 1.3.19, brain_rules 1.3.2), ngủ sâu dứt
điểm chống dậy giả do chân BOOT trôi (2.9.7/1.3.20).
QC PASS 210/210 ở bản 2.9.7/1.3.20; chưa test ngủ sâu trên bo
thật. Không kèm secrets, dữ liệu người dùng, .env, database,
file .bin/.wav trong repo; mã robot/IP máy nhà đã thay bằng mẫu.

## 2026-12-20 — Firmware 2.9.7 / Server 1.3.20 (ngủ sâu dứt điểm)

Richard lên 2.9.6 vẫn thức: log server "dang ngu, im lang"
nhưng robot gửi chunk 8 giây liên tục.

- Gốc lỗi: deep sleep ext0 GPIO0 không bật pull-up RTC, chân
  BOOT trôi trong deep sleep đọc thành LOW nên ngủ xong dậy
  ngay, boot lại nghe + gửi chunk, vòng lặp vô hạn.
- Firmware: bật rtc_gpio_pullup_en + tắt pull-down GPIO0,
  chờ mức cao ổn định 300ms + log GPIO0 trước khi ngủ; mọi
  lượt X-Sleeping=1 đều đặt cờ ngủ sâu (không chỉ chuyển
  thức->ngủ); chunk đầu báo đang ngủ thì dừng gửi ngay,
  không finish/spam chunk 8 giây.
- Server: /talk/chunk trả header X-Sleeping + trường sleeping.
- QC PASS: test mới test_deep_sleep 8/8, toàn bộ 210/210 PASS;
  firmware biên dịch core 3.3.12 SUCCESS Flash 59,9% RAM 24,0%.
  Chưa test ngủ sâu trên bo thật.

## 2026-12-20 — Server 1.3.19 (tính cách chủ động nói tiếp, firmware giữ 2.9.6)

Richard: "trả lời phải tự nói tiếp luôn, không phải hỏi lại nữa"
(log: dạy tiếng Anh mà robot cứ hỏi "chủ đề nào ạ?").

- Gốc: tính cách cũ ép "ĐÚNG 1 câu dưới 25 từ" nên AI kết thúc
  bằng câu hỏi lại trống. Tính cách mới (brain_rules 1.3.2):
  trả lời vào thẳng trọng tâm rồi TỰ NÓI TIẾP bước cụ thể tiếp
  theo (ví dụ, câu mẫu, hành động cụ thể); CẤM kết thúc bằng
  "cần em giúp gì nữa không / anh muốn gì ạ / chủ đề nào ạ";
  chỉ hỏi câu cụ thể kèm sẵn lựa chọn hoặc câu mẫu. Dạy tiếng
  Anh: tự đưa câu mẫu ngắn, đọc, nghĩa ngắn, mời lặp theo ngay,
  rồi tự nối câu tiếp. Thường 2-3 câu ngắn.
- Chốt chặn cứng `_strip_empty_askback`: AI lỡ kết thúc bằng câu
  hỏi lại trống thì cắt bỏ, giữ nội dung thật, log [TINH CACH];
  cả câu chỉ là hỏi trống thì thay bằng câu mời nói tiếp mạch.
- Trần câu trả lời 160 -> 260 ký tự cho đủ trả lời + bước tiếp
  (phát theo câu nên tiếng đầu vẫn nhanh).
- QC PASS: test mới test_personality 14/14, toàn bộ test server
  202/202 PASS. Chưa test tính cách trên bo thật.

## 2026-12-20 — Firmware 2.9.6 (sửa ngủ sâu không vào được, server giữ 1.3.18)

Richard lên 2.9.5 bảo tắt/đi ngủ robot vẫn thức nghe tiếp.

- Gốc yếu: cờ ngủ sâu chỉ đặt khi câu chào phát trọn qua đường
  thành công của playReply; ngắt lời/lỗi tải là mất cờ, robot
  quay lại nghe. Nay đặt cờ ngay khi nhận X-Sleeping=1 (chuyển
  thức->ngủ), mọi đường thoát playReply đều giữ cờ, vòng lặp
  chính kiểm tra trước + sau modules, wake_listen không nghe
  khi đang chờ ngủ sâu. Câu chào vẫn phát trọn trước khi ngủ
  vì playReply chạy đồng bộ.
- Serial log "[NGU] X-Sleeping=..." mỗi lượt để đối chiếu.
- Lệnh ngủ mở rộng: tắt đi/tắt máy/đi ngủ/ngủ thôi đều ngủ sâu;
  câu chào sửa đúng "bấm nút là em dậy" (gọi tên không dậy).
- QC PASS: firmware biên dịch pioarduino core 3.3.12 SUCCESS,
  Flash 59,9%, RAM 24,0%; toàn bộ test server 188/188 PASS.
  Chưa test ngủ sâu trên bo thật.

## 2026-12-20 — Firmware 2.9.5 (ngủ sâu tiết kiệm pin, server giữ 1.3.18)

Richard hỏi chế độ ngủ nghe liên tục chạy pin có tốn không
(có: micro + Wi-Fi ~0,5-1W), chốt cho chế độ ngủ sâu.

- Bảo "đi ngủ đi": chào ngủ phát trọn xong robot tắt Wi-Fi/
  Bluetooth, tắt mắt LED, ESP32-S3 vào deep sleep, micro không
  nghe nữa. Chỉ bấm nút BOOT (GPIO0) mới dậy: khởi động lại,
  nối Wi-Fi lại, log "[NGU SAU] Bam BOOT danh thuc", rồi gọi tên
  hoặc giữ BOOT nói như thường.
- ĐÁNH ĐỔI ghi rõ: đang ngủ sâu gọi tên "Milu" KHÔNG dậy được.
  Muốn gọi tên dậy thì đặt FEATURE_DEEP_SLEEP 0 trong
  robot_config.h (ngủ nhẹ nghe liên tục, tốn pin hơn).
- Giữ BOOT lúc dậy từ ngủ sâu không còn bị hiểu là giữ BOOT xóa
  cấu hình lúc bật nguồn. Vào ngủ chờ thả nút BOOT trước, tránh
  ngủ xong dậy ngay.
- Tiết kiệm: chip deep sleep chỉ còn dòng rất nhỏ; cả bo dev
  (ổn áp, LED nguồn, micro/ampli vẫn cấp điện) vẫn ăn vài mA,
  nhưng thấp hơn rất nhiều so với nghe liên tục 0,5-1W.
- QC PASS: firmware biên dịch pioarduino core 3.3.12 SUCCESS,
  Flash 59,9%, RAM 24,0%, header DIO/16MB/80MHz; toàn bộ test
  server 188/188 PASS. Chưa test ngủ sâu trên bo thật.

## 2026-12-20 — Firmware 2.9.4 / Server 1.3.18 (sửa lệnh ngủ dậy sai)

Log thật: bảo "đi ngủ đi", không bấm BOOT mà robot vẫn nghe/dậy,
log ghi "bam BOOT, thuc day" sai. Gốc lỗi: câu chào ngủ được
http_api mở lại cửa sổ hội thoại (wake.touch sau mọi câu trả lời);
lượt sau trong cửa sổ nên wake_check bị tắt, server suy nhầm
wake_check=False là bấm BOOT.

- Firmware gửi cờ nguồn rõ X-Talk-Source: button|wake ở chunk/
  finish/talk; nguồn button chỉ khi giữ BOOT ghi >=0,5s. Server
  chỉ nhận BOOT khi cờ button nhất quán cả phiên chunk + finish;
  chunk lệch nguồn hạ xuống wake, không giả BOOT. Chunk trùng seq
  vẫn idempotent, log ghi "[trung seq - bo qua]".
- Đang ngủ: cửa sổ hội thoại vô hiệu, bắt kiểm tra tên; chỉ BOOT
  rõ hoặc transcript chứa tên rõ (Milu/Milo) mới dậy, còn lại im
  lặng 204 kể cả "00:00"/tiếng tivi. Câu chào ngủ đóng cửa sổ,
  không mở lại. Server trả X-Sleeping, firmware biết trạng thái
  ngủ, ngưỡng nghe gọi tên cao gấp đôi, Serial log [NGU].
- QC PASS: test mới tests/test_sleep_source.py 10/10 (tái hiện
  đúng log cũ: ngủ trong cửa sổ + lượt sau không tên -> im;
  nguồn không rõ -> im; gọi tên/BOOT rõ -> dậy; chunk trùng seq;
  lệch nguồn không giả BOOT), toàn bộ test cũ chạy lại — tổng
  188/188 PASS. Firmware biên dịch core 3.3.12 SUCCESS.

## 20/12/2026 — Mốc beta1 (firmware 2.9.3 / server 1.3.17)

Richard chốt đánh dấu bản hiện tại là **beta1** và lưu lên GitHub.
Bản này đã chạy trên bo thật: gọi tên Milu/Milo không cần bấm, gửi
tiếng theo đoạn 0,4 giây trong lúc nói, phát câu trả lời theo luồng,
log [NGHE]/[DO]/[TIME], lệnh ngủ tắt nghe, Groq/Gemini/Meta Muse,
một giọng nữ thống nhất, OTA kiểm SHA-256, hệ thống bán hàng.
QC server 178/178 PASS ở bản 1.3.17. Không kèm secrets, dữ liệu
người dùng, file .bin/.wav hay database trong repo.

## 2026-12-20 — Server 1.3.17 (tốc độ nhận dạng giọng nói STT, firmware giữ 2.9.3)

Richard: tốc độ nhận dạng giọng nói chậm. Số đo log thật trên bo:
Groq Whisper nghe thuần 0,66-0,99s/câu; Gemini nghe+nghĩ gộp
1,38-2,22s; Meta chưa có key thật chưa đo được.

- Cắt im lặng đầu/cuối WAV trước khi gửi STT (đệm trước 0,58s +
  đuôi chốt câu 0,32-0,45s): câu 3,03s còn 2,24s, bớt ~0,8s audio
  tải lên + xử lý mỗi lượt, áp cả Groq lẫn Gemini. Log [STT].
- Groq giữ kết nối HTTPS ấm dùng lại (keep-alive) thay mở TCP+TLS
  mới mỗi lượt, tiết kiệm ~100-300ms bắt tay/lượt; hỏng tự mở lại.
- Thêm do_stt.py: chạy trên máy có key thật đo từng nhà cung cấp
  (python do_stt.py [file.wav] [số_lượt]), in giây từng lượt +
  trung bình. Máy build không có key thật nên chưa đo trực tiếp.
- Sửa ngu giờ giấc (trưa 11:53 bảo sắp nửa đêm đi ngủ): mọi prompt
  (Groq/Gemini/Meta) nạp giờ thật kèm buổi (sáng/trưa/chiều/tối/đêm)
  + cấm suy diễn đêm/ngủ ban ngày, nhắc ngủ chỉ từ 22h. Chốt chặn
  cứng ở câu trả lời: 5h-22h câu chứa nửa đêm/khuya/đi ngủ bị thay
  bằng câu đúng giờ, log [GIO]. Test tests/test_time_guard.py 8/8.
- QC PASS: test mới tests/test_stt_speed.py 10/10 (cắt im lặng
  đúng số, file hỏng/toàn im lặng giữ nguyên, 2 lượt Groq chung
  1 kết nối, do_stt chạy), toàn bộ test cũ chạy lại.

## 2026-12-20 — Server 1.3.16 (sửa Gemini 400 + thêm Meta Muse, firmware giữ 2.9.3)

Log thật: một lượt Gemini HTTP 400 Bad Request, robot lui câu cơ bản.

- Nguyên nhân khả nghi nhất: generationConfig gửi
  thinkingConfig.thinkingBudget (0 cho câu ngắn, 512 câu dài) — model
  Gemini 3 dùng thinkingLevel, thinkingBudget=0 bị 400
  INVALID_ARGUMENT; thêm maxOutputTokens=120 nhỏ hơn ngân sách nghĩ.
  Đã bỏ thinkingConfig, maxOutputTokens 120->1024.
- Gemini 400 thì tự thử lại payload tối giản (bỏ generationConfig +
  system_instruction, gộp prompt vào câu hỏi) thay vì câu cơ bản ngay.
- gemini_call log thân lỗi gọn 1 dòng "[GEMINI] HTTP 400 <model>:
  <message>" để biết sai trường nào.
- Thêm nhà cung cấp Meta Muse: AI_PROVIDER=meta, key MODEL_API_KEY
  trong .env (lấy ở trang quản trị Meta Model API), model mặc định
  muse-spark-1.3 (META_MODEL), endpoint OpenAI-compatible
  https://api.meta.ai/v1. Nghe chữ bằng Groq Whisper nếu có key,
  không thì gửi input_audio cho Meta. Auto: Groq -> Meta -> Gemini.
  Chưa có key thật để test đường Meta thật.
- QC PASS: test mới tests/test_meta_gemini400.py 15/15 (payload
  không thinkingConfig, 400 thử lại, log thân lỗi, Meta endpoint/
  model/auth, thiếu key lui auto), toàn bộ test cũ 145/145 — tổng
  160/160 PASS.

## 2026-12-20 — Server 1.3.15 (log gon khi robot dong ket noi, firmware giu 2.9.3)

Log that: robot dong ket noi keep-alive (RST) lam server in
ConnectionResetError + traceback dai.

- QuietServer.handle_error bat ConnectionReset/Aborted/BrokenPipe/
  Timeout, in mot dong gon "[NET] Ket noi tu ... da dong - bo qua";
  loi that van in traceback day du.
- QC PASS: test moi tests/test_conn_reset.py 9/9 (RST that khong
  traceback, server van phuc vu), toan bo test cu 136/136 — tong
  145/145 PASS.

## 2026-12-20 — Firmware 2.9.3 / Server 1.3.14 (phản hồi tức thì)

Theo phân tích điểm nghẽn Richard gửi:

- VAD hai tầng: RMS tụt rõ dưới nền x1.25 chốt câu 320ms, âm nhỏ/ồn
  giữ 450ms; flush micro 4->2 cụm; beep BOOT 120->60ms, chống dội
  nút 50->20ms.
- Phát luồng PCM ngay khối đầu câu 1 (khối 16KB vào queue phát khi
  nhận, không tải trọn WAV); câu tiếp prefetch phát luồng trong lúc
  câu trước đang kêu; queue phát 4->12 khối.
- Chunk gửi 0,5->0,4s (6400 mẫu), keep-alive/reuse kết nối cả hai
  phía (HTTP/1.1 server), lỗi tạm thời thử lại nhanh 1 lần, chỉ
  fallback /talk khi lỗi fatal 401/404/409.
- Trong cửa sổ hội thoại server bỏ kiểm tra tên nặng.
- QC PASS: server 136/136 (25+21+18+22+23+6+4+8+9), firmware biên
  dịch pioarduino core 3.3.12 SUCCESS Flash 59,5% RAM 23,9%.

## 2026-12-20 — Server 1.3.13 (nhanh + khôn + lệnh ngủ, firmware giữ 2.9.2)

Richard chê phản hồi chậm (tổng 2,3-3,3s) và robot ngu.

- Nhanh: Gemini thinkingBudget 0 câu ngắn, maxOutputTokens 300->120;
  prompt gọn, trả lời đúng 1 câu dưới 25 từ, trần 240->160 ký tự;
  TTS cắt câu đầu <=70 ký tự; Groq mặc định gpt-oss-20b.
- Khôn: câu khó (dài, tại sao/so sánh/tính toán/kế hoạch) tự chuyển
  model mạnh gpt-oss-120b reasoning medium, câu đơn giản model nhanh;
  Gemini audio dài cho thinking 512. Ngữ cảnh/trí nhớ tên-sở thích giữ.
- Lệnh ngủ: "Milu đi ngủ đi / tắt đi / ngủ đi" -> chào rồi tắt nghe,
  log [NGU]; chỉ bấm BOOT hoặc gọi tên rõ mới dậy.
- QC PASS: test mới tests/test_speed_sleep.py 8/8, toàn bộ test cũ
  128/128 — tổng 136/136 PASS.

## 2026-12-20 — Firmware 2.9.2 (tai nhạy ổn định, server giữ 1.3.12)

Richard báo lại không nhạy như lúc nãy. Log thật: nền ồn 623-2142,
ngưỡng cũ nền x2 = 1246-4284, giọng RMS 1343-5266 — nền bị tivi
kéo lên rồi ngưỡng vượt cả giọng nói gần.

- Hiệu chuẩn nền liên tục bám mức thấp: yên xuống nhanh, ồn lên
  rất chậm, trần nền 900 nên ngưỡng bắt đầu không vượt ~1300.
  Hiệu chuẩn đầu 0,8s sau boot bám mức thấp nhất.
- Ngưỡng bắt đầu max(350, nền x1.45) thay vì x2.
- Chống tivi/nhiễu bằng phổ giọng: tỉ lệ qua điểm 0 trong dải
  giọng nói + xác nhận 3/6 cụm + câu tối thiểu 0,4s; server vẫn
  kiểm tra tên gọi nên tivi không gọi tên thì im lặng.
- Đệm trước 0,4s -> 0,58s giữ đầu câu.
- Log RMS/nền/ngưỡng mỗi giây khi chờ (tắt bằng FEATURE_PERF_LOG=0).
- QC PASS: mô phỏng VAD tests/test_vad_sim.py 9/9 theo số log
  thật; biên dịch core 3.3.12 SUCCESS, header DIO/16MB/80MHz.

## 2026-12-20 — Server 1.3.12 (hiển thị câu nghe được, firmware giữ 2.9.1)

- Mỗi lượt in log: [NGHE] Robot <id> - "nguyên văn câu nhận diện"
  kèm nhãn [goi ten] / [khong goi ten] / [trong cua so hoi thoai] /
  [bam nut]; không nghe rõ in [khong nghe ro]. Áp dụng cả Groq
  Whisper lẫn Gemini, kể cả lượt im lặng không gọi tên.
- QC PASS: test mới tests/test_nghe.py 4/4, toàn bộ test cũ
  115/115 — tổng 119/119 PASS.

## 2026-12-20 — Server 1.3.11 (Groq 429 cooldown, firmware giữ 2.9.1)

Tối ưu theo log đo thật: chunk chạy tốt, audio 2,3-3,5s, tổng lượt
2,29-2,95s, nhưng Groq Whisper 429 hết hạn mức ngày mà server vẫn
thử Groq mỗi lượt rồi mới lui Gemini, log lỗi dài nhiều dòng.

- Groq trả 429: ghi nhớ thời gian chờ (header Retry-After hoặc
  "try again in 14m24s" trong body; không biết thì nghỉ 15 phút),
  trong thời gian đó bỏ qua Groq, đi thẳng Gemini. Hết chờ tự
  thử Groq lại. Streaming chat 429 cũng không thử lại bản thường.
- Log lỗi 429 rút còn một dòng: "[GROQ] 429 het han muc, bo qua
  Groq X phut, di thang Gemini".
- Kiểm chứng QC: test mới tests/test_groq_cooldown.py 6/6, toàn bộ
  test cũ 109/109 (server 25, stream 21, perf 18, sales 22,
  upgrade 23) — tổng 115/115 PASS.

## 2026-12-20 — Firmware 2.9.1 / Server 1.3.10 (log đo thông số [DO])

Richard lệnh thêm log đo để đánh giá, chỉnh ổn thì bỏ sau:

- **Firmware (`perf_log` mới, `FEATURE_PERF_LOG=1` trong
  `robot_config.h`):** mỗi lượt wake/button in đúng 1 dòng `[DO]`
  trên Serial gồm mốc ms tương đối: cất tiếng nhận (`voice_ms`,
  wake trừ ~0,4s đệm trước), chốt câu (`close_ms`), độ dài tiếng,
  RMS/đỉnh/đỉnh RMS/nền/ngưỡng bắt đầu/ngưỡng chốt, chunk đầu vào
  queue/gửi xong đầu/cuối + số chunk + thời gian gửi trung bình/
  lớn nhất, bắt đầu finish/talk, nhận header, tải xong câu đầu,
  phát tiếng đầu, chốt câu→phát đầu, tổng lượt, HTTP, byte/câu trả
  lời, heap/PSRAM thấp nhất trong lượt, số lỗi + lỗi cuối
  (chunk/timeout/fallback/ngắt lời/offline...). Tắt hẳn bằng
  `FEATURE_PERF_LOG=0`.
- **Server (`robot_server/perf.py` mới, `PERF_LOG=1` trong `.env`):**
  mỗi lượt in 1 dòng `[DO]` gồm nguồn `/talk` hay `/talk/finish`,
  kết quả (reply_sent/silent_204/cancelled/quota/rate_limit/error),
  nhà cung cấp, độ dài tiếng, số chunk + khoảng chunk đầu→cuối +
  RMS đỉnh/speech/silence phía server, thời gian nghe chữ (STT),
  nghĩ (LLM; Gemini gộp nghe+nghĩ), đọc câu đầu (TTS), tổng AI,
  tổng server, byte/số câu trả lời, số lỗi + lỗi cuối. Tắt bằng
  `PERF_LOG=0` trong `.env` rồi chạy lại server.
- **Kiểm chứng:** test mới `tests/test_perf.py` 18/18 (đủ trường,
  chunk metrics, tắt công tắc không in, lượt 204); test cũ stream
  21/21, nâng cấp 23/23, server 25/25, bán hàng 22/22. Firmware
  biên dịch pioarduino core 3.3.12 SUCCESS, header DIO/16MB/80MHz
  kiểm chứng esptool. Chưa test bo thật: giải nén đè server (giữ
  `.env`), chạy lại, bấm RST OTA 2.9.1, nói vài câu rồi gửi lại
  dòng `[DO]` Serial + server để đánh giá/chỉnh.

## 2026-12-20 — Firmware 2.9.0 / Server 1.3.9 (gửi tiếng theo đoạn + VAD server + ngắt lời)

Theo thứ tự sửa Richard gửi (timeout/chống treo → buffer phát →
tách task → VAD thu âm → giao thức streaming → RAM/watchdog/mất
mạng), giữ kiến trúc module, `/talk` cũ vẫn chạy cho firmware cũ:

1. **Timeout/chống treo (`talk_client.cpp`):** mọi HTTP có trần
   (chunk 4s, cancel 3s, finish/talk 60s, câu sau 30s), tải WAV
   kẹt dữ liệu 15s/tổng 60s thì bỏ, chờ phát có hạn = thời lượng
   tiếng + 15s, queue phát đầy chờ tối đa 20s, chờ task gửi tối
   đa 4s rồi lui `/talk` trọn câu. Không còn vòng chờ vô hạn.
2. **Buffer phát (`audio_out.cpp`):** phát PCM theo cụm 1024 mẫu
   ngắt được giữa chừng; queue phát 4 câu trong PSRAM (trần tải
   2MB/câu); đường phát stream cũ thêm chống kẹt 5s. Tiếng còn
   trong đệm DMA I2S kêu nốt đoạn rất ngắn khi ngắt (ESP_I2S
   không có API xả đệm).
3. **Tách task FreeRTOS:** vòng lặp chính giữ micro + nút BOOT;
   task gửi riêng core 0 + queue 32 đoạn POST `/talk/chunk`
   song song lúc ghi; task phát riêng + queue câu giữ I2S loa,
   tải câu TTS sau trong lúc phát câu trước. Mỗi kênh I2S một
   chủ sở hữu. Hủy tác vụ cũ bằng số thế hệ (generation): đoạn/
   câu lượt cũ bị bỏ. Bỏ delay thừa (vòng lặp 20→5ms, sau lượt
   nói 300→100ms, chờ bằng vTaskDelay 5ms kèm kiểm tra nút).
4. **Thu âm/VAD:** giữ VAD RMS thích ứng + đệm trước 0,4s, chốt
   câu dứt tiếng 0,45s không chờ timeout dài; đoạn 0,5s chỉ gửi
   khi VAD đã bắt đầu câu (ồn lúc rảnh không gửi, không tốn lượt).
5. **Giao thức streaming server (`stream_in.py` mới):**
   `POST /talk/chunk` PCM16 16kHz đoạn ~0,5s + `X-Chunk-Seq` +
   `X-Stream-Session` + token, VAD RMS server khung 20ms trả
   speech/silence + gợi ý chốt câu; `POST /talk/finish` chốt
   câu (đoạn cuối đi kèm body) xử lý y hệt `/talk`
   (quota/rate/wake/204/phát theo dòng); `POST /talk/cancel`
   hủy phiên nhận + hàng TTS + lượt AI đang xử lý. Trần phiên
   15s, hết hạn 30s, thiếu đoạn trả 409 để firmware lui `/talk`.
   **Ngắt lời:** đang phát bấm BOOT ≥60ms dừng loa, bỏ hàng câu,
   cancel server; giữ tiếp nút thì ghi câu mới ngay. Giọng nói
   ngắt lời có code nhưng tắt mặc định (`FEATURE_VOICE_BARGE_IN
   0`) vì chưa có AEC chống tiếng loa tự kích như Willow.
6. **RAM/PSRAM/watchdog/mất mạng:** log heap/PSRAM khi tạo task;
   buffer câu/đoạn ở PSRAM, stack task gửi 12KB/phát 6KB; task
   chờ bằng queue/vTaskDelay nên không đói watchdog; Wi-Fi tự
   nối lại (`setAutoReconnect`) + module offline nối lại 10s,
   hàng đợi câu khi mất mạng giữ nguyên, chunk lỗi tự lui
   `/talk`, phiên server tự hết hạn.

- **Kiểm chứng:** test mới `tests/test_stream_in.py` HTTP thật
  local 21/21 (sai token 401 cả 3 đường, VAD + gợi ý chốt câu,
  ghép đúng trọn câu, thiếu đoạn 409, cancel phiên/hàng TTS/
  giữa lúc AI nghĩ, wake 204, `/talk` cũ); đo finish→WAV đầu
  0,31s so `/talk` 0,30s với AI giả lập 0,3s trên localhost
  (tải tiếng localhost không đáng kể — lợi thật là đoạn đã gửi
  song song trong lúc nói, finish chỉ còn đoạn cuối <0,5s, và
  server VAD sớm); test cũ nâng cấp 23/23, server 25/25, bán
  hàng 22/22. Firmware biên dịch pioarduino core 3.3.12
  SUCCESS, header DIO/16MB/80MHz kiểm chứng esptool.
- **Chưa test bo thật:** cần Richard giải nén đè server (giữ
  `.env`), chạy lại, bấm RST cho robot OTA 2.9.0; Serial phải
  hiện banner v2.9.0 + SAN SANG, log `[CHUNK]` khi nói, bấm
  BOOT lúc robot đang trả lời phải dừng phát. Nghiên cứu bổ
  sung Willow/Home Assistant Wyoming/Realtime trong
  `NGHIEN_CUU_XIAOZHI.md`; WakeNet/AFE cần ESP-IDF + model
  Milu nên để sau.

## 2026-12-20 — Firmware 2.8.8 (bỏ câu đệm, phản hồi luôn)

- **Lệnh Richard:** "Bỏ cái câu dạ em nghe đây đi mà phải phản hồi
  luôn chứ" — bỏ hẳn câu đệm "Dạ, em nghe đây" phát khi chốt câu
  (thêm ở 2.8.5). Robot gửi thẳng lên server, câu đầu tiên phát ra
  là câu trả lời thật (phát theo dòng từng câu như cũ).
- Server giữ 1.3.8. Biên dịch pioarduino core 3.3.12, cấu hình
  flash qio_opi/dio/16MB như 2.8.7, header ảnh DIO/16MB/80MHz
  kiểm chứng esptool. Chưa test bo thật.

## 2026-12-20 — Firmware 2.8.7 (sửa gốc lỗi OTA quay lui + đếm rollback đúng)

- **Lỗi Richard báo:** robot vẫn 2.8.2, log "[OTA] Ban 2.8.6 da
  rollback 2 lan - DUNG tai lai" — chống vòng lặp chặn luôn bản tốt.
- **Nguyên nhân thật (rà soát toàn bộ đường OTA):** manifest, tải
  streaming, SHA-256, `Update.end(true)` đều đúng. Sai ở cấu hình
  biên dịch PlatformIO từ 2.8.1: `memory_type = opi_opi` (flash
  octal) + header ảnh DOUT/8MB, trong khi bo YD-ESP32-23 N16R8 là
  flash quad 16MB. Bản OTA biên dịch kiểu đó không boot được trên
  bo thật nên bootloader quay lui về 2.8.2 (bản nạp tay Arduino
  IDE). Bản 2.8.0 OTA boot được có header DIO. Đã đổi
  `memory_type = qio_opi` (flash quad + PSRAM octal),
  `flash_mode = dio`, flash 16MB — ảnh 2.8.7 kiểm chứng header
  DIO/16MB/80MHz, checksum + validation hash hợp lệ.
- **Đếm rollback đúng:** tải xong chỉ ghi "chờ kiểm chứng", chưa
  đếm. Chỉ đếm khi boot lại vẫn bản cũ (bản mới không tới được
  mốc sẵn sàng). Boot tới mốc sẵn sàng (`otaMarkReady` ở dòng
  SAN SANG) thì xóa đếm + xác nhận hợp lệ hủy rollback. Trước
  đây đếm ngay lúc tải nên 2 lần tải là chặn. Mô phỏng 5 tình
  huống (thành công, rollback 1 lần, boot lại không đếm thêm,
  rollback 2 lần mới chặn, bản khác không chặn) đạt 5/5.
- Nội dung tai nhạy 2.8.6 giữ nguyên. Server giữ 1.3.8.
- Biên dịch pioarduino core 3.3.12 SUCCESS. Chưa test bo thật:
  cần Richard bấm RST cho OTA 2.8.7, Serial phải hiện banner
  v2.8.7 + SAN SANG.

## 2026-12-20 — Server 1.3.8 (LLM streaming kiểu Xiaozhi)

- **Nghiên cứu xiaozhi-esp32 / xiaozhi-esp32-server**
  (`NGHIEN_CUU_XIAOZHI.md` trong gói): nó nhanh nhờ chồng chéo
  mọi khâu — WakeNet trên chip, Opus 60ms qua WebSocket, Silero
  VAD server, ASR streaming, LLM stream token, TTS tách câu.
- **Áp dụng ngay: LLM streaming.** Groq chat `stream=true`;
  câu đầu của `reply` vừa đủ là TTS câu đó ở luồng nền trong
  lúc model còn sinh chữ, robot nhận câu đầu từ cache. Lỗi
  streaming tự lui đường thường. Test stub: TTS bắt đầu 0,02s,
  LLM xong 0,62s; test nâng cấp 23/23.
- Để sau: gửi audio theo đoạn nhỏ, Silero VAD server, WakeNet
  trên chip (cần ESP-IDF), WebSocket + Opus + ngắt lời.
- Firmware giữ 2.8.6.

## 2026-12-20 — Firmware 2.8.6 (tai nghe nhạy hơn, chốt câu nhanh)

- **Lỗi Richard báo:** nói một lúc mới nhận giọng, nói xong một
  lúc mới phản hồi; log server nhiều lượt ghi âm ~15 giây.
- **VAD đổi từ đỉnh (peak) ngưỡng 1500 sang RMS ngưỡng 450:**
  nhạy với giọng nói gần, ổn định hơn. Bắt đầu câu phải vượt
  nền ồn rõ rệt (RMS > nền x2) để chống nghe lỏm tivi; hiệu
  chuẩn nền ồn 1,2 giây ở lần nghe đầu sau boot; nền chỉ lên
  chậm nên giọng nói không kéo ngưỡng.
- **Đệm trước 0,4 giây:** không mất đầu câu khi vừa cất tiếng.
- **Chốt câu nhanh:** dứt tiếng 0,45 giây (trước 0,6), trần câu
  thường 8 giây.
- **Log Serial chẩn đoán:** RMS/dinh/nền/ngưỡng khi bắt đầu,
  RMS/ngưỡng chốt khi dứt tiếng, độ dài câu khi chốt.
- **Mô phỏng VAD:** phòng yên + giọng nhỏ RMS 900 bắt ngay, chốt
  sau dứt tiếng ~0,45s; tivi RMS 700–1200 không kích hoạt;
  tivi + giọng RMS 3000 bắt đúng giọng.
- Server giữ 1.3.7.

## 2026-12-20 — Server 1.3.7 / Não 1.3.1 (chống học lỏm tivi)

- **Lỗi Richard báo:** không ai nói Milu cứ lặp "Đã subscribe kênh
  Ghiền Mì Gõ" — robot nghe lỏm tivi, não học và lặp lại.
- **Không học nghe lỏm:** chỉ học trí nhớ khi nói trực tiếp (bấm
  BOOT, trong cửa sổ hội thoại, hoặc vừa gọi tên).
- **Lọc câu rác tivi/quảng cáo** (subscribe, đăng ký kênh, nhấn
  chuông...): im lặng không trả lời, không vào lịch sử/ngữ cảnh
  prompt, trí nhớ bẩn cũ bị lọc khỏi ngữ cảnh; câu trả lời chứa
  nội dung rác bị thay câu đáp sạch.
- **Chống lặp:** câu trả lời trùng câu vừa nói thì đổi cách đáp.
- **Xóa trí nhớ bẩn:** trang khách hàng nút "Xóa trí nhớ", hoặc
  admin DELETE /admin/brain/<mã robot> kèm X-Admin-Key; xóa xong
  robot quên cả tên/sở thích, token và gói cước giữ nguyên.
- Firmware giữ 2.8.5, không cần OTA lại.

## 2026-12-20 — Server 1.3.6 (một giọng nữ duy nhất)

- **Lệnh Richard:** lúc giọng nam lúc giọng nữ, phải đồng bộ.
  Nguyên nhân: đường chính Google Translate giọng nữ, dự phòng
  Gemini giọng Puck nam, edge HoaiMy nữ, câu đệm đóng sẵn nữ —
  Gemini chen vào là đổi giới tính giọng.
- **Chốt một giọng nữ cho mọi tiếng robot phát:** cấu hình duy
  nhất `TTS_VOICE=nu` trong `.env`; Google Translate vi nữ,
  Gemini đổi Puck -> **Kore** nữ, edge HoaiMy nữ, khớp câu đệm
  "Dạ, em nghe đây" + câu offline đóng sẵn trong firmware.
  Áp dụng cho trả lời, thông báo cập nhật, câu cơ bản, nhắc việc.
- **Chặn giọng nam lọt lại:** đặt `TTS_VOICE` bằng giọng Gemini
  nữ (Kore/Aoede/Leda...) thì đổi âm sắc vẫn nữ; giọng nam
  (Puck, NamMinh...) tự ép về Kore/HoaiMy. Server cũ `server/`
  cũng đổi Puck -> Kore. Cache TTS khóa theo giọng nên câu cũ
  giọng nam không bị phát lại.
- **Kiểm chứng:** test cấu hình 3 trường hợp (mặc định, ép nam,
  đổi giọng nữ) đúng; test nâng cấp 23/23, server 25/25 PASS.
  Firmware giữ 2.8.5, không cần OTA lại.

## 2026-12-20 — Server 1.3.5 + Firmware 2.8.5 (phát tiếng theo dòng, phản hồi tức thì)

- **Lệnh Richard:** phải trả lời tức thì, kiến trúc phát tiếng theo
  dòng như Xiaozhi.
- **Phản hồi tức thì:** chốt câu xong robot phát ngay câu đệm đóng
  sẵn "Dạ, em nghe đây" (không chờ mạng) khi bấm BOOT hoặc đang
  trong cửa sổ hội thoại 5 phút; gọi tên lần đầu không đệm để tránh
  kêu nhầm khi người ta nói chuyện với nhau.
- **Phát theo dòng:** server tách câu trả lời thành từng câu ngắn,
  chỉ TTS câu đầu rồi trả ngay kèm header X-Stream-Id/X-Stream-Total;
  các câu sau TTS sẵn ở nền vào cache trong lúc robot phát câu đầu,
  robot hỏi tiếp GET /talk/next?stream=&index= từng câu (kiểm token
  + đúng robot). Câu dài kể chuyện cắt tiếp theo dấu phay ~110 ký tự.
- **Đọc tiếng nhanh (1.3.4 gộp vào):** Google Translate TTS tiếng
  Việt không key đo 0,51-0,86 giây/câu làm đường chính; Gemini TTS
  (2,73s, hay 429) dự phòng; edge-tts (18-22s, khóa IP) cuối cùng
  với trần chờ 8 giây. Groq Orpheus chỉ Anh + Ả Rập, không dùng.
- **Thời gian tới tiếng đầu:** câu đệm ~0 giây sau chốt câu; câu trả
  lời đầu = Whisper ~0,9s + LLM ~0,7s + TTS câu đầu ~0,7s ≈ 2,3 giây
  (đo TTS thật 0,68s), các câu sau lấy cache ~0 giây chờ.
- **Lưu ý:** log ghi âm 15,0 giây là robot chưa OTA 2.8.4; bản
  2.8.5 giữ VAD thích ứng + trần câu gọi tên 8 giây của 2.8.4.
  Bấm RST sau khi chạy server mới để robot tự cập nhật.
- **Kiểm chứng:** tách câu + dòng TTS thật 3 câu (câu đầu 0,68s,
  câu sau cache), sai robot bị chặn; test nâng cấp 23/23, server
  25/25, bán hàng 22/22; firmware biên dịch pioarduino core 3.3.12
  SUCCESS. Chưa test bo thật.

## 2026-12-20 — Server 1.3.4 (đọc tiếng nhanh, hết chờ 19 giây)

- **Log thật:** Gemini TTS 429 Too Many Requests, lui edge-tts
  18,35 giây, tổng lượt 19,04 giây. Ghi âm vẫn 15,0 giây — robot
  chưa OTA 2.8.4 (bản đó trần câu gọi tên 8 giây + VAD thích ứng),
  cần bấm RST sau khi chạy server mới.
- **Đường đọc mới:** Google Translate TTS (gtts) tiếng Việt, không
  key, đo thật 0,51 giây/câu (0,75-0,86 giây gồm giải mã WAV),
  cache câu đã đọc ~0 giây. Groq Orpheus chỉ có tiếng Anh + Ả Rập
  nên không dùng được cho tiếng Việt; Piper local có giọng Việt
  nhưng gói cài Windows nặng (model ~63MB + onnxruntime) nên để sau.
- **Thứ tự TTS theo tốc độ đo:** gtts -> Gemini (2,73s, hay 429)
  -> edge dự phòng cuối với trần chờ 8 giây (trước treo 18-22 giây
  khi bị khóa IP). `TTS_PROVIDER` trong .env đổi thứ tự được.
- **Kiểm chứng:** đọc thật 2 câu tiếng Việt ra WAV 0,75/0,86 giây,
  cache 0,00 giây; test nâng cấp 23/23, test server 25/25.
  Firmware giữ 2.8.4.

## 2026-12-20 — Server 1.3.3 + Firmware 2.8.4 (tốc độ + thông minh)

- **Lệnh Richard:** robot "ngu ngu", phản hồi chậm; gọi "Milu" nhưng
  máy nghe thành "Milo".
- **Log thật đo được:** mọi lượt ghi âm 480044 byte (~15,0 giây, chạm
  trần) vì VAD ngưỡng cố định không thấy im lặng trong phòng ồn;
  edge-tts đọc tiếng 22,49 giây, tổng lượt 24,10 giây, có lượt edge
  lỗi close 1006 (rate limit IP); Gemini 429 Too Many Requests;
  Whisper nghe 0,83-0,99 giây, LLM 0,69-0,75 giây (nhanh).
- **Firmware 2.8.4:** VAD thích ứng theo nền ồn (đo nền lúc rảnh,
  bắt đầu câu khi tiếng vượt hẳn nền, chốt câu khi tiếng tụt tương
  đối so với đỉnh câu, không cần im tuyệt đối), trần câu gọi tên
  15s -> 8s, im lặng chốt câu 1000ms -> 600ms, chờ sau phát loa
  800ms -> 400ms. Mô phỏng: nền TV 3000, nói 2 giây ở mức 9000 ->
  chốt câu sau 2,58 giây (trước: chạm trần 15 giây); chỉ có TV
  không ai nói thì không kích hoạt.
- **Server 1.3.3:** model Groq mặc định `openai/gpt-oss-20b` ->
  `openai/gpt-oss-120b` (thông minh hơn, vẫn free) +
  `reasoning_effort=low` (model suy luận nghĩ ít, trả lời nhanh);
  kiểm tra gọi tên bằng khớp chữ trên transcript Whisper, bỏ chỉ
  dẫn kiểm tra tên trong prompt LLM, chấp nhận cả
  Milu/Mi Lu/Milo/Mi-lô/Mi lo là gọi tên; Whisper có gợi ý tên
  "Milu" để nghe đúng hơn; tính cách não 1.3.0 hiểu khẩu ngữ, trả
  lời 1-2 câu dưới 40 từ, cắt cứng 320 -> 240 ký tự; TTS Gemini
  trước (2,73 giây trong log), edge dự phòng, cache câu đã đọc;
  nạp trí nhớ vào prompt truy vấn thẳng facts + 4 lượt gần nhất.
- **Mục tiêu đo:** sau khi nói xong, chốt câu 0,6s + Whisper ~0,9s
  + LLM ~0,7s + TTS Gemini ~2,7s (cache thì ~0s) ≈ dưới 5 giây.
  Giới hạn thật: mỗi lượt vẫn qua mạng 3 chặng (nghe, nghĩ, đọc)
  nên không thể tức thì như người; Gemini 429 thì lui edge-tts.
- **Kiểm chứng:** test nâng cấp 23/23, test server 25/25, mô phỏng
  VAD 4 tình huống, stub Groq đúng model/reasoning/không prompt
  kiểm tra tên, khớp tên Milo/Mi-lô đạt. Firmware biên dịch
  pioarduino core 3.3.12 SUCCESS. Chưa test bo thật.

## 2026-12-20 — Server 1.3.2 (đổi model Groq mặc định)

- **Lỗi (máy thật Richard):** Groq HTTP 404 `The model
  'llama-3.3-70b-versatile' does not exist or you do not have access
  to it` (`model_not_found`). Gemini dự phòng chạy được.
- **Nguyên nhân:** Groq rút `llama-3.3-70b-versatile` (và
  `llama-3.1-8b-instant`) khỏi free/developer tier từ 16/08/2026,
  chỉ còn enterprise; model thay thế `openai/gpt-oss-20b` /
  `openai/gpt-oss-120b`.
- **Cách sửa:** mặc định `GROQ_CHAT_MODEL=openai/gpt-oss-20b` (nhanh,
  free tier), ghi đè trong `.env` được (kể cả alias `GROQ_MODEL`);
  muốn thông minh hơn đặt `openai/gpt-oss-120b`. Whisper
  `whisper-large-v3-turbo` rà lại vẫn production, giữ nguyên.
  Firmware giữ 2.8.3.
- **Kiểm chứng:** test stub Groq nhận đúng model mới trong request;
  test nâng cấp chạy lại. Chưa test key Groq thật của Richard.

## 2026-12-20 — Server 1.3.1 + Firmware 2.8.3 (câu cơ bản khi mất AI)

- **Lệnh Richard:** không kết nối được AI thì robot nói câu cơ bản,
  không echo tiếng gốc.
- **Server:** mọi nhà cung cấp AI lỗi → câu cơ bản xoay vòng 3 câu
  ("Xin chào, em là Milu. Em chưa kết nối được...") kèm giờ thật,
  đọc bằng edge-tts + cache; TTS cũng lỗi thì bíp. Hát/kể chuyện/
  nhắc việc/giờ/thời tiết có sẵn vẫn chạy không cần AI (kỹ năng
  server). Ngoài cửa sổ gọi tên vẫn im lặng 204.
- **Firmware 2.8.3:** 5 câu thoại offline đóng sẵn vào flash
  (`phrases_embedded.h`, ~561KB, app 56,2%/3MB). Trước đây đọc
  LittleFS `/phrases/*.wav` nhưng partition `app3M_fat9M_16MB`
  không có `spiffs` nên không bao giờ nạp được, luôn bíp thay thế
  và log lỗi LittleFS mỗi boot — nay bỏ LittleFS.
- **Kiểm chứng:** câu cơ bản 3 câu xoay vòng + giờ đúng; test nâng
  cấp 23/23; firmware pioarduino core 3.3.12 SUCCESS. Chưa test bo
  thật: OTA 2.8.3 từ 2.8.2, rút mạng nghe câu mất mạng thật.

## 2026-12-20 — Server 1.3.1 (sửa timezone Windows + Groq 403)

- **Lỗi (Windows thật):** Groq `HTTP Error 403: Forbidden`, lui Gemini
  thì `No time zone found with key Asia/Ho_Chi_Minh` → echo.
- **Nguyên nhân:** (1) Python Windows không có sẵn tzdata nên
  `ZoneInfo` vỡ, mà `realtime_context()` nằm trong đường AI nên hỏng
  cả lượt Gemini. (2) `urllib` gửi User-Agent mặc định
  `Python-urllib` bị Cloudflare của api.groq.com chặn 403 dù key đúng.
- **Cách sửa:** đóng gói `tzdata` vào `server_modular/vendor/`
  (config nạp vendor vào sys.path ngay đầu); `skills.tz()` dự phòng
  offset cố định theo tên múi giờ, cuối cùng giờ hệ thống, không bao
  giờ ném lỗi; `realtime_context()` bọc try. Groq request thêm
  User-Agent `MiluRobot/1.3`, lỗi HTTP log thân lỗi (không lộ key).
  Model Groq giữ nguyên: `whisper-large-v3-turbo` +
  `llama-3.3-70b-versatile`.
- **Kiểm chứng:** giả lập thiếu tzdata → offset +7, giờ đúng; Groq
  stub 403 → log thân lỗi, lui Gemini thành công; test nâng cấp
  23/23 PASS. Firmware giữ 2.8.2.

## 2026-12-20 — Firmware 2.8.2 (sửa vòng lặp OTA rollback)

- **Lỗi:** 2.8.0 tải 2.8.1, SHA-256 khớp, báo cập nhật xong, nhưng
  boot lại vẫn 2.8.0 rồi OTA tiếp vô hạn (bo thật Richard).
- **Cách sửa:** đánh dấu firmware hợp lệ (`otaMarkValidIfPending`)
  ngay đầu `setup()`, trước I2S/Wi-Fi/module — trước đây gọi sau
  `otaCheckUpdate()` nên bản mới lỗi ở khâu nào trước đó sẽ bị
  bootloader rollback. Thêm chống vòng lặp: cùng một version bị
  rollback 2 lần thì dừng tải lại, chờ bản khác trên server (đếm
  trong NVS, boot đúng version thì xóa đếm). Log thêm phân vùng
  boot kế tiếp sau `Update.end(true)`.
- **Kiểm chứng:** rà đường boot/rollback (chỉ một chỗ đánh dấu hợp
  lệ, ở đầu setup; đếm thử ghi trước reboot, xóa khi boot đúng
  version), biên dịch pioarduino core 3.3.12 SUCCESS, image hợp lệ
  checksum + validation hash. Chưa test bo thật: Richard nạp tay
  2.8.1 bằng Arduino IDE thoát vòng lặp trước, rồi OTA lên 2.8.2.

## 2026-12-20 — Firmware 2.8.1 (sửa lỗi GDMA, không thêm tính năng)

- **Lỗi:** các bản biên dịch PlatformIO 2.7.0–2.8.0 trên bo thật báo
  `gdma_register_rx/tx_event_callbacks: user context not in internal
  RAM`, micro + loa không khởi tạo được. Mở I2S ngay đầu boot
  (2.7.2) vẫn lỗi, heap trong còn 304024 byte — không phải phân mảnh.
- **Nguyên nhân gốc:** PlatformIO trên máy build dùng Arduino-ESP32
  core **3.1.3** — bản có bug I2S/GDMA trên ESP32-S3 + PSRAM
  (kênh I2S cấp phát rơi vào PSRAM, GDMA từ chối đăng ký callback).
  Bug xuất hiện 3.1.2, đã sửa từ core **3.2.0**. Arduino IDE của
  Richard dùng core **3.3.12** nên nạp tay chạy tốt.
- **Cách sửa:** biên dịch bằng pioarduino platform
  `55.03.312-1` = Arduino core **3.3.12**, khớp Arduino IDE.
  Giữ nguyên mọi tính năng 2.8.0.
- **Kiểm chứng:** build mới framework Arduino core 3.3.12,
  sdkconfig `CONFIG_I2S_ISR_IRAM_SAFE=1` (bản 3.1.3 không có),
  biên dịch PlatformIO SUCCESS Flash 39,2% RAM 18,7%;
  chưa test trên bo thật, Richard OTA xong kiểm tra Serial thấy
  `[MIC] I2S micro san sang` + `[LOA] I2S loa san sang`.

## 2026-12-20 — Firmware 2.8.0 / Server 1.3.0 / Não 1.2.0

Richard chọn 5 mục nâng cấp (1, 2, 3, 5, 10) + 3 lệnh bổ sung:

- **Giọng tự nhiên + nhanh hơn:** trả lời 1–3 câu ngắn (cắt cứng
  320 ký tự, hát/kể chuyện được dài hơn), cache câu đã đọc
  (`tts_cache`), log `[TIME]` từng khâu nghe/nghĩ/đọc/tổng lượt,
  giọng cấu hình trong `.env` (`TTS_VOICE`, `EDGE_TTS_VOICE`).
- **Nhớ sâu + nhắc việc:** não học lịch sinh hoạt (giờ dậy, giờ uống
  thuốc...). Nói "nhắc tôi 7 giờ sáng mai uống thuốc", "nhắc tôi sau
  10 phút tắt bếp", "mỗi ngày 6 giờ nhắc tôi tập thể dục" → server
  lưu, tới giờ robot tự đọc nhắc (firmware rảnh 20 giây hỏi server
  `/reminder/next`). Nhắc một lần hoặc hằng ngày.
- **Hát/kể chuyện:** "hát đi" hát đoạn ngắn, "kể chuyện" kể truyện
  3 phần, "kể tiếp" nối phần sau. Có sẵn trong server, không tốn
  lượt AI cho phần nội dung.
- **Giờ/thời tiết/tin tức thật:** giờ theo `TIMEZONE`, thời tiết
  Open-Meteo không cần key (vị trí `WEATHER_*`, mặc định TP.HCM),
  tin RSS VnExpress (`NEWS_RSS_URL`). Lỗi mạng thì báo thật, không bịa.
- **Combo API miễn phí:** `AI_PROVIDER=auto|groq|gemini|echo`.
  Groq Whisper nghe + Groq LLM nghĩ + edge-tts đọc (đóng gói sẵn
  `vendor/`, Windows không cài tay; giải mã MP3 cần ffmpeg hoặc
  miniaudio, không có thì tự lui Gemini TTS). Auto: có key Groq
  dùng Groq, lỗi lui Gemini, không key thì echo như cũ.
  Key Groq miễn phí lấy tại console.groq.com → `GROQ_API_KEY` trong `.env`.
- **Thông báo cập nhật bằng giọng nói:** thấy bản mới robot nói
  "Có bản cập nhật mới, chờ em xíu nhé" trước khi OTA; reboot xong
  nói "Cập nhật xong rồi! Tính năng mới: ..." (ghi chú từ
  `firmware_notes.txt`, manifest OTA có trường `notes`), đánh dấu
  NVS chỉ báo một lần. Server không cấp được tiếng thì bíp dự phòng.
- **Chỉnh âm lượng bằng giọng nói:** "tăng âm lượng", "to lên",
  "nhỏ lại", "âm lượng mức 8" → mức 1–10, lưu NVS + server, áp dụng
  mọi tiếng phát (trả lời, bài hát, bíp, nhắc việc) với nén mềm
  chống vỡ tiếng, robot xác nhận mức mới.
- **CHANGELOG:** file này, từ nay mỗi bản một mục.
- **Hướng dẫn đồ họa:** `HUONG_DAN_MILU_TU_DAU_DEN_CUOI.html` trong gói.
- Kiểm chứng: test nâng cấp 23/23, test server 25/25, test bán hàng
  22/22; edge-tts thật ra WAV + cache; thời tiết/tin gọi thật;
  firmware PlatformIO SUCCESS (Flash 39,0%, RAM 18,1%).
  Chưa test trên bo thật + chưa có key Groq thật.

## 2026-12-20 — Server bán hàng 1.2.0 (firmware giữ 2.7.2)

- Trang bán hàng `/`, tài khoản khách, mã kích hoạt, gói cước
  Free 100 / Basic 1.000 / Pro 5.000 lượt/tháng, hết lượt robot đọc
  câu thoại báo hết hạn mức.
- Trang quản trị `/admin-ui`: khách/robot, mã kích hoạt, nâng gói,
  khóa robot, phát hành OTA qua web.
- PayPal Orders v2 (điền khóa mới thu tự động, chưa điền thì
  "liên hệ mua" + admin kích hoạt tay).
- Docker + Caddy HTTPS, README_DEPLOY.
- Kiểm chứng: test bán hàng 22/22 qua HTTP thật.

## 2026-12-19 — Firmware 2.7.2

- **Sửa lỗi GDMA** "user context not in internal RAM": mở I2S micro +
  loa ngay đầu boot trước Wi-Fi/LittleFS/OTA khi heap trong còn sạch,
  giữ phiên persistent, mỗi kênh chỉ thử `begin()` 1 lần/boot
  (thử lại rò kênh), log `[HEAP]`, `[MIC]/[LOA] I2S san sang`.
- Richard dặn: "Lần sau làm xong test đánh giá trước".

## 2026-12-19 — Firmware 2.7.1

- Thử sửa hết kênh I2S bằng phiên persistent + chờ 5 giây khi lỗi.
  Vẫn lỗi GDMA trên bo thật (mở I2S sau Wi-Fi, heap phân mảnh) →
  thay bằng 2.7.2.

## 2026-12-19 — Firmware 2.7.0 / Server gọi tên

- Gọi tên **"Milu"** không cần bấm: VAD nghe liên tục, server AI
  kiểm tra tên + cửa sổ hội thoại 5 phút (`WAKE_WINDOW_MINUTES`),
  không gọi tên thì 204 im lặng, không tốn TTS/giới hạn lượt.
- **Lỗi:** mở/đóng I2S liên tục rò hết 2 bộ điều khiển I2S
  ("no available channel found", spam Serial) → sửa ở 2.7.1/2.7.2.

## 2026-12-19 — Firmware 2.6.0

- Hạ biên độ bài hát/bíp 22000 → 12000 (22000 vỡ tiếng loa nhỏ,
  6000 quá bé).

## 2026-12-19 — Firmware 2.5.0

- OTA tải theo luồng ghi flash + SHA-256 tăng dần, **không cần
  PSRAM** (bản cũ tải vào PSRAM, PSRAM tắt là bỏ qua cập nhật).

## 2026-12-19 — Firmware 2.4.0

- Tăng âm lượng bíp/bài hát 6000 → 22000 (quá to, vỡ tiếng → 2.6.0).

## 2026-12-19 — Firmware 2.3.0 / Server model mới

- Sửa rè tiếng phát: gom dữ liệu mạng thành cụm chẵn byte mới ghi
  I2S (lệch mẫu gây rè).
- Bài hát test loa: bấm nhanh BOOT 2 lần (thang âm + Twinkle Twinkle).
- Server đổi model Gemini đã bị Google khai tử 12/2026:
  chat `gemini-3.5-flash-lite`, TTS `gemini-3.8-flash-lite-tts`
  (model cũ trả 404 cho tài khoản mới).
- Đăng ký robot không cần reset: admin đăng ký token cũ cho đúng
  mã robot thật (lỗi 401 do token gắn mã ngẫu nhiên).

## 2026-12-19 — Bo thật chạy trọn đường tiếng

- Loa bíp + micro mức 290–8773 đạt trên bo thật; server echo →
  Gemini AI trả lời thật, não học "sở thích = nghe hát".
- Robot `robot-xxxxxx`, server máy nhà 192.168.1.x:8766.

## 2026-12-18 — Firmware 2.2.0 / Server 1.1.0 / Não 1.1.0

- Kiến trúc module firmware + server, bộ não trung tâm tự học
  SQLite, offline câu thoại + hàng đợi 4 câu, OTA kiểm SHA-256,
  HTTPS tùy chọn, chống memory poisoning, `RIENG_TU.md`,
  mô phỏng ghép linh kiện 3D + điện thoại.
- Đẩy GitHub `amazuka244/MiloAiRobot` thư mục `robot_mini/`
  (commit `bfefe38`).
- Kiểm chứng: server 25/25, mô phỏng dây 8/8, PlatformIO SUCCESS.

## 2026-12-17 — Firmware 2.0.0 bán hàng đầu tiên

- Một server + một API key phục vụ mọi robot, token riêng từng
  robot (server chỉ lưu mã băm), giới hạn lượt/giờ.
- Cài đặt khách: AP `RobotMini-Setup`, trang 192.168.4.1 nhập
  Wi-Fi/server/token, giữ BOOT lúc bật nguồn xóa cấu hình.
- OTA qua server + ArduinoOTA; nạp USB lần đầu phải chọn
  Partition Scheme có OTA.
- Kiểm chứng: server 11/11, firmware biên dịch đạt.

## 2026-12-17 — Bo thật lần đầu

- Bo YD-ESP32-23 (ESP32-S3-N16R8): cổng USB-C dưới là COM (CH343,
  cần driver WCH), cổng trên USB-OTG. Arduino IDE: board
  **ESP32S3 Dev Module**, PSRAM **OPI PSRAM**, Flash 16MB,
  Partition có OTA, Serial 115200.
- Test: PSRAM 8192 KB, Flash 16 MB, Wi-Fi −50 dBm.

## 2026-12-14 → 15 — Khởi đầu dự án

- Chốt phương án A giống ảnh mẫu: ESP32-S3 N16R8 + INMP441 +
  MAX98357A + loa, Wi-Fi/voice/AI, chưa di chuyển để test rẻ nhất.
- Mua Shopee VN: bo 132.000₫, micro 31.200₫, ampli 26.520₫,
  loa N4 31.900₫. Bảng Excel linh kiện + hướng dẫn đấu dây.
- Sửa thiết kế: LED phải GPIO21 (không GPIO19 trùng USB D−),
  pin pouch dẹt thay 18650, 4G nếu làm thì ML307R/EC801E/NT26K.
