# Server Robot mini (dạng module)

Chạy: `python run.py` (chỉ thư viện chuẩn Python). Cấu hình `.env` xem
`.env.example`. Kiến trúc + bộ não tự học + API admin: xem
`../KIEN_TRUC_MODULE.md`. Test: `python tests/test_server.py`.
Docker: `docker build -t robot-mini-server .` rồi chạy với volume chứa
`devices.json`, `brain.db`, `firmware.bin`, `firmware_version.txt`.
Chạy trong mạng nhà không cần internet vẫn có echo + trí nhớ; AI Gemini
cần mạng + `GEMINI_API_KEY`.
