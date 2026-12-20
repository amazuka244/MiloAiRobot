"""MODULE wake — cửa sổ hội thoại sau khi gọi tên robot.

Robot nghe liên tục (VAD trên bo), gửi từng câu kèm X-Wake-Mode: check.
Server quyết định trả lời hay im lặng (204):
- Câu chứa lời gọi tên (AI nghe, xem ai_provider) -> trả lời, mở cửa sổ.
- Đang trong cửa sổ (WAKE_WINDOW_MINUTES phút từ lượt trả lời gần nhất)
  -> trả lời luôn, gia hạn cửa sổ.
- Ngoài cửa sổ, không gọi tên -> 204, không đọc tiếng (không tốn TTS).
Cửa sổ lưu trong bộ nhớ server; khởi động lại server thì đóng cửa sổ.
"""
import threading
import time

from . import config

_lock = threading.Lock()
_last_reply = {}


def in_window(device_id):
    with _lock:
        last = _last_reply.get(device_id, 0)
    return time.time() - last < config.WAKE_WINDOW_MINUTES * 60


def touch(device_id):
    """Ghi nhận robot vừa trả lời -> mở/gia hạn cửa sổ hội thoại."""
    with _lock:
        _last_reply[device_id] = time.time()


def close(device_id):
    """Dong cua so hoi thoai (lenh ngu)."""
    with _lock:
        _last_reply.pop(device_id, None)
