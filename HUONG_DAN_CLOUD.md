# Hướng dẫn chạy PropHunter v1.01 (Thorium) trên Google Cloud / Microsoft Azure

## 1. Cấu hình máy chủ khuyến nghị (GCP Compute Engine / Azure VM)
- **Hệ điều hành:** Windows Server 2022 (dễ dùng nhất qua Remote Desktop / RDP) hoặc Ubuntu 22.04/24.04 LTS (kèm giao diện `xfce4` + `xrdp`).
- **RAM:** Tối thiểu **4 GB** (nếu mở nhiều tab nhóm tới 50 link, khuyến nghị **8 GB RAM**).

---

## 2. Chạy trên Windows VM (Google Cloud / Azure qua RDP)
1. Cài **Python 3.10+** (nhớ tick **Add python.exe to PATH**).
2. Cài trình duyệt **Thorium** bản Windows (tải từ trang phát hành chính thức của Thorium Browser).
3. Copy toàn bộ thư mục `săn khách con v1.01` lên VM.
4. Chạy **`RUN_1MAY.bat`**.
   - Lần đầu: trong Thorium vào `thorium://extensions`, bật **Developer mode**, chọn **Load unpacked** → trỏ tới thư mục `fb_scout_extension`, và đăng nhập Facebook/Threads.

---

## 3. Chạy trên Ubuntu Linux VM (Google Cloud / Azure)
1. Cài giao diện nhẹ & Remote Desktop (nếu dùng VM không có màn hình):
   ```bash
   sudo apt update && sudo apt install -y python3 python3-pip xfce4 xrdp
   sudo systemctl enable --now xrdp
   ```
2. Cài **Thorium** bản `.deb` cho Linux (`thorium-browser`).
3. Cấp quyền chạy và khởi động trong phiên RDP (hoặc có `DISPLAY` sẵn):
   ```bash
   chmod +x run_thorium.sh
   ./run_thorium.sh
   ```

---

## 4. Tự khởi động `bridge_server.py` khi bật/khởi động lại VM
Mặc định `schedule_enabled` và `schedule_manage_browser` đã được bật sẵn (`08:00`–`22:00`), nên chỉ cần `bridge_server.py` tự chạy là hệ thống sẽ tự mở/đóng Thorium theo lịch.

- **Windows VM (Google Cloud / Azure):**
  Chạy **`setup_autostart_windows.bat`** (Run as administrator nếu cần) để đăng ký Task Scheduler tự chạy `bridge_server.py` khi đăng nhập VM.
  *(Khuyên dùng bật Auto-Logon trên Windows Server để sau khi VM reboot vẫn có phiên desktop cho Thorium chạy).*

- **Ubuntu Linux VM (Google Cloud / Azure):**
  Chạy trong phiên RDP (hoặc đặt biến `DISPLAY`):
  ```bash
  chmod +x setup_autostart_linux.sh
  ./setup_autostart_linux.sh
  ```
  Script sẽ tạo `systemd` service `prophunter.service` tự bật khi boot và tự khởi động lại nếu gặp lỗi.

---

## 5. Nối Telegram để nhận cảnh báo ngay khi văng nick / Checkpoint
1. Tạo bot qua `@BotFather` trên Telegram để lấy **Bot Token**, và lấy **Chat ID** của bạn (qua `@userinfobot` hoặc API `getUpdates`).
2. Mở Dashboard `http://127.0.0.1:5050` → mục **Cài đặt** → dán **Telegram Bot Token** và **Telegram Chat ID** rồi bấm **Lưu** (hoặc đặt biến môi trường `PROPHUNTER_TELEGRAM_TOKEN` và `PROPHUNTER_TELEGRAM_CHAT_ID` trước khi chạy `bridge_server.py`).
3. Khi Facebook/Threads/Instagram bị văng nick, hiện màn hình đăng nhập, 2FA hoặc Checkpoint, extension sẽ báo ngay về `/api/auth-alert` và bot Telegram sẽ gửi cảnh báo tức thì (tối đa 1 lần mỗi 30 phút cho cùng một lỗi, tự reset khi quét lại bình thường).

---

## 6. Mở truy cập Dashboard từ máy cá nhân (tùy chọn)
Mặc định dashboard chạy nội bộ tại `http://127.0.0.1:5050` (an toàn nhất, xem trực tiếp qua RDP hoặc SSH tunnel).

- **Cách an toàn (SSH Tunnel, không cần mở port Firewall):**
  ```bash
  ssh -L 5050:127.0.0.1:5050 user@IP_MAY_CHU
  ```
  Sau đó mở trình duyệt máy cá nhân tại `http://127.0.0.1:5050`.

- **Cách mở port trực tiếp trên Cloud Firewall (GCP Firewall / Azure NSG port `5050`):**
  Đặt biến môi trường trước khi chạy `bridge_server.py` / `RUN_1MAY.bat` / `run_thorium.sh`:
  - `PROPHUNTER_HOST=0.0.0.0`
  - `PROPHUNTER_ALLOWED_HOSTS=<IP_PUBLIC_CUA_VM>:5050`
