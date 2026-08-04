"""
🔧 BẢNG THEO DÕI KL ĐBGT 2026 - ỨNG DỤNG WEB
==============================================
Tool nhập liệu online cho các tuyến đường QL và ĐT
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import openpyxl
from datetime import datetime
import hashlib
import uuid
import os
from dotenv import load_dotenv

# Database
import psycopg2
from psycopg2.extras import RealDictCursor

load_dotenv()

# ============== CONFIG ==============
st.set_page_config(
    page_title="KL ĐBGT 2026",
    page_icon="🛣️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Database configuration - sẽ được cập nhật khi deploy
DATABASE_URL = os.getenv("DATABASE_URL", "")

# ============== DATABASE FUNCTIONS ==============
def get_db_connection():
    """Kết nối PostgreSQL"""
    try:
        conn = psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)
        return conn
    except Exception as e:
        st.error(f"Lỗi kết nối database: {e}")
        return None

def init_database():
    """Khởi tạo database và các bảng"""
    conn = get_db_connection()
    if not conn:
        return False

    try:
        cur = conn.cursor()

        # Bảng người dùng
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

        # Bảng tuyến đường
        cur.execute("""
            CREATE TABLE IF NOT EXISTS routes (
                id SERIAL PRIMARY KEY,
                route_code VARCHAR(20) UNIQUE NOT NULL,
                route_name VARCHAR(100),
                route_type VARCHAR(20),
                description TEXT
            )
        """)

        # Bảng hạng mục công việc
        cur.execute("""
            CREATE TABLE IF NOT EXISTS work_categories (
                id SERIAL PRIMARY KEY,
                code VARCHAR(10) UNIQUE NOT NULL,
                name VARCHAR(100) NOT NULL,
                unit VARCHAR(20)
            )
        """)

        # Bảng công việc thiệt hại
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

        # Bảng tổng hợp KL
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

        # Insert default data if empty
        cur.execute("SELECT COUNT(*) FROM routes")
        if cur.fetchone()['count'] == 0:
            insert_default_data(cur)
            conn.commit()

        cur.close()
        conn.close()
        return True
    except Exception as e:
        st.error(f"Lỗi khởi tạo database: {e}")
        return False

def insert_default_data(cur):
    """Insert dữ liệu mặc định từ file Excel gốc"""

    # Tuyến đường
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
        ('QL.4H K0-47', 'Quốc lộ 4H đoạn K0-47', 'QL'),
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

    # Hạng mục công việc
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

def hash_password(password):
    """Mã hóa password"""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password, hashed):
    """Kiểm tra password"""
    return hash_password(password) == hashed

def authenticate_user(username, password):
    """Xác thực người dùng"""
    conn = get_db_connection()
    if not conn:
        return None

    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM users WHERE username = %s",
            (username,)
        )
        user = cur.fetchone()
        cur.close()
        conn.close()

        if user and verify_password(password, user['password_hash']):
            return user
        return None
    except:
        return None

def create_user(username, password, full_name, role='user'):
    """Tạo user mới"""
    conn = get_db_connection()
    if not conn:
        return False

    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO users (username, password_hash, full_name, role) VALUES (%s, %s, %s, %s)",
            (username, hash_password(password), full_name, role)
        )
        conn.commit()
        cur.close()
        conn.close()
        return True
    except:
        return False

# ============== SESSION STATE ==============
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user = None
    st.session_state.current_route = None

# ============== CUSTOM CSS ==============
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1E88E5;
        text-align: center;
        padding: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    .metric-card.green {
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
    }
    .metric-card.orange {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
    }
    .stButton > button {
        width: 100%;
        background-color: #1E88E5;
        color: white;
        padding: 0.75rem 2rem;
        border-radius: 10px;
        border: none;
        font-weight: bold;
    }
    .stButton > button:hover {
        background-color: #1565C0;
    }
</style>
""", unsafe_allow_html=True)

# ============== LOGIN PAGE ==============
def show_login_page():
    """Trang đăng nhập"""
    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.markdown('<p class="main-header">🛣️ BẢNG THEO DÕI KL ĐBGT 2026</p>', unsafe_allow_html=True)
        st.markdown('<p class="sub-header">Hệ thống nhập liệu online cho các tuyến đường</p>', unsafe_allow_html=True)

        with st.form("login_form"):
            st.markdown("### 🔐 Đăng nhập")
            username = st.text_input("Tên đăng nhập", placeholder="Nhập tên đăng nhập")
            password = st.text_input("Mật khẩu", type="password", placeholder="Nhập mật khẩu")

            col_a, col_b = st.columns(2)
            with col_a:
                submitted = st.form_submit_button("Đăng nhập", use_container_width=True)
            with col_b:
                if st.form_submit_button("Đăng ký", use_container_width=True):
                    st.session_state.show_register = True

            if submitted:
                if username and password:
                    user = authenticate_user(username, password)
                    if user:
                        st.session_state.logged_in = True
                        st.session_state.user = user
                        st.session_state.username = username
                        st.rerun()
                    else:
                        st.error("❌ Tên đăng nhập hoặc mật khẩu không đúng")
                else:
                    st.warning("⚠️ Vui lòng nhập đầy đủ thông tin")

        # Demo credentials
        st.markdown("---")
        st.info("""
        **👤 Tài khoản demo:**
        - Username: `admin`
        - Password: `admin123`

        *(Nếu chưa có tài khoản, dùng form đăng ký)*
        """)

def show_register_page():
    """Trang đăng ký"""
    st.markdown("### 📝 Đăng ký tài khoản mới")

    with st.form("register_form"):
        col1, col2 = st.columns(2)
        with col1:
            new_username = st.text_input("Tên đăng nhập *")
            new_password = st.text_input("Mật khẩu *", type="password")
        with col2:
            full_name = st.text_input("Họ và tên *")
            confirm_password = st.text_input("Xác nhận mật khẩu *", type="password")

        col_a, col_b = st.columns([1, 2])
        with col_a:
            submitted = st.form_submit_button("Đăng ký", use_container_width=True)
        with col_b:
            if st.form_submit_button("← Quay lại đăng nhập"):
                st.session_state.show_register = False
                st.rerun()

        if submitted:
            if new_username and new_password and full_name:
                if new_password != confirm_password:
                    st.error("❌ Mật khẩu xác nhận không khớp")
                elif len(new_password) < 6:
                    st.error("❌ Mật khẩu phải có ít nhất 6 ký tự")
                else:
                    if create_user(new_username, new_password, full_name):
                        st.success("✅ Đăng ký thành công! Vui lòng đăng nhập.")
                        st.session_state.show_register = False
                    else:
                        st.error("❌ Tên đăng nhập đã tồn tại")
            else:
                st.warning("⚠️ Vui lòng nhập đầy đủ thông tin (*)")

# ============== MAIN APP ==============
def show_main_app():
    """Giao diện chính sau khi đăng nhập"""

    # Sidebar
    with st.sidebar:
        st.markdown("### 👤 Thông tin")
        st.write(f"**Người dùng:** {st.session_state.user['full_name']}")
        st.write(f"**Vai trò:** {st.session_state.user['role']}")
        st.markdown("---")

        st.markdown("### 📋 Menu")
        menu = st.radio(
            "Chọn chức năng:",
            [
                "📊 Dashboard",
                "➕ Nhập công việc mới",
                "📋 Danh sách công việc",
                "🔄 Cập nhật/ Xóa",
                "📈 Thống kê",
                "📥 Xuất báo cáo",
                "⚙️ Quản lý người dùng"
            ],
            label_visibility="collapsed"
        )

        st.markdown("---")
        if st.button("🚪 Đăng xuất", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user = None
            st.rerun()

    # Header
    st.markdown('<p class="main-header">🛣️ BẢNG THEO DÕI KL ĐBGT 2026</p>', unsafe_allow_html=True)
    st.markdown(f'<p class="sub-header">Chào mừng {st.session_state.user["full_name"]} | {datetime.now().strftime("%d/%m/%Y")}</p>', unsafe_allow_html=True)

    # Route selector
    conn = get_db_connection()
    if conn:
        routes_df = pd.read_sql("SELECT * FROM routes ORDER BY route_type, route_code", conn)
        conn.close()

        route_options = ["Tất cả các tuyến"] + routes_df['route_code'].tolist()
        selected_route = st.selectbox("🔍 Chọn tuyến đường:", route_options)
        st.session_state.current_route = selected_route

    st.markdown("---")

    # Route to page
    if menu == "📊 Dashboard":
        show_dashboard()
    elif menu == "➕ Nhập công việc mới":
        show_add_work()
    elif menu == "📋 Danh sách công việc":
        show_work_list()
    elif menu == "🔄 Cập nhật/ Xóa":
        show_update_delete()
    elif menu == "📈 Thống kê":
        show_statistics()
    elif menu == "📥 Xuất báo cáo":
        show_export()
    elif menu == "⚙️ Quản lý người dùng":
        show_user_management()

# ============== DASHBOARD ==============
def show_dashboard():
    """Trang Dashboard - Tổng quan"""

    st.markdown("## 📊 Dashboard - Tổng quan")

    conn = get_db_connection()
    if not conn:
        st.warning("⚠️ Không thể kết nối database. Vui lòng kiểm tra cấu hình.")
        return

    # Stats cards
    col1, col2, col3, col4 = st.columns(4)

    # Total records
    total_records = pd.read_sql("SELECT COUNT(*) as count FROM damage_records", conn)['count'][0]
    with col1:
        st.markdown('<div class="metric-card"><h3>📋 Tổng công việc</h3><h1>' + str(total_records) + '</h1></div>', unsafe_allow_html=True)

    # Total volume
    total_vol = pd.read_sql("SELECT COALESCE(SUM(volume), 0) as total FROM damage_records", conn)['total'][0]
    with col2:
        st.markdown('<div class="metric-card green"><h3>📦 Tổng KL (m³)</h3><h1>' + f"{total_vol:,.1f}" + '</h1></div>', unsafe_allow_html=True)

    # Completed
    completed = pd.read_sql("SELECT COUNT(*) as count FROM damage_records WHERE status = 'completed'", conn)['count'][0]
    with col3:
        st.markdown('<div class="metric-card orange"><h3>✅ Đã xử lý</h3><h1>' + str(completed) + '</h1></div>', unsafe_allow_html=True)

    # Pending
    pending = pd.read_sql("SELECT COUNT(*) as count FROM damage_records WHERE status = 'pending'", conn)['count'][0]
    with col4:
        st.markdown('<div class="metric-card"><h3>⏳ Chờ xử lý</h3><h1>' + str(pending) + '</h1></div>', unsafe_allow_html=True)

    st.markdown("---")

    # Charts
    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown("### 📊 KL theo tuyến đường")
        route_stats = pd.read_sql("""
            SELECT r.route_code, SUM(d.volume) as total_volume, COUNT(d.id) as count
            FROM routes r
            LEFT JOIN damage_records d ON r.id = d.route_id
            GROUP BY r.route_code, r.route_type
            ORDER BY r.route_type, r.route_code
        """, conn)

        fig = px.bar(
            route_stats[route_stats['total_volume'] > 0],
            x='route_code',
            y='total_volume',
            color='route_code',
            title="Khối lượng theo tuyến (m³)"
        )
        fig.update_layout(showlegend=False, xaxis_title="Tuyến đường", yaxis_title="Khối lượng (m³)")
        st.plotly_chart(fig, use_container_width=True)

    with col_right:
        st.markdown("### 🥧 Tỷ lệ hoàn thành")
        status_stats = pd.read_sql("""
            SELECT status, COUNT(*) as count
            FROM damage_records
            GROUP BY status
        """, conn)

        fig = px.pie(
            status_stats,
            values='count',
            names='status',
            hole=0.5
        )
        fig.update_layout(title="Tình trạng xử lý")
        st.plotly_chart(fig, use_container_width=True)

    # Recent activities
    st.markdown("### 🕐 Công việc mới nhất")
    recent = pd.read_sql("""
        SELECT d.id, r.route_code, d.kilometer, d.description, d.volume, d.status, d.occurred_date
        FROM damage_records d
        JOIN routes r ON d.route_id = r.id
        ORDER BY d.created_at DESC
        LIMIT 10
    """, conn)

    if not recent.empty:
        st.dataframe(
            recent,
            use_container_width=True,
            hide_index=True,
            column_config={
                "route_code": "Tuyến",
                "kilometer": "Lý trình",
                "description": "Mô tả",
                "volume": st.column_config.NumberColumn("KL (m³)", format="%.2f"),
                "status": "Trạng thái",
                "occurred_date": "Ngày xảy ra"
            }
        )

    conn.close()

# ============== ADD WORK ==============
def show_add_work():
    """Trang nhập công việc mới"""

    st.markdown("## ➕ Nhập công việc thiệt hại mới")

    conn = get_db_connection()
    routes_df = pd.read_sql("SELECT * FROM routes ORDER BY route_type, route_code", conn)
    conn.close()

    with st.form("add_work_form", clear_on_submit=True):
        st.markdown("### 📝 Thông tin vị trí")

        col1, col2, col3 = st.columns(3)
        with col1:
            route_id = st.selectbox(
                "Tuyến đường *",
                routes_df['id'],
                format_func=lambda x: routes_df[routes_df['id'] == x]['route_code'].values[0]
            )
        with col2:
            kilometer = st.text_input("Lý trình *", placeholder="VD: Km386+090")
        with col3:
            position = st.selectbox("Vị trí", ["", "T (Trái/Âm)", "P (Phải/Dương)", "T+P (Cả hai)"])

        st.markdown("### 📐 Thông tin khối lượng")

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            description = st.text_area("Mô tả thiệt hại *", placeholder="VD: Đất sụt taluy dương", height=80)
        with col2:
            length = st.number_input("Dài (m)", min_value=0.0, step=0.1, format="%.2f")
        with col3:
            width = st.number_input("Rộng (m)", min_value=0.0, step=0.1, format="%.2f")
        with col4:
            height = st.number_input("Cao/Sâu (m)", min_value=0.0, step=0.1, format="%.2f")

        col1, col2 = st.columns(2)
        with col1:
            volume_type = st.radio(
                "Loại tính khối lượng *",
                [1, 2, 3],
                format_func=lambda x: f"Loại {x}: {['V=⅓×D×R×C', 'V=D×R×C', 'V=½×D×R×C'][x-1]}"
            )
        with col2:
            # Calculate volume preview
            if length and width and height:
                if volume_type == 1:
                    calc_vol = (length * width * height) / 3
                elif volume_type == 2:
                    calc_vol = length * width * height
                else:
                    calc_vol = (length * width * height) / 2

                st.info(f"📊 Khối lượng dự kiến: **{calc_vol:.2f} m³**")
                volume = calc_vol
            else:
                st.warning("⚠️ Nhập đủ Dài, Rộng, Cao/Sâu để tính KL")
                volume = 0

        st.markdown("### 📋 Thông tin bổ sung")

        col1, col2, col3 = st.columns(3)
        with col1:
            solution = st.text_area("Biện pháp xử lý", placeholder="VD: Khơi thông, gia cố...", height=60)
        with col2:
            occurred_date = st.date_input("Ngày xảy ra")
        with col3:
            note = st.text_area("Ghi chú", placeholder="Thông tin bổ sung...", height=60)

        st.markdown("---")

        col_btn1, col_btn2, col_btn3 = st.columns([2, 1, 1])
        with col_btn1:
            submitted = st.form_submit_button("💾 Lưu công việc", use_container_width=True)
        with col_btn2:
            st.form_submit_button("🔄 Nhập tiếp", use_container_width=True)
        with col_btn3:
            st.form_submit_button("🗑️ Xóa form", use_container_width=True)

        if submitted:
            if route_id and kilometer and description:
                save_work(
                    route_id, kilometer, description, position,
                    length, width, height, volume_type, volume,
                    solution, occurred_date, note
                )
                st.success("✅ Đã lưu công việc thành công!")
                st.balloons()
            else:
                st.error("❌ Vui lòng nhập đầy đủ thông tin bắt buộc (*)")

    # Hướng dẫn
    with st.expander("📖 Hướng dẫn nhập liệu"):
        st.markdown("""
        **Cách tính khối lượng:**
        - **Loại 1:** V = ⅓ × Dài × Rộng × Cao/Sâu (Hình thang/tam giác)
        - **Loại 2:** V = Dài × Rộng × Cao/Sâu (Hình hộp)
        - **Loại 3:** V = ½ × Dài × Rộng × Cao/Sâu (Nửa hình thang)

        **Vị trí:**
        - **T (Trái/Âm):** Phía bên trái theo hướng km tăng dần
        - **P (Phải/Dương):** Phía bên phải theo hướng km tăng dần
        """)

def save_work(route_id, kilometer, description, position, length, width, height, volume_type, volume, solution, occurred_date, note):
    """Lưu công việc vào database"""
    conn = get_db_connection()
    if not conn:
        return False

    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO damage_records
            (route_id, kilometer, description, position, length, width, height,
             volume_type, volume, solution, occurred_date, note, created_by, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'pending')
        """, (
            route_id, kilometer, description, position, length, width, height,
            volume_type, volume, solution, occurred_date, note, st.session_state.username
        ))
        conn.commit()
        cur.close()
        conn.close()
        return True
    except Exception as e:
        st.error(f"Lỗi lưu dữ liệu: {e}")
        return False

# ============== WORK LIST ==============
def show_work_list():
    """Trang danh sách công việc"""

    st.markdown("## 📋 Danh sách công việc")

    # Filters
    col1, col2, col3 = st.columns(3)
    with col1:
        status_filter = st.selectbox(
            "Lọc theo trạng thái",
            ["Tất cả", "pending", "in_progress", "completed"]
        )
    with col2:
        date_from = st.date_input("Từ ngày", value=None)
    with col3:
        date_to = st.date_input("Đến ngày", value=None)

    # Query
    conn = get_db_connection()
    query = """
        SELECT d.id, r.route_code, d.kilometer, d.description,
               d.length, d.width, d.height, d.volume_type, d.volume,
               d.solution, d.status, d.occurred_date, d.note, d.created_by, d.created_at
        FROM damage_records d
        JOIN routes r ON d.route_id = r.id
        WHERE 1=1
    """
    params = []

    if st.session_state.current_route != "Tất cả các tuyến":
        query += " AND r.route_code = %s"
        params.append(st.session_state.current_route)

    if status_filter != "Tất cả":
        query += " AND d.status = %s"
        params.append(status_filter)

    if date_from:
        query += " AND d.occurred_date >= %s"
        params.append(date_from)

    if date_to:
        query += " AND d.occurred_date <= %s"
        params.append(date_to)

    query += " ORDER BY d.created_at DESC"

    df = pd.read_sql(query, conn, params=params if params else None)
    conn.close()

    st.markdown(f"**Tìm thấy {len(df)} công việc**")

    if not df.empty:
        # Format display
        df['volume_type_name'] = df['volume_type'].map({1: 'Loại 1 (⅓×D×R×C)', 2: 'Loại 2 (D×R×C)', 3: 'Loại 3 (½×D×R×C)'})
        df['status_name'] = df['status'].map({
            'pending': '⏳ Chờ xử lý',
            'in_progress': '🔄 Đang xử lý',
            'completed': '✅ Hoàn thành'
        })

        display_df = df[['route_code', 'kilometer', 'description', 'volume', 'status_name', 'occurred_date', 'created_by']]
        display_df.columns = ['Tuyến', 'Lý trình', 'Mô tả', 'KL (m³)', 'Trạng thái', 'Ngày xảy ra', 'Người nhập']

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

        # Export button
        csv = df.to_csv(index=False)
        st.download_button(
            "📥 Tải CSV",
            csv,
            f"danh_sach_kl_{datetime.now().strftime('%Y%m%d')}.csv",
            "text/csv"
        )
    else:
        st.info("Chưa có công việc nào được ghi nhận.")

# ============== UPDATE/DELETE ==============
def show_update_delete():
    """Trang cập nhật/xóa công việc"""

    st.markdown("## 🔄 Cập nhật / Xóa công việc")

    conn = get_db_connection()
    records = pd.read_sql("""
        SELECT d.id, r.route_code, d.kilometer, d.description, d.volume, d.status
        FROM damage_records d
        JOIN routes r ON d.route_id = r.id
        ORDER BY d.created_at DESC
    """, conn)
    conn.close()

    if records.empty:
        st.info("Chưa có công việc nào.")
        return

    # Select record to edit
    record_options = [f"{r['id']} - {r['route_code']} - {r['kilometer']} - {r['description'][:30]}..."
                      for _, r in records.iterrows()]
    selected = st.selectbox("Chọn công việc cần sửa:", record_options)

    record_id = int(selected.split(" - ")[0])
    record = records[records['id'] == record_id].iloc[0]

    st.markdown("---")
    st.markdown("### 📝 Chỉnh sửa thông tin")

    with st.form("edit_form"):
        col1, col2 = st.columns(2)
        with col1:
            new_status = st.selectbox(
                "Trạng thái",
                ["pending", "in_progress", "completed"],
                index=["pending", "in_progress", "completed"].index(record['status'])
            )
        with col2:
            completed_date = st.date_input("Ngày hoàn thành", value=None)

        new_note = st.text_area("Ghi chú cập nhật", value=record.get('note', ''))

        col_btn1, col_btn2, col_btn3 = st.columns(3)
        with col_btn1:
            update_btn = st.form_submit_button("💾 Cập nhật", use_container_width=True)
        with col_btn2:
            st.form_submit_button("🔄 Đổi trạng thái", use_container_width=True)
        with col_btn3:
            delete_btn = st.form_submit_button("🗑️ Xóa", use_container_width=True)

        if update_btn:
            update_record(record_id, new_status, new_note, completed_date)

        if delete_btn:
            if st.session_state.get('confirm_delete'):
                delete_record(record_id)
            else:
                st.session_state.confirm_delete = True
                st.warning("⚠️ Bạn chắc chắn muốn xóa? Nhấn Xóa lần nữa để xác nhận.")

    # Hiển thị thông tin chi tiết
    st.markdown("### 📋 Thông tin chi tiết")
    info_df = pd.DataFrame([{
        'Tuyến': record['route_code'],
        'Lý trình': record['kilometer'],
        'Mô tả': record['description'],
        'KL (m³)': f"{record['volume']:.2f}" if record['volume'] else "N/A",
        'Trạng thái': record['status']
    }])
    st.dataframe(info_df, use_container_width=True, hide_index=True)

def update_record(record_id, status, note, completed_date):
    """Cập nhật record"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        if completed_date:
            cur.execute("""
                UPDATE damage_records
                SET status = %s, note = %s, completed_date = %s, updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
            """, (status, note, completed_date, record_id))
        else:
            cur.execute("""
                UPDATE damage_records
                SET status = %s, note = %s, updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
            """, (status, note, record_id))
        conn.commit()
        cur.close()
        conn.close()
        st.success("✅ Đã cập nhật thành công!")
        st.rerun()
    except Exception as e:
        st.error(f"Lỗi: {e}")

def delete_record(record_id):
    """Xóa record"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM damage_records WHERE id = %s", (record_id,))
        conn.commit()
        cur.close()
        conn.close()
        st.success("✅ Đã xóa thành công!")
        st.session_state.confirm_delete = False
        st.rerun()
    except Exception as e:
        st.error(f"Lỗi: {e}")

# ============== STATISTICS ==============
def show_statistics():
    """Trang thống kê"""

    st.markdown("## 📈 Thống kê chi tiết")

    conn = get_db_connection()

    tab1, tab2, tab3 = st.tabs(["📊 Theo tuyến", "📅 Theo thời gian", "📋 Theo hạng mục"])

    with tab1:
        st.markdown("### Khối lượng theo tuyến đường")

        route_stats = pd.read_sql("""
            SELECT r.route_code, r.route_type,
                   COUNT(d.id) as total_records,
                   COALESCE(SUM(d.volume), 0) as total_volume,
                   SUM(CASE WHEN d.status = 'completed' THEN d.volume ELSE 0 END) as completed_volume
            FROM routes r
            LEFT JOIN damage_records d ON r.id = d.route_id
            GROUP BY r.route_code, r.route_type
            ORDER BY r.route_type, r.route_code
        """, conn)

        if not route_stats.empty:
            # Chart
            fig = make_subplots(
                rows=1, cols=2,
                subplot_titles=("Khối lượng theo tuyến", "Tỷ lệ hoàn thành"),
                specs=[[{"type": "bar"}, {"type": "pie"}]]
            )

            fig.add_trace(
                go.Bar(x=route_stats['route_code'], y=route_stats['total_volume'], name="Tổng KL"),
                row=1, col=1
            )
            fig.add_trace(
                go.Bar(x=route_stats['route_code'], y=route_stats['completed_volume'], name="Đã xử lý"),
                row=1, col=1
            )

            completed_sum = route_stats['completed_volume'].sum()
            pending_sum = route_stats['total_volume'].sum() - completed_sum
            fig.add_trace(
                go.Pie(values=[completed_sum, pending_sum], labels=['Đã xử lý', 'Chưa xử lý']),
                row=1, col=2
            )

            fig.update_layout(height=400, showlegend=True)
            st.plotly_chart(fig, use_container_width=True)

            # Table
            route_stats['completion_rate'] = (route_stats['completed_volume'] / route_stats['total_volume'] * 100).round(1)
            st.dataframe(
                route_stats,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "route_code": "Tuyến",
                    "route_type": "Loại",
                    "total_records": "Số CV",
                    "total_volume": st.column_config.NumberColumn("Tổng KL (m³)", format="%.1f"),
                    "completed_volume": st.column_config.NumberColumn("Đã xử lý (m³)", format="%.1f"),
                    "completion_rate": st.column_config.NumberColumn("Tỷ lệ (%)", format="%.1f")
                }
            )

    with tab2:
        st.markdown("### Khối lượng theo thời gian")

        time_stats = pd.read_sql("""
            SELECT DATE_TRUNC('month', occurred_date) as month,
                   COUNT(*) as records,
                   SUM(volume) as volume
            FROM damage_records
            WHERE occurred_date IS NOT NULL
            GROUP BY DATE_TRUNC('month', occurred_date)
            ORDER BY month
        """, conn)

        if not time_stats.empty:
            time_stats['month'] = pd.to_datetime(time_stats['month'])

            fig = make_subplots(
                rows=2, cols=1,
                subplot_titles=("Số lượng công việc", "Khối lượng (m³)")
            )

            fig.add_trace(
                go.Scatter(x=time_stats['month'], y=time_stats['records'], mode='lines+markers', name="Số CV"),
                row=1, col=1
            )
            fig.add_trace(
                go.Bar(x=time_stats['month'], y=time_stats['volume'], name="KL (m³)"),
                row=2, col=1
            )

            fig.update_layout(height=500, showlegend=True)
            st.plotly_chart(fig, use_container_width=True)

    with tab3:
        st.markdown("### Thống kê theo hạng mục")

        desc_stats = pd.read_sql("""
            SELECT description, COUNT(*) as count, SUM(volume) as volume
            FROM damage_records
            GROUP BY description
            ORDER BY volume DESC
            LIMIT 20
        """, conn)

        if not desc_stats.empty:
            fig = px.bar(
                desc_stats,
                x='description',
                y='volume',
                color='count',
                title="Top hạng mục thiệt hại"
            )
            fig.update_layout(xaxis_title="Hạng mục", yaxis_title="Khối lượng (m³)", showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

            st.dataframe(
                desc_stats,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "description": "Hạng mục",
                    "count": "Số lần",
                    "volume": st.column_config.NumberColumn("Tổng KL (m³)", format="%.1f")
                }
            )

    conn.close()

# ============== EXPORT ==============
def show_export():
    """Trang xuất báo cáo"""

    st.markdown("## 📥 Xuất báo cáo")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 📊 Báo cáo PL1 - Tổng hợp")
        if st.button("📥 Xuất Excel PL1"):
            export_pl1()

    with col2:
        st.markdown("### 📋 Báo cáo theo tuyến")
        selected = st.selectbox(
            "Chọn tuyến",
            ["QL.6", "QL.12", "QL.279", "ĐT.140", "Tất cả"]
        )
        if st.button(f"📥 Xuất Excel {selected}"):
            export_by_route(selected)

    st.markdown("---")

    # Quick stats for report
    st.markdown("### 📈 Tóm tắt báo cáo")

    conn = get_db_connection()

    col1, col2, col3, col4 = st.columns(4)

    total = pd.read_sql("SELECT COUNT(*) as c, SUM(volume) as v FROM damage_records", conn)
    completed = pd.read_sql("SELECT COUNT(*) as c, SUM(volume) as v FROM damage_records WHERE status = 'completed'", conn)

    with col1:
        st.metric("Tổng công việc", total['c'][0])
    with col2:
        st.metric("Tổng KL (m³)", f"{total['v'][0]:,.1f}" if total['v'][0] else "0")
    with col3:
        st.metric("Đã hoàn thành", completed['c'][0])
    with col4:
        rate = (completed['c'][0] / total['c'][0] * 100) if total['c'][0] > 0 else 0
        st.metric("Tỷ lệ hoàn thành", f"{rate:.1f}%")

    conn.close()

def export_pl1():
    """Xuất file Excel PL1 tổng hợp"""
    conn = get_db_connection()

    # Tạo DataFrame tổng hợp
    summary = pd.read_sql("""
        SELECT r.route_code, r.route_name,
               COUNT(d.id) as total_records,
               COALESCE(SUM(d.volume), 0) as total_volume,
               SUM(CASE WHEN d.status = 'completed' THEN 1 ELSE 0 END) as completed_records,
               COALESCE(SUM(CASE WHEN d.status = 'completed' THEN d.volume ELSE 0 END), 0) as completed_volume
        FROM routes r
        LEFT JOIN damage_records d ON r.id = d.route_id
        GROUP BY r.route_code, r.route_name
        ORDER BY r.route_type, r.route_code
    """, conn)

    conn.close()

    # Tạo Excel
    from io import BytesIO
    output = BytesIO()

    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        summary.to_excel(writer, sheet_name='PL1 Tổng hợp', index=False)

    st.download_button(
        "⬇️ Tải PL1 Tổng hợp",
        output.getvalue(),
        f"PL1_Tong_hop_{datetime.now().strftime('%Y%m%d')}.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

def export_by_route(route_prefix):
    """Xuất file Excel theo tuyến"""
    conn = get_db_connection()

    query = """
        SELECT r.route_code, d.kilometer, d.description, d.length, d.width, d.height,
               d.volume_type, d.volume, d.solution, d.status, d.occurred_date, d.note
        FROM damage_records d
        JOIN routes r ON d.route_id = r.id
    """

    if route_prefix != "Tất cả":
        query += f" WHERE r.route_code LIKE '{route_prefix}%'"

    query += " ORDER BY r.route_code, d.occurred_date"

    df = pd.read_sql(query, conn)
    conn.close()

    from io import BytesIO
    output = BytesIO()

    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name=route_prefix, index=False)

    st.download_button(
        f"⬇️ Tải {route_prefix}",
        output.getvalue(),
        f"Bao_cao_{route_prefix}_{datetime.now().strftime('%Y%m%d')}.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

# ============== USER MANAGEMENT ==============
def show_user_management():
    """Trang quản lý người dùng (chỉ admin)"""

    if st.session_state.user.get('role') != 'admin':
        st.warning("⚠️ Chỉ admin mới có quyền truy cập trang này.")
        return

    st.markdown("## ⚙️ Quản lý người dùng")

    # List users
    conn = get_db_connection()
    users = pd.read_sql("SELECT id, username, full_name, role, created_at FROM users ORDER BY created_at DESC", conn)
    conn.close()

    st.markdown("### 👥 Danh sách người dùng")
    st.dataframe(
        users,
        use_container_width=True,
        hide_index=True,
        column_config={
            "username": "Tài khoản",
            "full_name": "Họ tên",
            "role": "Vai trò",
            "created_at": "Ngày tạo"
        }
    )

    st.markdown("---")

    # Add new user
    st.markdown("### ➕ Thêm người dùng mới")

    with st.form("add_user_form"):
        col1, col2 = st.columns(2)
        with col1:
            new_username = st.text_input("Tài khoản")
            new_password = st.text_input("Mật khẩu", type="password")
        with col2:
            new_fullname = st.text_input("Họ tên")
            new_role = st.selectbox("Vai trò", ["user", "admin"])

        if st.form_submit_button("➕ Thêm"):
            if new_username and new_password and new_fullname:
                if create_user(new_username, new_password, new_fullname, new_role):
                    st.success("✅ Đã thêm người dùng!")
                    st.rerun()
                else:
                    st.error("❌ Tài khoản đã tồn tại!")
            else:
                st.warning("⚠️ Vui lòng nhập đầy đủ thông tin")

# ============== MAIN ==============
def main():
    """Main function"""

    # Initialize database
    if not hasattr(st.session_state, 'db_initialized'):
        init_database()
        st.session_state.db_initialized = True

    # Check login
    if not st.session_state.logged_in:
        if st.session_state.get('show_register'):
            show_register_page()
        else:
            show_login_page()
    else:
        show_main_app()

if __name__ == "__main__":
    main()
