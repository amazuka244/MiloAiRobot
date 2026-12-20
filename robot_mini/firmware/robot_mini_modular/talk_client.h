// ============================================================
// MODULE: talk_client — HỘI THOẠI VỚI SERVER
// Nhiệm vụ : Gửi tiếng lên server, nhận WAV trả lời và phát qua loa.
// Kiến trúc bất đồng bộ (2.9.0, theo hướng Richard gửi):
//   - Vòng lặp chính giữ micro + nút BOOT (VAD chốt câu 0,45s,
//     không chờ timeout dài), không bị khóa bởi mạng/loa.
//   - Task gửi riêng (core 0) + queue: trong lúc ghi, từng đoạn
//     PCM 0,5s được POST /talk/chunk song song; dứt tiếng gọi
//     /talk/finish. Lỗi chunk (server cũ/mạng) thì lui /talk trọn
//     câu như trước. Hủy tác vụ cũ bằng số thế hệ (generation):
//     đoạn/câu của lượt cũ bị bỏ, không lẫn sang lượt mới.
//   - Task phát riêng + queue câu: giữ I2S loa, phát từng câu TTS
//     ngay khi có audio đầu tiên; vòng lặp chính tải câu sau trong
//     lúc câu trước đang phát (Streaming TTS chồng chéo).
//   - Ngắt lời: đang phát mà bấm BOOT (>=60ms) thì dừng phát, bỏ
//     hàng câu còn lại, POST /talk/cancel hủy phiên + hàng TTS
//     phía server. Giọng nói ngắt lời tắt mặc định (chưa có AEC,
//     xem FEATURE_VOICE_BARGE_IN trong robot_config.h).
// Giao thức: POST /talk | /talk/chunk | /talk/finish | /talk/cancel,
//            GET /talk/next — header X-Device-Id + X-Device-Token.
// ============================================================
#pragma once
// Tra: 1 = da phat tra loi; 0 = server im lang (204, khong goi ten);
// -1 = mat mang/server loi (can xep hang cho gui lai neu bam nut);
// 2 = bi ngat loi bang nut BOOT (nguoi dung muon noi tiep/dung lai).
int talkSendAndPlay(int samples, bool wakeCheck = false);
// 2.9.0 gui theo doan: goi talkStreamBegin TRUOC khi ghi (callback
// day doan 0,5s vao queue gui), ghi xong goi talkStreamFinish.
// Finish tra nhu talkSendAndPlay, them -2 = gui doan loi, hay lui
// talkSendAndPlay tron cau tu bo dem con giu tren bo.
void talkStreamBegin(bool wakeCheck);
int talkStreamFinish(int samples, bool wakeCheck);
void talkStreamAbort();  // huy phien dang ghi (nhieu/nut BOOT chen)
void talkCancelServerAsync();  // POST /talk/cancel qua queue gui
// Tai WAV tu server (GET kem ma robot + token) va phat loa.
// Tra 1 = da phat; 0 = server 204 (khong co gi); -1 = loi;
// 2 = bi ngat loi (chi khi bargeIn=true).
int serverWavFetchAndPlay(const char* path, bool bargeIn = false);
// Hoi server co nhac viec toi gio khong, co thi doc to.
int reminderPollAndPlay();
bool talkRobotSleeping();  // server bao dang ngu (X-Sleeping)
bool talkDeepSleepPending();  // vua chao ngu xong, san sang ngu sau
