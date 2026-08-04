# 🛣️ BẢNG THEO DÕI KL ĐBGT 2026

Ứng dụng web nhập liệu online cho các tuyến đường QL và ĐT tại tỉnh Điện Biên.

## ✨ Tính năng

- 📊 **Dashboard** - Tổng quan tình hình
- ➕ **Nhập công việc** - Thêm mới thiệt hại với tính KL tự động
- 📋 **Danh sách** - Xem, lọc, tìm kiếm
- 🔄 **Cập nhật/Xóa** - Quản lý công việc
- 📈 **Thống kê** - Biểu đồ, phân tích
- 📥 **Xuất báo cáo** - Export Excel/PDF
- 👥 **Đăng nhập** - Phân quyền người dùng

## 🚀 Cài đặt nhanh

### 1. Cài đặt Python (nếu chưa có)
```bash
# Windows: Tải Python từ python.org
# macOS:
brew install python3

# Linux:
sudo apt install python3 python3-pip
```

### 2. Cài đặt PostgreSQL (Database)

**Cách A: Railway.app (Khuyến nghị - Miễn phí)**
1. Vào https://railway.app
2. Đăng ký tài khoản (GitHub)
3. Tạo New Project → PostgreSQL
4. Copy connection string

**Cách B: Local PostgreSQL**
```bash
# macOS
brew install postgresql
brew services start postgresql

# Ubuntu/Debian
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql
```

### 3. Cài đặt ứng dụng

```bash
# Clone hoặc copy thư mục đbgt_tool

# Tạo virtual environment
python3 -m venv venv

# Activate
# macOS/Linux:
source venv/bin/activate

# Windows:
venv\Scripts\activate

# Cài đặt packages
pip install -r requirements.txt
```

### 4. Cấu hình

```bash
# Copy file cấu hình
cp .env.example .env

# Chỉnh sửa .env
# Thay DATABASE_URL bằng connection string của bạn
```

### 5. Chạy ứng dụng

```bash
streamlit run app.py
```

Mở trình duyệt: http://localhost:8501

## 🌐 Deploy lên Internet

### Railway.app (Miễn phí)

1. **Tạo tài khoản** https://railway.app

2. **Fork project** này lên GitHub

3. **Kết nối Railway với GitHub**
   - New Project → Deploy from GitHub repo
   - Chọn repository

4. **Thêm biến môi trường**
   - DATABASE_URL: PostgreSQL connection string
   - SECRET_KEY: Random string

5. **Deploy!**
   - Railway tự động detect Streamlit
   - URL sẽ có dạng: `https://your-app.railway.app`

### Render.com (Miễn phí)

1. Tạo account https://render.com
2. New → Web Service
3. Connect GitHub repo
4. Settings:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `streamlit run app.py --server.port $PORT`
5. Add Environment Variables: DATABASE_URL

### VPS/Server riêng

```bash
# SSH vào server
ssh user@your-server

# Cài đặt
sudo apt update
sudo apt install python3 python3-pip nginx postgresql

# Clone project
git clone your-repo
cd đbgt_tool
pip install -r requirements.txt

# Cấu hình systemd service
sudo nano /etc/systemd/system/đbgt.service

# Nội dung:
[Unit]
Description=ĐBGT Web App
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/đbgt_tool
ExecStart=/path/to/venv/bin/streamlit run app.py --server.port 8501
Restart=always

[Install]
WantedBy=multi-user.target

# Khởi động
sudo systemctl daemon-reload
sudo systemctl enable đbgt
sudo systemctl start đbgt

# Cấu hình Nginx reverse proxy
sudo nano /etc/nginx/sites-available/đbgt

# Nội dung:
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}

sudo ln -s /etc/nginx/sites-available/đbgt /etc/nginx/sites-enabled/
sudo systemctl reload nginx
```

## 👤 Tài khoản mặc định

Khi chạy lần đầu, hệ thống sẽ tự tạo:
- **Username:** admin
- **Password:** admin123

⚠️ **QUAN TRỌNG:** Đổi mật khẩu admin ngay sau khi đăng nhập!

## 📁 Cấu trúc project

```
đbgt_tool/
├── app.py              # Ứng dụng chính (Streamlit)
├── requirements.txt   # Các thư viện cần cài
├── .env.example       # Template cấu hình
├── .env               # Cấu hình (KHÔNG commit)
└── README.md         # Hướng dẫn này
```

## 🗄️ Database Schema

### Bảng users
- id, username, password_hash, full_name, role, created_at

### Bảng routes
- id, route_code, route_name, route_type, description

### Bảng work_categories
- id, code, name, unit

### Bảng damage_records
- id, route_id, kilometer, description, position
- length, width, height, volume_type, volume
- solution, status, occurred_date, completed_date
- created_by, created_at, updated_at, note

## 📊 Các loại tính khối lượng

| Loại | Công thức | Mô tả |
|------|-----------|--------|
| 1 | V = ⅓ × D × R × C | Hình thang/tam giác |
| 2 | V = D × R × C | Hình hộp chữ nhật |
| 3 | V = ½ × D × R × C | Nửa hình thang |

## 🆘 Hỗ trợ

Nếu gặp lỗi:
1. Kiểm tra DATABASE_URL đã đúng chưa
2. Chạy `python -c "import psycopg2; print('OK')"` để test kết nối
3. Xem logs để debug

## 📝 License

MIT License - Sử dụng tự do cho mục đích công việc
