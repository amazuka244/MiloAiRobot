// ============================================================
// MODULE: talk_client — HỘI THOẠI VỚI SERVER
// Nhiệm vụ : Đóng gói ghi âm thành WAV, POST /talk kèm mã robot + token,
//            nhận WAV trả lời và phát qua audio_out.
// Giao thức: POST http://<host>:<port>/talk, header X-Device-Id,
//            X-Device-Token, body audio/wav. Đổi giao thức (vd HTTPS,
//            WebSocket) chỉ sửa module này, server sửa tương ứng.
// ============================================================
#pragma once
bool talkSendAndPlay(int samples);  // false = mat mang/server loi, can xep hang cho gui lai
