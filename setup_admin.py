"""
Script setup database và tạo admin user
Chạy 1 lần khi bắt đầu
"""
import psycopg2
from psycopg2.extras import RealDictCursor
import hashlib
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "")

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def setup():
    """Setup database và tạo admin"""
    if not DATABASE_URL:
        print("❌ Chưa cấu hình DATABASE_URL trong .env")
        return False

    try:
        print("🔄 Kết nối database...")
        conn = psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)
        cur = conn.cursor()

        # Tạo bảng users
        print("📦 Tạo bảng users...")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                password_hash VARCHAR(128) NOT NULL,
                full_name VARCHAR(100),
                role VARCHAR(20) DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Tạo bảng routes
        print("📦 Tạo bảng routes...")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS routes (
                id SERIAL PRIMARY KEY,
                route_code VARCHAR(20) UNIQUE NOT NULL,
                route_name VARCHAR(100),
                route_type VARCHAR(20),
                description TEXT
            )
        """)

        # Tạo bảng work_categories
        print("📦 Tạo bảng work_categories...")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS work_categories (
                id SERIAL PRIMARY KEY,
                code VARCHAR(10) UNIQUE NOT NULL,
                name VARCHAR(100) NOT NULL,
                unit VARCHAR(20)
            )
        """)

        # Tạo bảng damage_records
        print("📦 Tạo bảng damage_records...")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS damage_records (
                id SERIAL PRIMARY KEY,
                route_id INTEGER REFERENCES routes(id),
                location VARCHAR(50),
                kilometer VARCHAR(20),
                description TEXT,
                position VARCHAR(10),
                length DECIMAL(10,2),
                width DECIMAL(10,2),
                height DECIMAL(10,2),
                volume_type INTEGER CHECK (volume_type IN (1, 2, 3)),
                volume DECIMAL(15,4),
                solution TEXT,
                status VARCHAR(20) DEFAULT 'pending',
                occurred_date DATE,
                completed_date DATE,
                created_by VARCHAR(50),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                note TEXT
            )
        """)

        # Tạo bảng summary
        print("📦 Tạo bảng summary_by_route...")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS summary_by_route (
                id SERIAL PRIMARY KEY,
                route_id INTEGER REFERENCES routes(id),
                category_id INTEGER REFERENCES work_categories(id),
                total_volume DECIMAL(15,4),
                completed_volume DECIMAL(15,4),
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.commit()

        # Kiểm tra admin đã tồn tại chưa
        cur.execute("SELECT COUNT(*) FROM users WHERE username = 'admin'")
        if cur.fetchone()['count'] == 0:
            print("👤 Tạo admin user...")
            cur.execute("""
                INSERT INTO users (username, password_hash, full_name, role)
                VALUES (%s, %s, %s, %s)
            """, ('admin', hash_password('admin123'), 'Quản trị viên', 'admin'))
            conn.commit()
            print("✅ Admin user đã được tạo!")
            print("   Username: admin")
            print("   Password: admin123")
        else:
            print("ℹ️ Admin user đã tồn tại")

        # Insert routes nếu chưa có
        cur.execute("SELECT COUNT(*) FROM routes")
        if cur.fetchone()['count'] == 0:
            print("🛣️ Thêm dữ liệu tuyến đường...")
            routes = [
                ('QL.6', 'Quốc lộ 6', 'QL'),
                ('QL.12 K89-138', 'Quốc lộ 12 đoạn K89-138', 'QL'),
                ('QL.12 K138-204', 'Quốc lộ 12 đoạn K138-204', 'QL'),
                ('QL.12 K207-281', 'Quốc lộ 12 đoạn K207-281', 'QL'),
                ('QL.279 K0-53', 'Quốc lộ 279 đoạn K0-53', 'QL'),
                ('QL.279 K53-116', 'Quốc lộ 279 đoạn K53-116', 'QL'),
                ('QL.279 K272-289', 'Quốc lộ 279 đoạn K272-289', 'QL'),
                ('QL.279B', 'Quốc lộ 279B', 'QL'),
                ('QL.279C', 'Quốc lộ 279C', 'QL'),
                ('ĐT.139', 'Đường tỉnh 139', 'ĐT'),
                ('ĐT.140', 'Đường tỉnh 140', 'ĐT'),
                ('ĐT.141', 'Đường tỉnh 141', 'ĐT'),
                ('ĐT.142', 'Đường tỉnh 142', 'ĐT'),
                ('ĐT.143', 'Đường tỉnh 143', 'ĐT'),
                ('ĐT.144', 'Đường tỉnh 144', 'ĐT'),
                ('ĐT.145', 'Đường tỉnh 145', 'ĐT'),
                ('ĐT.146', 'Đường tỉnh 146', 'ĐT'),
                ('ĐT.147', 'Đường tỉnh 147', 'ĐT'),
                ('ĐT.148', 'Đường tỉnh 148', 'ĐT'),
                ('ĐT.149', 'Đường tỉnh 149', 'ĐT'),
                ('ĐT.150', 'Đường tỉnh 150', 'ĐT'),
            ]
            for code, name, rtype in routes:
                cur.execute(
                    "INSERT INTO routes (route_code, route_name, route_type) VALUES (%s, %s, %s)",
                    (code, name, rtype)
                )
            conn.commit()
            print(f"✅ Đã thêm {len(routes)} tuyến đường!")

        # Insert categories nếu chưa có
        cur.execute("SELECT COUNT(*) FROM work_categories")
        if cur.fetchone()['count'] == 0:
            print("📋 Thêm hạng mục công việc...")
            categories = [
                ('1', 'Đất sụt taluy dương', 'm³'),
                ('2', 'Sạt lở taluy âm', 'm³'),
                ('3', 'Cây đổ', 'cây'),
                ('4', 'Bùn tràn mặt đường', 'm³'),
                ('5', 'Lấp tắc rãnh đất, rãnh BT', 'm³'),
                ('6', 'Lấp tắc thượng lưu cống', 'm³'),
                ('7', 'Lấp tắc hạ lưu cống', 'm³'),
                ('8', 'Lấp tắc hố thu', 'm³'),
                ('9', 'Thanh thải cống', 'm³'),
                ('10', 'Khơi thông lòng khe', 'm³'),
                ('11', 'Hư hỏng cầu', 'm³'),
                ('12', 'Hư hỏng cống thoát nước', 'm³'),
                ('13', 'Cọc tiêu, chóp nón', 'bộ'),
                ('14', 'Băng rào công trình', 'm'),
                ('15', 'Đá lăn, đá rơi', 'm³'),
                ('16', 'Đào bạt lề', 'm³'),
                ('17', 'Hư hỏng mặt đường', 'm²'),
            ]
            for code, name, unit in categories:
                cur.execute(
                    "INSERT INTO work_categories (code, name, unit) VALUES (%s, %s, %s)",
                    (code, name, unit)
                )
            conn.commit()
            print(f"✅ Đã thêm {len(categories)} hạng mục!")

        cur.close()
        conn.close()

        print("\n" + "="*50)
        print("🎉 SETUP HOÀN TẤT!")
        print("="*50)
        print("\nBây giờ bạn có thể chạy:")
        print("  streamlit run app.py")
        print("\nĐăng nhập với:")
        print("  Username: admin")
        print("  Password: admin123")
        return True

    except Exception as e:
        print(f"❌ Lỗi: {e}")
        return False

if __name__ == "__main__":
    setup()
