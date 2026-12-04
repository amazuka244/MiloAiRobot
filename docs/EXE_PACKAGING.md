# Đóng gói MILO.exe (Windows)

## Cách làm (trên máy Windows của gia đình)
1. Cài Python từ python.org (tick "Add python.exe to PATH") — chỉ cần cho bước đóng gói.
2. Nhấp đúp `build_exe.bat` ở thư mục gốc dự án. Script tự cài PyInstaller và đóng gói.
3. Kết quả: thư mục `dist\MILO\` chứa `MILO.exe` — nhấp đúp là chạy, trình duyệt tự mở giao diện.

## Bố cục khi chạy bằng exe
- `MILO.exe` + thư mục `_internal` (chứa giao diện) — giữ nguyên cạnh nhau.
- `.env` (API key) nằm cạnh MILO.exe — panel Cài đặt trong giao diện ghi vào đây.
- `MILO_Data\milo_brain.db` — não tự học nằm cạnh exe, sao lưu = chép thư mục MILO_Data.
- Muốn chuyển máy: nén cả thư mục `dist\MILO` mang đi; máy đích không cần cài Python.

## Ghi chú kỹ thuật
- Đóng gói bằng PyInstaller (MILO.spec, dạng one-folder). File exe là đặc thù hệ
  điều hành: bản Windows phải đóng gói trên Windows. Logic đóng gói (đường dẫn
  frozen, frontend trong bundle, não/.env cạnh exe) đã được kiểm chứng bằng bản
  dựng frozen tương đương trên Linux ngày 2026-12-04.
