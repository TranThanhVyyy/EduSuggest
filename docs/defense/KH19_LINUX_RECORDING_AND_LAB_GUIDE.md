# KỊCH BẢN GIẢNG DẠY & THỰC HÀNH NGUYÊN BẢN — KHÓA #19 (LINUX & SHELL SCRIPT CHO DEVOPS)

- **Khóa học:** `#19` — *Quản trị Hệ điều hành Linux và Lập trình Shell Script cho DevOps* (`0 đ`, Chủ sở hữu: `techmaster_vn`)
- **Hiện trạng video:** `BH#83` đã có video nội bộ chuẩn Harvard CS50x (*Command Line*, `1072s`, `CC BY-NC-SA 4.0`). Bốn bài học `BH#84–87` chưa có nguồn video công khai giấy phép mở (CC BY/CC0) khớp chính xác trình độ và giáo trình DevOps → chuẩn bị sẵn kịch bản giảng dạy và bài lab thực hành nguyên bản để chủ dự án ghi hình (OBS Studio 1080p → tối ưu 720p H.264/AAC `+faststart`) mà không gắn video lệch chủ đề.

---

## Bài 2 (`BH#84`): Quản lý Tiến trình, Bộ nhớ và Dịch vụ Hệ thống với Systemd
- **Thời lượng ghi hình đề xuất:** `12–15 phút`
- **Mục tiêu:** Phân biệt tiến trình (PID/PPID/trạng thái), đọc tải RAM/CPU thực tế và viết/vận hành một service tùy biến bằng `systemd`.
- **Kịch bản demo terminal (Ubuntu 22.04 / Docker / WSL2):**
  1. Quan sát tiến trình & tài nguyên: `ps aux --sort=-%mem | head -n 10`, `top` / `htop`, `free -h`, `uptime`.
  2. Tín hiệu điều khiển tiến trình: `SIGTERM (15)` vs `SIGKILL (9)` (`kill -15 <PID>` trước khi dùng `kill -9`).
  3. Cấu trúc unit file `/etc/systemd/system/edusuggest-health.service`:
     ```ini
     [Unit]
     Description=EduSuggest Health Probe Service
     After=network.target

     [Service]
     Type=simple
     ExecStart=/usr/bin/python3 -m http.server 9090
     Restart=on-failure
     RestartSec=5

     [Install]
     WantedBy=multi-user.target
     ```
  4. Chu trình vận hành chuẩn: `sudo systemctl daemon-reload` → `enable --now` → `status` → `journalctl -u edusuggest-health -n 20 --no-pager`.

---

## Bài 3 (`BH#85`): Lập trình Bash Shell Script — Biến, Vòng lặp và Xử lý Text với Awk/Sed
- **Thời lượng ghi hình đề xuất:** `15–18 phút`
- **Mục tiêu:** Viết script Bash an toàn (`set -euo pipefail`), phân tích log truy cập Web bằng `grep`, `awk`, `sed`.
- **Kịch bản demo terminal:**
  1. Khởi đầu chuẩn script sản xuất: `#!/usr/bin/env bash` và `set -euo pipefail`.
  2. Biến, tham số dòng lệnh (`$1`, `$#`), điều kiện `[[ ... ]]`, vòng lặp `for`/`while`.
  3. Phân tích file log mẫu (`access.log`) bằng `awk` (đếm top IP và mã lỗi HTTP 5xx):
     ```bash
     awk '$9 >= 500 { count[$1]++ } END { for (ip in count) print count[ip], ip }' access.log | sort -nr | head -n 5
     ```
  4. Chuẩn hóa chuỗi cấu hình an toàn bằng `sed -E` (preview trước khi dùng `-i.bak`).

---

## Bài 4 (`BH#86`): Quản trị Mạng Linux — Iptables, UFW, SSH Hardening và Socket
- **Thời lượng ghi hình đề xuất:** `14–16 phút`
- **Mục tiêu:** Kiểm tra cổng lắng nghe, cấu hình tường lửa mặc định từ chối (default-deny) với UFW/iptables và tăng cường bảo mật SSH.
- **Kịch bản demo terminal:**
  1. Kiểm tra socket đang mở: `ss -tulnp`, `ip addr`, `ip route`.
  2. Cấu hình UFW an toàn (luôn mở SSH trước khi `ufw enable`!):
     ```bash
     sudo ufw default deny incoming
     sudo ufw default allow outgoing
     sudo ufw allow 22/tcp
     sudo ufw allow 80,443/tcp
     sudo ufw status numbered
     ```
  3. SSH Hardening trong `/etc/ssh/sshd_config`: `PermitRootLogin no`, `PasswordAuthentication no`, kiểm tra cú pháp bằng `sudo sshd -t` trước khi reload.

---

## Bài 5 (`BH#87`): Tự động hóa Tác vụ Định kỳ với Cronjob và Giám sát Server
- **Thời lượng ghi hình đề xuất:** `12–15 phút`
- **Mục tiêu:** Lập lịch tác vụ sao lưu tự động bằng `crontab`, ghi log chuẩn và cảnh báo ngưỡng đĩa/RAM.
- **Kịch bản demo terminal:**
  1. Cú pháp 5 trường Cron (`phút giờ ngày tháng thứ`) và lưu ý đường dẫn tuyệt đối + `PATH`.
  2. Script sao lưu định kỳ + xoay vòng log:
     ```bash
     0 2 * * * /usr/local/bin/backup_check.sh >> /var/log/backup_check.log 2>&1
     ```
  3. Kiểm tra dung lượng đĩa & inode: `df -h`, `df -i`, `du -sh /var/log/* | sort -hr | head -n 5`.
  4. Kiểm chứng chạy thử cron và đối chiếu nhật ký thực thi (`grep CRON /var/log/syslog`).
