# Lịch sử xây dựng MILO — AI Friend Robot cho 2 bé

Bản ghi theo thời gian: đã làm gì, quyết định nào đã chốt, cái gì còn dở.
Repo: https://github.com/amazuka244/MiloAiRobot (public, owner `amazuka244`).
Thư mục làm việc: `~/workspace/milo_robot/MILO_AI_ROBOT/`.

## 04/12/2026 — Khởi đầu + G0/G1 + G2/G3

**21:13 — Đọc dự án gốc.** Richard gửi link chia sẻ ChatGPT "Xây dựng robot
dạy tiếng Anh" (4 lượt). Thiết kế gốc: MILO – My Intelligent Learning
Buddy, robot bạn AI dạy tiếng Anh cho 2 bé, hybrid (phần mềm trước, robot
thật sau), ngân sách phần cứng 3–5 triệu, chạy Windows 10/11, màn hình PC,
micro headset, webcam.

**21:20 — File V1 G0/G1 Camera Vision.** Richard gửi trực tiếp file ZIP
(28KB, 19 file): giao diện + Camera Vision thật (MediaPipe Face Detector
chạy trong trình duyệt, đếm 1–2 mặt, không lưu ảnh; chống spam chào:
xác nhận 3 frame, ổn định 1,4s mới chào, vắng 8s kết thúc lượt, cooldown
5 phút; chế độ mixed, ưu tiên khung giờ 19:00–19:30).

**21:27 — Quyết định cốt lõi 1 (thay thiết kế gốc).** Giao tiếp TỰ NHIÊN
NHƯ NGƯỜI THẬT, KHÔNG giáo án, KHÔNG tài liệu dạy học, không bài tập.
Sửa sai chỉ bằng cách nhắc lại câu đúng tự nhiên trong hội thoại.

**21:33 — Quyết định cốt lõi 2.** KHÔNG chỉ tiếng Anh: bé hỏi bất cứ điều
gì cũng được (chuyện hằng ngày, cảm xúc, động vật, vũ trụ...), MILO trả
lời như người bạn hiểu biết bằng ngôn ngữ bé đang dùng.

**Tối 04/12 — G2 Micro + G3 AI.** Richard chốt "Làm tiếp G2 + G3 ở đây
luôn". Xong trong đêm: micro (getUserMedia, thước đo âm lượng,
SpeechRecognition vi-VN/en-US, barge-in — trẻ nói chen thì MILO dừng
đọc ngay), server Python stdlib (`/api/status`, `/api/chat`,
`/api/realtime/session`), não dự phòng offline `milo_brain.py` khi chưa
có key. Đẩy lên GitHub lần đầu (`1044d91`, 25 file). Lưu ý: link share
ChatGPT là ảnh chụp, không tự cập nhật — muốn đọc thêm phải tạo link mới.

**22:38 — Giọng nói lần 1.** Giọng neural server (Edge Hoài My / OpenAI
nova) thay cho giọng rô-bốt của trình duyệt. Richard: "Ok dùng tạm đi".

## 04/12/2026 (đêm) — Mở rộng: chào theo giờ, nhõng nhẽo, Context Vision, não tự học, avatar 3D, đa nhà cung cấp, giao diện mới, đóng gói EXE

- **Chào theo ngữ cảnh giờ giấc** (vắng >2h chiều = "đi học về") +
  **cơ chế hỏi lại "nhõng nhẽo"** tối đa 2 lần (12s nhẹ nhàng → 15s dỗi
  mặt "sad"), hủy khi bé đáp hoặc bỏ đi.
- **Context Vision:** phân tích mặt liên tục (cử động nhiều / ngồi yên
  lâu / nhìn chỗ khác / gần / xa / 2 bé) → hỏi theo tình huống thật,
  cooldown 2,5 phút/câu, 5 phút/ngữ cảnh.
- **Toàn thân + xung quanh:** Pose Landmarker + Object Detector
  EfficientDet (sách/bóng/cốc/gấu bông/ba lô/chó/mèo...) chạy trong trình
  duyệt, lỗi thì vision mặt vẫn chạy.
- **Não tự học `backend/milo_memory.py`:** SQLite `data/milo_brain.db`
  (1 file duy nhất, đổi chỗ bằng `MILO_DATA_DIR`) — tự rút tên/tuổi/
  thích/ghét/thú cưng từ lời bé, xây hồ sơ tính cách, bơm vào System
  Prompt mọi lượt chat. Phụ huynh xem panel "Não của MILO" + xóa bằng
  `DELETE /api/memory/<child>`. Chỉ lưu chữ, không lưu âm thanh.
- **Avatar robot 3D** (`robot3d.js`, Three.js): đầu quay theo mặt bé
  (±31°), chớp mắt, miệng cử động khi nói, vẫy tay khi vui, cụp đầu khi
  dỗi, LED ăng-ten đổi màu, `window.MiloServo` để sau này nối servo thật.
- **Cài đặt API 5 nhà cung cấp** ngay trên giao diện: Meta Muse
  (`MODEL_API_KEY`), OpenAI (`OPENAI_API_KEY`), Gemini, Claude, endpoint
  tùy chỉnh. Key chỉ lưu server-side (`.env`), giao diện chỉ thấy 4 ký
  tự cuối. Tự động dò theo thứ tự meta > openai > gemini > anthropic >
  custom > offline.
- **Giao diện mới:** Be Vietnam Pro, topbar kính, bầu trời mây trôi,
  nút gradient, khung "hardware lab" tối cho robot 3D.
- **Đóng gói EXE:** `MILO.py`, `MILO.spec` (PyInstaller), `build_exe.bat`.
  Máy Linux không build được exe Windows thật — Richard chạy
  `build_exe.bat` trên máy nhà. Đã kiểm chứng bằng bản build Linux tương
  đương.

## 05/12/2026 — Nhật ký, OCR, nhận diện khuôn mặt, desktop pet, tắc kè, khách quen, 3D

**18:59 — Nhật ký + OCR** (`bcdf165`): nhật ký mỗi ngày theo từng bé
(Nghe / MILO nói / Học được / Nhìn thấy / Đọc chữ) + OCR đọc chữ trước
camera (Tesseract.js vie+eng) rồi đọc to bằng giọng neural. Sự cố đẩy
GitHub: file model khuôn mặt nhị phân (7,2MB) làm hỏng cơ chế snapshot
chỉ-chữ — đã gỡ khỏi git, `faceid.js` tự fallback sang CDN.

**20:18 — Đồng bộ file não lên Drive** (v1.8): Richard chọn "Đồng bộ lên
Drive ngay".

**20:58 — Desktop Pet + nhân vật tắc kè** (`ce78cf7`, 49 file): Richard
muốn trợ lý đứng góc màn hình hoặc tự đi lang thang ngoài trình duyệt →
`desktop/milo_desktop.py` (tkinter, chỉ Python chuẩn): luôn nổi, tự đi
lang thang, kéo thả được, bấm vào trò chuyện bằng đúng não MILO + giọng
neural, chuột phải mở giao diện đầy đủ / bật-tắt lang thang / thoát.
Cùng lúc Richard gửi ảnh tắc kè thám hiểm → tách nền trắng thành PNG
trong suốt, làm nhân vật mặc định trên web + desktop pet (nút 🦎/👦 đổi
về avatar CSS cũ).

**21:01 — Biểu cảm** (`4d4b4d0`): avatar CSS chớp mắt + vẫy tay khi vui;
ảnh tắc kè phản ứng theo trạng thái (nói = nhịp + sáng xanh, vui = nảy
+ sáng hồng, dỗi = xám + cụp, nghĩ = nghiêng, nghe = sáng); desktop pet
thêm nhịp nói, nhảy khi vui, cụp khi dỗi + dòng tâm trạng.

**21:04–21:17 — 3D tắc kè lần 1: dựng bằng khối → bị chê.** Richard:
"Cho thành 3D đi". Mô hình Three.js dựng bằng khối (thân cầu, kính,
ba lô, đuôi xoắn) → Richard chê "xấu hoắc ko ngửi được" → gỡ khỏi repo,
nhân vật chính về lại ảnh thật với hiệu ứng nghiêng 2.5D theo bé/chuột.

**21:15 — Khách quen, người hay đến nhà** (`d75a0f9`): mặt lạ trước
camera đủ lâu (~15s) thì MILO tự lưu chỉ dãy 128 số đặc trưng vào
`data/visitors.json` (không lưu ảnh), ban đầu là "Người không tên"; khi
có ai gọi tên ("Chào cô Lan!", "Bác Hùng ơi!") thì MILO trích tên từ câu
nói (test 20/20) và gắn vào đúng khuôn mặt; lần sau đến chào bằng tên.
Panel "Người hay đến nhà" có nút Đặt tên / Xóa.

**21:34 — 3D tắc kè lần 2: quét ảnh thật** (`85a700b`): Richard "Quét
ảnh ra 3D đi". Đường đi thành công: Stable Fast 3D qua trình duyệt
(không cần đăng nhập) → `milo-chameleon.glb` (1,1MB, 1 mesh, vân da
thật). Các đường hỏng: Hunyuan3D-2 lỗi server (`texgen_worker is not
defined`), Hunyuan3D-2.1 timeout, Stable Fast 3D qua API hết hạn mức
ZeroGPU ẩn danh. Giới hạn: chỉ 1 ảnh đầu vào nên mặt trước giống nhất,
sau/hông là AI đoán; không có rig nên biểu cảm bằng chuyển động toàn thân.

**21:39–22:05 — Mã Blender + kiểm chứng bản quét.** Richard gửi mã
Blender `tao_tac_ke_3d_blender.py` → cài Blender 4.0.2 trên máy Muse,
chạy OK, dựng `.blend` (4,8MB) + `.fbx` (3,3MB), render EEVEE ra ảnh.
Kết quả kiểu đồ chơi vinyl dễ thương nhưng Richard chê "Bó tay xấu
hoắc" (kính đội cao như 2 cái vòng, ba lô bị che, tay ngắn) → không dùng.
Trang thử "Không gian chưa xem dc": nguyên nhân là mã khởi động bỏ cuộc
sau 12s chờ thư viện 3D tải về — đã sửa (chờ đến khi tải xong, hiện ảnh
+ % tiến độ, GLB đứt tự thử lại 3 lần). Render thẳng bản quét GLB bằng
Blender: mặt trước nhận ra ngay là tắc kè đó, nhưng góc 3/4 méo rõ (mõm
nhô nhọn như mỏ chim, mắt lệch) vì chỉ quét từ 1 ảnh.

**22:40–22:54 — Quét lại đa góc (thất bại vì máy chủ miễn phí).**
Richard gửi bảng nhân vật (4 góc + 4 biểu cảm + wireframe T-pose) →
cắt 4 góc thành `multiview/{front,threequarter,side,back}.png`.
(1) Hunyuan3D-2.1: không có chế độ đa góc, tạo 2 lần đều lỗi "Error".
(2) Hunyuan3D-2mv (đúng chế độ đa góc): tạo mesh thành công từ đủ 4 ảnh,
nhưng bước Export → Transform lỗi 2 lần, không ra file; không gian này
còn tắt tạo texture nên mesh chỉ xám trơn. Nguyên nhân chung: GPU miễn
phí ZeroGPU của Hugging Face chập chờn. Richard chọn tự mở web xuất file
— đã gửi link + 4 ảnh cắt sẵn + hướng dẫn.

## 06/12/2026 — File GLB thủ công + giọng nói sửa thật

**07:47 — File GLB do Richard gửi** (`chameleon_explorer.glb`, 1,5MB):
không phải bản quét mà là mô hình dựng thủ công có màu sẵn, generator
`claude-procedural`, 60 mesh đặt tên riêng, 11 vật liệu màu, không
texture. Máy chủ qua đêm reset nên Blender cài bằng apt đã mất — cài lại
4.0.2 rồi render 4 góc: mạch lạc cả 4 phía, dễ thương kiểu đồ chơi
(mắt to có điểm sáng, bụng trắng, thắt lưng có túi + la bàn, tay 3 ngón,
đuôi xoắn), nhưng kính lơ lửng như vòng hào quang, mặt trơn không có mõm
rõ, ba lô hộp trơn màu kem nhạt. Đây là bản 3D tốt nhất từ trước đến nay
nhưng vẫn chưa đạt chất ảnh gốc — đang chờ Richard quyết có thay vào
MILO + trang thử hay sửa tiếp (kính, mõm).

**15:55–16:07 — Giọng nói, sửa thật** (`923533b`): Richard hỏi "Giọng
nói sao chưa sửa". Nguyên nhân thật: bản sửa giọng ngày 04/12 chỉ nằm
trong code, chưa bao giờ bật trên máy nhà — `run.bat` cũ không cài
`edge-tts`, tài liệu ghi "Không cần pip install", và khi thiếu thư viện
giao diện lặng lẽ dùng lại giọng rô-bốt. Đã sửa: `run.bat` tự cài
`edge-tts` một lần duy nhất; server thêm `_tts_status()` + trường `tts`
trong `GET /api/status`; giao diện thêm dòng "Giọng MILO" (Neural: Hoài
My / Giọng trình duyệt (rô-bốt) đỏ). Kiểm chứng tại Muse: `/api/status`
trả đúng `engine=edge`; nhưng `/api/tts` vẫn 503 vì mạng máy Muse chặn
máy chủ giọng Microsoft — không làm được file giọng mẫu tại Muse, trên
máy nhà mạng thường sẽ đọc được.

**16:14 — Vẫn giọng cũ + 2 file này.** Richard báo giọng vẫn thế. Nghi
ngờ lớn nhất: server cũ vẫn đang chạy trên cổng 8765 nên bản mới chưa
được nạp, hoặc `edge-tts` cài lỗi mà không ai biết. Đã thêm dòng `GIONG:`
in ngay trong cửa sổ đen khi khởi động server (Neural / ROBOT TRÌNH
DUYỆT + hướng dẫn sửa), và làm 2 file: `checklist.md` (gốc repo —
nghiệm thu Windows đầy đủ, giọng nói kiểm tra kỹ nhất, có 2 dòng bằng
chứng cần báo lại) và `docs/HISTORY.md` (file này).

**16:23 — "Đóng kiểu gì".** Richard hỏi cách tắt server cũ. Thật ra
`stop.bat` cũ KHÔNG tắt được gì — chỉ in dòng chữ bảo đóng cửa sổ
terminal. Đã viết lại `stop.bat` cho tắt thật: tìm tiến trình đang chiếm
cổng 8765 (netstat) rồi taskkill (`a8f9337`).

**16:25 — "Ấn run lần này ko chạy".** Lỗi nằm trong `run.bat` mới: trong
file .bat, `%errorlevel%` bên trong khối lệnh `(...)` chỉ được tính lúc
đọc khối, không cập nhật sau mỗi lệnh — nên câu kiểm tra sau `pip
install` luôn dùng giá trị cũ, in cảnh báo `[CANH BAO] Khong cai duoc
edge-tts` ngay cả khi cài thành công; thêm `pip install -q` giấu hết
tiến trình (nhìn như treo) và không có kiểm tra cổng (server cũ còn
chiếm 8765 thì server mới crash với traceback khó hiểu). Đã viết lại
`run.bat`: dùng toán tử `||` thay cho kiểm tra `%errorlevel%` trong
khối, bỏ `-q` để pip hiện tiến trình, thêm kiểm tra cổng 8765 (đang bị
chiếm thì báo rõ "chạy stop.bat trước" rồi dừng, không crash), in
`Python: ...` và mã lỗi khi server dừng để dễ chẩn đoán.

**20:04 — "Mở run ko chạy, phải mở run ở desktop mới chạy".** Nguyên
nhân thật là 2 cái gộp lại: (1) `run.bat` mới gặp cổng 8765 đang bị
server cũ chiếm thì in `[LOI]` rồi thoát luôn (đúng thiết kế nhưng nhìn
như "không chạy"); (2) file `run.bat` trên Desktop của Richard là bản
cũ (không có kiểm tra cổng, không tự cài giọng) nên chạy nó thì vẫn là
code cũ, giọng vẫn rô-bốt. Đã sửa: `run.bat` mới tự tắt server cũ đang
chiếm cổng 8765 rồi mới chạy bản mới (khỏi cần `stop.bat` trước nữa),
thêm dòng đầu `run.bat moi` để phân biệt bản cũ/mới. Dặn Richard xóa
file `run.bat` cũ trên Desktop, chỉ dùng `run.bat` trong thư mục dự án.

**20:09 — "Cho thêm cái ver vào để biết đã sửa hay chưa".** Thêm số
phiên bản `1.3.0` — một nguồn duy nhất là file `VERSION` ở gốc repo
(tăng số mỗi lần phát hành): hiện ở 4 chỗ — cửa sổ đen của `run.bat`
(`Phien ban: 1.3.0`), dòng khởi động của server (`MILO V1 - v1.3.0`),
trường `version` trong `GET /api/status`, và huy hiệu nhỏ `v1.3.0` cạnh
chữ MILO trên giao diện web. Nhìn số là biết ngay bản đang chạy đã có
bản sửa mình cần hay chưa, khỏi đoán bản cũ/mới.
**20:13 — "Ko thấy chọn giọng" (kèm ảnh chụp màn hình).** Đúng là không có
chỗ chọn — trước giờ giọng do server tự quyết (có edge-tts thì Hoài My,
có key OpenAI thì nova, không có gì thì giọng trình duyệt) nên không có
nút chọn nào cả. Đã thêm bộ chọn giọng **v1.3.1**: `GET /api/voices`
trả toàn bộ danh mục + giọng đang dùng, `POST /api/voice` lưu lựa chọn
vào `.env` và dùng ngay không cần khởi động lại server; giao diện có 2
ô chọn (giọng tiếng Việt: Hoài My/Nam Minh/Thu Hằng; giọng tiếng Anh:
Ana/Aria/Christopher) + 1 ô giọng OpenAI (chỉ hiện khi đã có key).
Nhãn giọng ở huy hiệu giờ hiện đúng tên giọng đang dùng. **Lưu ý từ
ảnh chụp:** màn hình của Richard vẫn hiện "Giọng trình duyệt (rô-bốt)"
nghĩa là edge-tts vẫn chưa được cài trên máy đó — khi edge chưa cài, 2 ô
chọn sẽ bị khóa và có dòng hướng dẫn: tắt server rồi mở lại `run.bat`
bản 1.3.1 trở lên để nó tự cài.
**20:35 — "Sao cứ phải run trong folder desktop mới mở đc".** run.bat
không cần Desktop — nó cần chạy trong thư mục dự án THẬT đã giải nén
đầy đủ, nơi có `backend\server.py` ngay bên cạnh. Mở run.bat trực tiếp
trong cửa sổ ZIP (chưa giải nén) thì Windows chỉ giải nén tạm mình
run.bat ra thư mục tạm, không có backend nên không chạy được — mà thư
mục Desktop là nơi Richard đã giải nén nên ở đó chạy được, ở chỗ khác
thì không. Sửa ở **v1.3.2**: (1) `run.bat` tự kiểm tra `backend\server.py`
ngay đầu, nếu không thấy thì báo rõ bằng tiếng Việt là đang chạy sai chỗ
và hướng dẫn cách đúng, thay vì lỗi Python khó hiểu; (2) thêm
`cai-dat.bat` chạy một lần: copy dự án vào `C:\MILO` (vị trí cố định)
và tạo biểu tượng "MILO" trên Desktop trỏ tới đó — từ đó chỉ cần bấm
đúp vào biểu tượng, khỏi cần nhớ thư mục. Khi cài lại, thư mục `data`
(trí nhớ của bé, bộ nhớ đệm giọng) không bị ghi đè.
**20:39 — "Chỗ chọn giọng ko có gì để chọn à".** Lỗi do Muse: khi thêm bộ
chọn giọng ở 1.3.1, đoạn sửa đã vô tình xóa mất dòng
`ai.loadStatus().then((s) => {` trong `frontend/js/voice-ui.js`, để lại
phần thân callback trơ trọi → lỗi cú pháp `Unexpected token '}'` ở dòng
230, cả module không chạy được nên `loadVoicePicker()` không bao giờ
chạy và 2 ô chọn trống trơn. (Bài học: lần kiểm tra 1.3.1 đã không bắt
được lỗi này vì lệnh kiểm tra `node --check` bị chuỗi `&&`/`||` nuốt mất
kết quả.) Sửa ở **v1.3.3**: khôi phục dòng `ai.loadStatus().then((s) =>
{`; kiểm tra lại toàn bộ `frontend/js/*.js` bằng `node --check` (tất cả
đều qua); thêm phòng ngừa trong `loadVoicePicker`: nếu server đang chạy
là bản cũ (không có `/api/voices`) thì 2 ô chọn tự hiện dòng lý do thay
vì trống. Kiểm chứng: `node --check` qua, `/api/voices` trả đủ danh mục
tiếng Việt.
**20:45 — "Vẫn giọng trình duyệt" (kèm ảnh chụp màn hình).** Bộ chọn giọng
đã hoạt động (trong ảnh đã thấy Hoài My/Ana trong ô chọn) nhưng giọng
vẫn là trình duyệt vì edge-tts vẫn chưa được cài trên máy đó — và đến
giờ vẫn chưa biết TẠI SAO pip không cài được, vì run.bat cũ cài xong
không kiểm tra lại, cứ im lặng chạy tiếp bằng giọng trình duyệt. Sửa ở
**v1.3.4**: (1) server ghi lại đúng lỗi import edge-tts
(`_tts_status.edge_import_error`) + Python đang dùng + trạng thái pip
(`GET /api/voices` trả thêm `tts` và `pip`); (2) giao diện hiện đúng lý
do ngay dưới ô chọn giọng, khỏi phải đoán từ cửa sổ đen; (3) `run.bat`
sau khi pip install sẽ kiểm tra lại ngay và in rõ `[OK] Da cai xong
giong neural.` hoặc `[LOI] Khong cai duoc edge-tts` kèm lời dặn chụp màn
hình gửi Muse. Chủ nhân chỉ cần chạy run.bat bản mới rồi đọc dòng lý do
dưới ô chọn giọng (hoặc dòng [OK]/[LOI] trong cửa sổ đen) là biết ngay
nguyên nhân thật.
**20:49 — "Chạy file stop rồi mà hình như server vẫn chạy tại ko xoá đc
thư mục để update".** `stop.bat` cũ chỉ tìm tiến trình qua cổng 8765,
nên có 2 kẽ hở: (1) desktop pet (`milo_desktop.py`) có thể tự khởi động
lại server sau khi bị tắt; (2) chính cửa sổ `stop.bat` đang mở (dừng ở
`pause`) cũng khóa thư mục vì thư mục đang là thư mục làm việc của nó —
Windows không cho xóa thư mục đang được một tiến trình dùng làm thư mục
làm việc. Sửa ở **v1.3.5**: `stop.bat` mới tắt server bằng 2 cách (cổng
8765 + tìm tiến trình Python/MILO.exe theo dòng lệnh chứa `server.py` /
`milo_desktop.py` / `MILO.exe`), kiểm tra lại cổng và báo `[OK] Server
MILO da tat han.` hoặc `[LOI]`, rồi rời khỏi thư mục dự án (`cd %TEMP%`)
trước khi dừng ở `pause` để chính nó không khóa thư mục nữa. `run.bat`
cũng tắt luôn desktop pet trước khi cài giọng, tránh pet khởi động lại
server cũ trong lúc pip đang cài. Cách cập nhật đúng: chạy `stop.bat`
bản mới → đóng cửa sổ của nó → xóa/giải nén đè thư mục (hoặc chạy
`cai-dat.bat` để cập nhật `C:\MILO`).
**20:55 — "Chạy file stop xong nó tắt luôn ko nhìn thấy gì mà cái
run_pet nó vẫn chạy sao ấy ko tắt đc".** Pet là cửa sổ riêng, `stop.bat`
cũ không tắt được nó, mà nó còn tự khởi động lại server sau khi bị tắt.
Đã gửi riêng file `tat-pet.bat` (tắt cả pet lẫn server bằng dòng lệnh,
rồi rời khỏi thư mục trước khi dừng) — từ 1.3.6 file này có sẵn trong
repo. Cách tắt pet không cần file: bấm chuột phải vào con tắc kè →
"Thoát" (pet đang lang thang nên bấm phải hơi khó).
**20:52–21:00 — "Sao tui bấm nó cứ bị đơ đơ ấy" + "Tải nhanh lên".**
Nguyên nhân (đã đo): trang chạy cùng lúc 2 vòng render WebGL 60fps
(`robot3d.js`, `chameleon3d.js`) kể cả khi khung đang ẩn; tải ngay khi
mở trang Three.js 1,2MB + MediaPipe 137KB + WASM; face-api và age
inference thay phiên nhau mỗi ~1,25s chặn main thread; server không
cache/nén nên mỗi lần mở tải lại 7,2MB weights + 1,1MB GLB. Sửa ở
**v1.3.6**: (1) 2 vòng render 3D chỉ chạy khi khung đang hiển thị (ẩn
thì kiểm tra lại mỗi 500ms); (2) Three.js/GLTFLoader và MediaPipe tải
lười bằng import động — chỉ tải khi nhân vật 3D đang hiện / khi bấm Bật
camera (chameleon 3D có MutationObserver tự khởi động khi đổi nhân vật);
(3) server thêm `Cache-Control: public, max-age=86400` cho file tĩnh
(`/models/`, `/js/`, `*.glb`, `*.png`, `*.css`) và gzip cho `.js`/`.css`/
`.json` (không cache API, không cache 404). Kiểm chứng tại Muse: `node
--check` qua cả 3 file JS, server thật trả gzip 9217→3432 byte và giải
nén đúng, GLB có Cache-Control, 404/API không bị cache. Chưa kiểm chứng
trong trình duyệt thật trên Windows (3D vẫn hiện, camera vẫn bật) —
Richard mở bản mới xác nhận giúp.

## Còn dở / chưa kiểm chứng trên máy thật

- Giọng neural trên máy nhà (xem `checklist.md` mục 1).
- Toàn bộ tính năng trên Windows thật của Richard: webcam, micro/STT,
  TTS, đăng ký/nhận diện mặt, khách quen, desktop pet, build EXE.
- API key thật (Meta/OpenAI/Gemini/...) chưa có → chưa thử hội thoại AI
  thật, chỉ mới não dự phòng offline.
- Webcam hãng/model chưa biết → adapter xoay (pan/tilt) chưa viết được.
- Tên/tuổi thật của 2 bé chưa có → hồ sơ Bé 1/Bé 2 vẫn chung chung.
- Giai đoạn sau chưa làm: G6 học thích ứng sâu, G7 kể chuyện sâu, G8
  lịch/lặp tự động, G9 kiểm thử đầy đủ, V2 robot vật lý.
- Repo đang PUBLIC — dữ liệu thật của trẻ tuyệt đối chỉ giữ local,
  không đẩy lên GitHub.
**21:04 — "Tải luôn file giọng vào dự án luôn đc ko".** Được: đã tải edge-tts
7.4.2 + 12 thư viện phụ thuộc (aiohttp, yarl, multidict, frozenlist,
propcache, certifi, attrs...) bản Windows Python 3.14 (13 wheel, 1,2MB)
và giải nén vào `vendor/` (3,7MB) trong dự án. `backend/server.py` tự
thêm `vendor/` vào đường tìm module khi khởi động; `run.bat` cũng thêm
vào PYTHONPATH nên bước kiểm tra giọng thấy ngay, khỏi cần pip cài nữa
(pip chỉ còn là dự phòng khi thiếu vendor). `vendor/` cho vào
`.gitignore` (file .pyd nhị phân không đẩy được qua snapshot GitHub, như
PNG/GLB) nên chỉ có trong ZIP, code tự rơi về pip khi thiếu vendor.
Kiểm chứng tại Muse: `import edge_tts` OK 7.4.2, server báo
`edge_installed: True`, nhãn "Neural: Hoài My (Edge)" — cả khi có và
không có PYTHONPATH. Ảnh chụp của Richard xác nhận máy nhà là Python
3.14 + pip 26.3 nên wheel tải đúng bản cp314-win_amd64.
**21:07 — "Nhận diện ảnh đc thì phải lưu vào và có chỗ mở ra xem lịch sử".**
Đã làm mục **Lịch sử nhận diện** (panel mới "Ảnh MILO đã nhận diện"):
mỗi lần MILO đọc được chữ trong ảnh (sách/thẻ chữ/bài tập) thì ảnh (thu
nhỏ tối đa 800px, JPEG) + chữ đều lưu vào `data/recognitions/` trên máy
nhà, xem lại theo ngày (Hôm qua / Hôm nay / Ngày sau), bấm ảnh để xem
to. Sự kiện camera "Nhìn thấy" cũng vào lịch sử (chỉ chữ, không chụp
ảnh vì nó xảy ra liên tục). API mới: `POST /api/recognitions`,
`GET /api/recognitions/<child>?date=`, `GET /api/recognition-image/<tên>`
(chặn đường dẫn lạ, chỉ nhận tên file đúng mẫu). Ảnh chỉ ở máy nhà,
không gửi đi đâu, không lên GitHub (data/ đã gitignore); nhật ký ngày
vẫn ghi đủ như cũ. Kiểm chứng thật: lưu → đọc lại → tải ảnh về đúng
70 byte PNG, chặn `../` trả 400. Lỗi bắt được khi test: server thiếu
`import time` (làm POST recognitions lỗi 500) — đã sửa.
**21:32 — "Set mặc định giọng đi bỏ giọng trình duyệt đi" + ảnh chụp lịch sử
nhận diện trống.** Hai việc một bản **v1.3.9**: (1) **Bỏ hẳn giọng trình
duyệt:** `tts.js` không còn `speechSynthesis` nữa — không có giọng neural
thì MILO im lặng + hiện thông báo (badge "Chưa có giọng neural" màu đỏ,
toast, dòng `GIONG: CHUA CO GIONG NEURAL` trong cửa sổ đen), không bao
giờ nói giọng rô-bốt; các chỗ nói dự phòng trong `app.js`/`voice-ui.js`
cũng bỏ; `server.py` đổi engine `browser-fallback` → `none`. Giọng mặc
định vẫn Hoài My (vi) / Ana (en). (2) **Lịch sử nhận diện trống dù đã
nhận ra người:** nguyên nhân — khuôn mặt đã đăng ký (bé, người nhà) được
`faceid.js` nhận ra và chào nhưng KHÔNG ghi lại đâu cả (chỉ khách lạ
qua `visitors.js` mới ghi nhật ký). Sửa: `setIdentity` ghi một dòng
"Nhận ra <tên> qua camera" vào lịch sử mỗi lần đổi người (tracker chỉ
báo khi đổi, không spam từng khung hình); khách quen chưa có tên cũng
ghi một dòng mỗi lần đến. Kiểm chứng tại Muse: bản không vendor báo
`engine=none` + `GIONG: CHUA CO GIONG NEURAL` + `/api/tts` 503; bản có
vendor vẫn `Neural: Hoài My (Edge)`; ghi "Nhận ra Bin qua camera" rồi
đọc lại lịch sử thấy đủ.
**21:38 — "Phần nhận diện giọng vẫn ko chính xác trẻ nói nhưng ko thấy
nhận diện".** Nguyên nhân: `rec.onerror` trong `voice.js` chỉ xử lý
'not-allowed', mọi lỗi khác (no-speech, network, audio-capture,
service-not-allowed...) đều bị nuốt im lặng, rồi `onend` khởi động lại
ngay nên nó quay vòng lỗi -> khởi động lại mãi mà trang không hiện gì.
Sửa ở **v1.3.10**: mỗi lỗi nhận dạng đều hiện rõ lý do bằng tiếng Việt
ở dòng Micro + dòng chữ dưới micro (no-speech: nói to/gần micro hơn;
network: cần mạng; audio-capture: không thấy micro; service-not-allowed:
mở qua Chrome/Edge ở 127.0.0.1:8765; language-not-supported: đổi ngôn
ngữ); lỗi nặng (mạng/micro/dịch vụ) khởi động lại sau 3s thay vì ngay
để khỏi quay vòng; không khởi động được cũng báo rõ. Kiểm chứng tại
Muse bằng test mô phỏng SpeechRecognition: lỗi network hiện đúng câu +
chỉ khởi động 1 lần trong 60ms (backoff chạy), no-speech hiện câu gợi ý
+ khởi động lại ngay. Nhận dạng thật trên Chrome Windows vẫn cần Richard
xác nhận (xem cột Mức âm thanh có nhảy khi bé nói không + dòng Micro
hiện gì).
**21:51 — "Chỗ đag nghe nghe thấy gì phải lưu vào log" + "Nhận diện ảnh
rồi chưa thấy lưu" + ảnh chụp phải vào Downloads mở run_pet.bat.** Ba
việc một bản **v1.3.11**: (1) **Nghe được gì cũng lưu:** câu cuối của bé
đã lưu vào nhật ký qua /api/chat từ trước, nhưng chữ đang nghe dở
(interim) mà không thành câu hoàn chỉnh thì mất hẳn. Nay interim đứng
yên 2 giây mà chưa có câu hoàn chỉnh sẽ tự lưu vào nhật ký dạng "Nghe"
(câu hoàn chỉnh đến trước thì chặn, không ghi trùng). (2) **OCR nhận
được mà không thấy lưu:** nguyên nhân chính — `ocr.js` chỉ gửi
`/api/recognitions` và nuốt mọi lỗi im lặng (kể cả 404 khi server đang
chạy bản cũ chưa có endpoint này), nên chữ nhận được mất hẳn mà trang
vẫn hiện "Đọc xong!". Nay kiểm tra kết quả lưu: thành công thì báo "Đã
lưu vào Lịch sử nhận diện"; thất bại thì tự lưu dự phòng vào nhật ký
(dạng "Đọc chữ") và báo rõ server đang chạy bản cũ. (3) **Vẫn phải vào
Downloads mở run_pet.bat:** `cai-dat.bat` trước đây báo "Cài xong!"
kể cả khi copy/tạo biểu tượng thất bại, và chỉ tạo 1 biểu tượng (giao
diện web). Nay kiểm tra thật từng bước (copy xong chưa, biểu tượng có
chưa) mới báo xong, và tạo 2 biểu tượng: "MILO" (giao diện web) +
"MILO Pet" (chú tắc kè). Chạy `cai-dat.bat` một lần trong thư mục dự án
rồi từ đó chỉ bấm đúp 2 biểu tượng trên Desktop, khỏi vào Downloads nữa.
**21:55 — "Phần nhận diện mặt ko thấy có data và ko thấy lịch sử".**
Nguyên nhân chính: **chưa có khuôn mặt nào được lưu** — nhận diện chỉ
khớp được với hồ sơ đã chụp mẫu; chưa chụp mẫu thì không có gì để nhận
ra, không có gì để ghi lịch sử, và panel cũng không nói rõ điều đó
(chưa phân biệt được "chưa có hồ sơ" với "không tải được hồ sơ").
Sửa ở **v1.3.12**: (1) panel Hồ sơ khuôn mặt nay nói rõ từng trường
hợp — chưa tải được (server chưa chạy/bản cũ) hay chưa có hồ sơ nào
(kèm hướng dẫn: nhập tên rồi bấm Chụp mẫu); (2) khi MILO nhận ra một
người, lệnh lưu lịch sử nay kiểm tra kết quả thật như OCR ở 1.3.11 —
lưu lỗi thì báo rõ trong panel thay vì mất im lặng; (3) **lỗi ngày
giờ:** lịch sử + nhật ký hỏi server bằng ngày UTC (`toISOString`)
trong khi server lưu theo ngày giờ máy (giờ VN) — nên 0h–7h sáng mỗi
ngày panel hỏi nhầm sang ngày hôm trước và hiện trống dù có dữ liệu;
nay cả hai panel đều dùng ngày giờ địa phương. Kiểm chứng tại Muse:
cú pháp 3 file JS OK; test ngày 02:00 giờ VN cho ra ngày địa phương
07/12 thay vì ngày UTC 06/12 như trước.
**22:05 — "Lần đầu nhận nếu chưa có trong data thì lưu khách" + "Sau
luu tên thì update".** Luồng khách đã có từ trước nhưng có 2 lỗ hổng:
(1) Lần đầu thấy người lạ, MILO lưu họ làm khách ("Người không tên")
một cách im lặng — không báo gì, không ghi lịch sử, nên nhìn vào
không thấy đã lưu. Nay lưu xong báo rõ trong panel khách + ghi một
dòng vào Lịch sử nhận diện ("MILO vừa lưu một người hay đến nhà (chưa
biết tên)"); lưu lỗi cũng báo rõ lý do thay vì im lặng. (2) Đặt tên
trong panel trước đây bấm là gửi đi mù — không kiểm tra kết quả, không
ghi nhật ký/lịch sử. Nay kiểm tra kết quả thật: lưu được thì panel cập
nhật tên ngay + ghi lịch sử + nhật ký; lưu lỗi thì báo rõ. Đặt tên bằng
giọng nói (gọi tên trước camera) cũng ghi thêm vào lịch sử, không chỉ
nhật ký. Kiểm chứng tại Muse: cú pháp JS OK; chạy server thật test
luồng khách đầu-cuối: tạo khách mới -> đặt tên "Lan" -> danh sách hiện
Lan -> sighting khớp đúng mặt (distance 0.0); lịch sử nhận diện ghi/đọc
OK.

**19:15 07/12 — "Xây dựng câu hỏi dựa vào ngữ cảnh đi" (v1.3.14).** Trước đây não dự phòng chỉ có câu mẫu cố định theo từ khóa (đá bóng -> "Did you score a goal?" lần nào cũng vậy), bỏ qua cả lịch sử chat dù server đã gửi, và không biết camera đang thấy gì. Nay câu hỏi được XÂY từ ngữ cảnh thật theo thứ tự ưu tiên: (1) camera đang thấy gì (sách/bóng/gấu bông/ba lô/đang nhảy/ngồi yên... — frontend gửi kèm mỗi lượt /api/chat qua window.MiloVisualContext); (2) câu bé vừa nói — chủ đề + chi tiết bé tự nói (ở trường/với bạn An/hôm nay); (3) lịch sử — nối mạch chuyện cũ, xoay vòng kiểu hỏi (kể thêm/tại sao/chọn cái nào/tưởng tượng) và không hỏi lại câu vừa hỏi; (4) trí nhớ — gợi lại điều bé từng thích ("Hôm trước bạn bảo thích football..."); (5) giờ giấc (sáng/trưa/chiều/tối). Vẫn offline hoàn toàn, vẫn ngắn 1-3 câu, hỏi bằng đúng ngôn ngữ bé đang dùng (tiếng Anh -> hỏi tiếng Anh). Server cũng chèn giờ + ngữ cảnh camera vào tin nhắn gửi AI thật (Meta/OpenAI/Gemini/Claude) để khi có key thì AI cũng hỏi theo ngữ cảnh. Kiểm chứng tại Muse: test đơn vị 6 trường hợp (chủ đề+chi tiết, hỏi khác nhau lần 2, ngữ cảnh sách, gợi nhớ, tiếng Anh, không ngữ cảnh) đều qua; chạy server thật gọi /api/chat kèm visual trả đúng câu hỏi về quả bóng/quyển sách; node --check qua 3 file JS.
**19:15–19:20 — "Xây dựng câu hỏi dựa vào ngữ cảnh đi" + "nhận diện
người vẫn chưa đc chuẩn mấy hãy kiểm tra nâng cấp".** Hai việc một bản
**v1.3.14**:
(1) **Câu hỏi theo ngữ cảnh** (một job nền của Muse đã dựng phần lớn
trong lúc hội thoại tạm dừng — backend `build_contextual_question` +
đấu nối server/frontend; Muse rà soát, bỏ bản nháp trùng lặp đơn
giản hơn của mình, bổ sung câu hỏi về thú cưng, và test lại toàn bộ):
câu hỏi tiếp theo của MILO được DỰNG từ ngữ cảnh thật theo thứ tự —
camera đang thấy gì (sách/bóng/gấu/chó... qua `visual` gửi kèm mỗi
lượt chat) -> bé vừa nói gì (chủ đề + chi tiết ở đâu/khi nào/với ai
trích từ chính câu của bé) -> lịch sử hội thoại (không hỏi lại câu đã
hỏi) -> trí nhớ về bé (thích gì, thú cưng) -> giờ trong ngày. Áp dụng
cả cho não offline lẫn AI thật (server chèn dòng [context: ...] vào
prompt). Test tại Muse: 8 ca đạt (ưu tiên camera, trích chi tiết,
trí nhớ, thú cưng, chống lặp, tích hợp reply(), fallback, giờ giấc).
(2) **Nâng cấp nhận diện người:** trước đây mỗi hồ sơ chỉ lưu MỘT
descriptor trung bình của 5 mẫu — trung bình hoá làm mờ ranh giới giữa
hai người (nhất là hai bé giống nhau). Nay: mỗi hồ sơ giữ TỐI ĐA 12
MẪU RIÊNG, khớp theo mẫu gần nhất; thêm **luật khoảng cách an toàn**
— người thứ hai gần gần bằng người gần nhất (chênh < 0,05) thì MILO
nói "không chắc" thay vì chào nhầm tên; chụp mẫu lại cùng tên là THÊM
mẫu (ngày/ánh sáng mới) chứ không thay thế; chụp mẫu có cổng chất
lượng (điểm tin cậy >= 0,75, mặt đủ to, giãn cách mẫu 1,2s cho đa dạng
góc mặt); detector tăng inputSize 320 -> 416; khách quen tự tinh
chỉnh descriptor sau mỗi lần gặp khớp (trộn 70/30). Hồ sơ cũ (1
descriptor) vẫn dùng bình thường. Test tại Muse: 4 ca logic khớp mặt
(đa mẫu, luật an toàn, tương thích hồ sơ cũ, người lạ) + test server
thật (gộp mẫu 2 -> 3 giữ nguyên ngày tạo, khách tự tinh chỉnh về đúng
0,09 như tính toán).
**19:24 — "Nhận diện người phải nâng cấp chính xác hơn kiểu faceid
ấy".** **v1.3.15 — nhận diện theo đúng CÁCH Face ID làm việc** (Face ID
thật còn có camera chiều sâu 3D phần cứng mà webcam thường không có —
đã nói rõ với Richard; bản này nâng toàn bộ phần mềm quanh model):
(1) **Chụp mẫu có hướng dẫn 5 góc mặt** — MILO nhắc từng góc (thẳng,
nghiêng trái, nghiêng phải, ngước lên, cúi xuống), mỗi góc 2 mẫu rõ
nét = 10 mẫu/hồ sơ, thay cho 5 mẫu gần như trùng nhau trước đây; tư
thế đầu ước lượng từ 68 điểm mốc (`estimatePose`).
(2) **Khớp theo loạt 3 khung hình** — mỗi lượt nhận diện đọc mặt 3 lần
trong ~0,5s, chỉ giữ khung rõ + gần chính diện (điểm >= 0,7, lệch mặt
<= 0,5), khớp bằng descriptor TRUNG VỊ: một khung mờ/nghiêng không
còn lật kết quả.
(3) **Tự học thích ứng kiểu Face ID** — nhận ra THẬT chắc (khoảng
cách <= 0,45, thắng người thứ hai >= 0,12) và diện mạo này chưa có
trong hồ sơ (khác mọi mẫu >= 0,15) thì MILO lặng lẽ thêm mẫu mới, tối
đa 1 lần/10 phút/người: đổi kiểu tóc, đeo kính, bé lớn dần đều được
hấp thụ thay vì làm hỏng nhận diện. Server giữ cửa sổ trượt 12 mẫu:
2 mẫu gốc + 10 mẫu mới nhất.
Test tại Muse: logic lõi 7 ca (trung vị loại khung nhiễu, ước lượng
tư thế 4 hướng, matchDetail) + server thật (cửa sổ trượt giữ đúng
[0.00, 0.01, ..., 0.54] như thiết kế).
