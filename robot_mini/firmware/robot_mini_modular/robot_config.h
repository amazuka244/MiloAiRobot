// ============================================================
// MODULE: robot_config — CẤU HÌNH TRUNG TÂM (chân nối + hằng số)
// Nhiệm vụ : Nơi DUY NHẤT khai báo chân GPIO và hằng số toàn robot.
//            Đổi chân nối phần cứng chỉ sửa file này, không đụng module khác.
// Chân nối : xem từng dòng bên dưới (đã chốt với phần cứng thật, đừng đổi tùy tiện).
// Nâng cấp : Thêm phần cứng mới -> khai báo chân ở đây rồi viết module riêng.
// ============================================================
#pragma once

#define FIRMWARE_VERSION "2.9.7"   // tăng số này mỗi lần ra bản mới

// --- Micro INMP441 (cấp 3.3V, tuyệt đối không 5V) ---
#define PIN_MIC_WS   4    // WS  -> GPIO4
#define PIN_MIC_SCK  5    // SCK -> GPIO5
#define PIN_MIC_SD   6    // SD  -> GPIO6   (VDD->3V3, GND->GND, L/R->GND)

// --- Ampli MAX98357A (VIN->5Vin, SD->3V3, GAIN để trống, loa SPK+/SPK-) ---
#define PIN_AMP_DIN  7    // DIN  -> GPIO7
#define PIN_AMP_BCLK 15   // BCLK -> GPIO15
#define PIN_AMP_LRC  16   // LRC  -> GPIO16

// --- Nút nói: nút BOOT sẵn trên bo ---
#define PIN_TALK_BTN 0

// --- Mắt LED (chưa lắp vẫn chạy, module led_eye tự quản) ---
#define PIN_LED_LEFT  18  // LED trái  + điện trở 220 ohm
#define PIN_LED_RIGHT 21  // LED phải  + 220 ohm (KHÔNG dùng GPIO19, trùng USB)

// --- Motor DRV8833 (để sẵn giao diện, chưa bật) ---
#define PIN_MOTOR_AIN1 12
#define PIN_MOTOR_AIN2 13
#define PIN_MOTOR_BIN1 14
#define PIN_MOTOR_BIN2 17

// --- Âm thanh ---
#define SAMPLE_RATE 16000
#define MAX_SECONDS 15

// --- HTTPS tới server (rà soát bảo mật 18/12/2026) ---
// 0 = HTTP thường, CHỈ dùng test trong mạng nhà (token đi trần trên LAN).
// 1 = HTTPS: BẮT BUỘC khi bán/ra internet. Dán chứng chỉ gốc (root CA)
// của tên miền server vào SERVER_ROOT_CA bên dưới; để trống thì robot
// bỏ kiểm chứng chỉ (setInsecure) — chỉ để test, KHÔNG bán như vậy.
#define FEATURE_HTTPS 0
static const char* SERVER_ROOT_CA = "";  // vd "-----BEGIN CERTIFICATE-----\n..."

// --- Hàng đợi ghi âm khi mất mạng (PSRAM 8MB: 4 câu x 15s ~ 1,9MB) ---
#define OFFLINE_QUEUE_MAX 4

// --- Bật/tắt tính năng cắm thêm (1 = bật, 0 = tắt hẳn) ---
#define FEATURE_LED_EYE 1
// --- Goi ten "Milu" (nghe lien tuc, khong can bam nut) ---
// Bo nghe tieng noi (VAD nang luong) -> gui cau len server kem
// X-Wake-Mode: check -> server nghe xem co goi ten khong / dang trong
// cua so hoi thoai 5 phut khong -> tra loi hoac im lang (204).
// LUU Y: moi cau noi gan robot ton 1 luot AI kiem tra ten tren server.
#define FEATURE_WAKE_LISTEN 1
#define WAKE_VAD_THRESHOLD 350    // nguong RMS toi thieu giong noi gan (2.9.2: 450 -> 350)
#define WAKE_FLOOR_MAX     900    // tran nen on: TV keo nen len cao thi nguong van <= ~1300
#define WAKE_START_MULT    1.45f  // nguong bat dau = max(350, nen x 1.45), truoc la x2.0 qua cao
#define WAKE_SILENCE_MS    450    // im lang mo ho/on: giu 0,45s chong cat cau
#define WAKE_SILENCE_FAST_MS 320  // RMS tut ro duoi nen x1.25: chot nhanh 0,32s (2.9.4)
#define WAKE_MIN_MS        400    // cau ngan hon muc nay coi la nhieu, bo qua
#define FEATURE_MOTOR   0
// --- Ngu sau tiet kiem pin (2.9.5) ---
// 1 = bao "di ngu di" xong tat Wi-Fi/micro, ESP32-S3 deep sleep,
//     chi bam BOOT moi day. DANH DOI: dang ngu sau goi ten "Milu"
//     KHONG day duoc. 0 = ngu nhe nhu cu (nghe lien tuc, goi ten
//     day duoc nhung ton pin: micro+Wi-Fi ~0,5-1W).
#define FEATURE_DEEP_SLEEP 1

// --- Gui tieng theo doan + ngat loi (2.9.0) ---
// Trong luc ghi, task gui rieng (core 0) POST tung doan PCM 0,5s len
// /talk/chunk qua queue; dut tieng goi /talk/finish. Loi chunk thi lui
// /talk tron cau nhu cu. Dang phat ma bam BOOT: dung phat + cancel server.
#define STREAM_CHUNK_SAMPLES 6400   // 0,4 giay o 16kHz (2.9.4)
// Ngat loi bang giong noi: MAC DINH TAT. Chua co AEC (khu vong loa)
// nen micro nghe tieng loa cua chinh robot, bat len de tu ngat loi
// nham. Chi bat sau khi do tren bo that tieng loa vao micro o muc nao
// va dat nguong cao hon muc do ro ret.
#define FEATURE_VOICE_BARGE_IN 0
// Log do thong so tam thoi (2.9.1): 1=in 1 dong [DO] moi luot tren
// Serial (moc thoi gian/RMS/heap/loi), 0=tat han khi da chinh on.
#define FEATURE_PERF_LOG 1
#define BARGE_VOICE_RMS 12000       // RMS rat to, sat robot moi tinh
#define BARGE_VOICE_MS  250         // keo dai lien tuc moi ngat
