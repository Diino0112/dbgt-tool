"""
🔧 BẢNG THEO DÕI KL ĐBGT 2026 - ỨNG DỤNG WEB
==============================================
Tool nhập liệu online cho các tuyến đường QL và ĐT
Streamlit Cloud + SQLite Version
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime
import hashlib
import os
import sqlite3
from io import BytesIO

# ============== CONFIG ==============
st.set_page_config(
    page_title="KL ĐBGT 2026",
    page_icon="🛣️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Database path - dùng SQLite cho Streamlit Cloud
DATABASE_PATH = "dbgt_data.db"

# ============== DATABASE FUNCTIONS ==============
def get_db_connection():
    """Kết nối SQLite"""
    conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    """Khởi tạo database và các bảng"""
    conn = get_db_connection()
    cur = conn.cursor()

    # Bảng người dùng
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT,
            role TEXT DEFAULT 'user',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Bảng tuyến đường
    cur.execute("""
        CREATE TABLE IF NOT EXISTS routes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            route_code TEXT UNIQUE NOT NULL,
            route_name TEXT,
            route_type TEXT,
            description TEXT
        )
    """)

    # Bảng hạng mục công việc
    cur.execute("""
        CREATE TABLE IF NOT EXISTS work_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            unit TEXT
        )
    """)

    # Bảng công việc thiệt hại
    cur.execute("""
        CREATE TABLE IF NOT EXISTS damage_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            route_id INTEGER REFERENCES routes(id),
            location TEXT,
            kilometer TEXT,
            description TEXT,
            position TEXT,
            length REAL,
            width REAL,
            height REAL,
            volume_type INTEGER CHECK (volume_type IN (1, 2, 3)),
            volume REAL,
            solution TEXT,
            status TEXT DEFAULT 'pending',
            occurred_date DATE,
            completed_date DATE,
            created_by TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            note TEXT
        )
    """)

    conn.commit()

    # Insert default data if empty
    cur.execute("SELECT COUNT(*) FROM routes")
    if cur.fetchone()[0] == 0:
        insert_default_data(conn)

    conn.close()
    return True

def insert_default_data(conn):
    """Insert dữ liệu mặc định"""
    cur = conn.cursor()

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
        ('QL.4H K47-135', 'Quốc lộ 4H đoạn K47-135', 'QL'),
        ('QL.4H K135-184', 'Quốc lộ 4H đoạn K135-184', 'QL'),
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
            "INSERT INTO routes (route_code, route_name, route_type) VALUES (?, ?, ?)",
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
            "INSERT INTO work_categories (code, name, unit) VALUES (?, ?, ?)",
            (code, name, unit)
        )

    # Tạo admin user
    admin_hash = hashlib.sha256("admin123".encode()).hexdigest()
    cur.execute(
        "INSERT INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
        ('admin', admin_hash, 'Quản trị viên', 'admin')
    )

    conn.commit()

def hash_password(password):
    """Mã hóa password"""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password, hashed):
    """Kiểm tra password"""
    return hash_password(password) == hashed

def authenticate_user(username, password):
    """Xác thực người dùng"""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cur.fetchone()
    conn.close()

    if user and verify_password(password, user['password_hash']):
        return dict(user)
    return None

def create_user(username, password, full_name, role='user'):
    """Tạo user mới"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
            (username, hash_password(password), full_name, role)
        )
        conn.commit()
        conn.close()
        return True
    except:
        conn.close()
        return False

def save_work(route_id, kilometer, description, position, length, width, height, volume_type, volume, solution, occurred_date, note):
    """Lưu công việc vào database"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO damage_records
            (route_id, kilometer, description, position, length, width, height,
             volume_type, volume, solution, occurred_date, note, created_by, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')
        """, (
            route_id, kilometer, description, position, length, width, height,
            volume_type, volume, solution, occurred_date, note,
            st.session_state.get('username', 'unknown')
        ))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        st.error(f"Lỗi lưu dữ liệu: {e}")
        return False

# ============== SESSION STATE ==============
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user = None
    st.session_state.username = None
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

        st.markdown("---")
        st.info("""
        **👤 Tài khoản demo:**
        - Username: `admin`
        - Password: `admin123`
        """)

def show_register_page():
    """Trang đăng ký"""
    st.markdown("### 📝 Đăng ký tài khoản mới")

    with st.form("register_form"):
        col1, col2 = st.columns(2)
        with col1:
            new_username = st.text_input("Tài khoản *")
            new_password = st.text_input("Mật khẩu *", type="password")
        with col2:
            full_name = st.text_input("Họ tên *")
            confirm_password = st.text_input("Xác nhận mật khẩu *", type="password")

        col_a, col_b = st.columns([1, 2])
        with col_a:
            submitted = st.form_submit_button("Đăng ký", use_container_width=True)
        with col_b:
            if st.form_submit_button("← Quay lại"):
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
                        st.success("✅ Đăng ký thành công!")
                        st.session_state.show_register = False
                    else:
                        st.error("❌ Tài khoản đã tồn tại")
            else:
                st.warning("⚠️ Vui lòng nhập đầy đủ (*)")


# ============== MAIN APP ==============
def show_main_app():
    """Giao diện chính"""

    # Sidebar
    with st.sidebar:
        st.markdown("### 👤 Thông tin")
        st.write(f"**Người dùng:** {st.session_state.user['full_name']}")
        st.write(f"**Vai trò:** {st.session_state.user['role']}")
        st.markdown("---")

        st.markdown("### 📋 Menu")
        menu = st.radio(
            "Chọn:",
            [
                "📊 Dashboard",
                "➕ Nhập công việc",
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
    st.markdown(f'<p class="sub-header">Chào {st.session_state.user["full_name"]} | {datetime.now().strftime("%d/%m/%Y")}</p>', unsafe_allow_html=True)

    # Route selector
    conn = get_db_connection()
    routes_df = pd.read_sql("SELECT * FROM routes ORDER BY route_type, route_code", conn)
    conn.close()

    route_options = ["Tất cả các tuyến"] + routes_df['route_code'].tolist()
    selected_route = st.selectbox("🔍 Chọn tuyến đường:", route_options)
    st.session_state.current_route = selected_route

    st.markdown("---")

    # Route to page
    if menu == "📊 Dashboard":
        show_dashboard()
    elif menu == "➕ Nhập công việc":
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
    """Dashboard"""
    st.markdown("## 📊 Dashboard - Tổng quan")

    conn = get_db_connection()

    # Stats
    col1, col2, col3, col4 = st.columns(4)

    total = pd.read_sql("SELECT COUNT(*) as c FROM damage_records", conn)['c'][0]
    total_vol = pd.read_sql("SELECT COALESCE(SUM(volume), 0) as v FROM damage_records", conn)['v'][0]
    completed = pd.read_sql("SELECT COUNT(*) as c FROM damage_records WHERE status = 'completed'", conn)['c'][0]
    pending = pd.read_sql("SELECT COUNT(*) as c FROM damage_records WHERE status = 'pending'", conn)['c'][0]

    with col1:
        st.markdown(f'<div class="metric-card"><h3>📋 Tổng công việc</h3><h1>{total}</h1></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="metric-card green"><h3>📦 Tổng KL (m³)</h3><h1>{total_vol:,.1f}</h1></div>', unsafe_allow_html=True)
    with col3:
        st.markdown(f'<div class="metric-card orange"><h3>✅ Đã xử lý</h3><h1>{completed}</h1></div>', unsafe_allow_html=True)
    with col4:
        st.markdown(f'<div class="metric-card"><h3>⏳ Chờ xử lý</h3><h1>{pending}</h1></div>', unsafe_allow_html=True)

    st.markdown("---")

    # Charts
    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown("### 📊 KL theo tuyến")
        route_stats = pd.read_sql("""
            SELECT r.route_code, COALESCE(SUM(d.volume), 0) as total_volume
            FROM routes r
            LEFT JOIN damage_records d ON r.id = d.route_id
            GROUP BY r.route_code
            ORDER BY r.route_type, r.route_code
        """, conn)

        route_stats = route_stats[route_stats['total_volume'] > 0]
        if not route_stats.empty:
            fig = px.bar(route_stats, x='route_code', y='total_volume', title="Khối lượng theo tuyến (m³)")
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

    with col_right:
        st.markdown("### 🥧 Tỷ lệ hoàn thành")
        status_stats = pd.read_sql("""
            SELECT status, COUNT(*) as count FROM damage_records GROUP BY status
        """, conn)
        if not status_stats.empty:
            fig = px.pie(status_stats, values='count', names='status', hole=0.5,
                        title="Tình trạng xử lý")
            st.plotly_chart(fig, use_container_width=True)

    # Recent
    st.markdown("### 🕐 Công việc mới nhất")
    recent = pd.read_sql("""
        SELECT d.id, r.route_code, d.kilometer, d.description, d.volume, d.status, d.occurred_date
        FROM damage_records d
        JOIN routes r ON d.route_id = r.id
        ORDER BY d.created_at DESC LIMIT 10
    """, conn)

    if not recent.empty:
        st.dataframe(recent, use_container_width=True, hide_index=True)

    conn.close()


# ============== ADD WORK ==============
def show_add_work():
    """Nhập công việc mới"""
    st.markdown("## ➕ Nhập công việc thiệt hại")

    conn = get_db_connection()
    routes_df = pd.read_sql("SELECT * FROM routes ORDER BY route_type, route_code", conn)
    conn.close()

    with st.form("add_work_form", clear_on_submit=True):
        st.markdown("### 📝 Thông tin vị trí")
        col1, col2, col3 = st.columns(3)
        with col1:
            route_id = st.selectbox(
                "Tuyến đường *",
                routes_df['id'].tolist(),
                format_func=lambda x: routes_df[routes_df['id'] == x]['route_code'].values[0]
            )
        with col2:
            kilometer = st.text_input("Lý trình *", placeholder="VD: Km386+090")
        with col3:
            position = st.selectbox("Vị trí", ["", "T (Trái/Âm)", "P (Phải/Dương)", "T+P"])

        st.markdown("### 📐 Thông tin khối lượng")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            description = st.text_area("Mô tả *", placeholder="VD: Đất sụt taluy dương", height=80)
        with col2:
            length = st.number_input("Dài (m)", min_value=0.0, step=0.1, format="%.2f")
        with col3:
            width = st.number_input("Rộng (m)", min_value=0.0, step=0.1, format="%.2f")
        with col4:
            height = st.number_input("Cao/Sâu (m)", min_value=0.0, step=0.1, format="%.2f")

        col1, col2 = st.columns(2)
        with col1:
            volume_type = st.radio(
                "Loại tính KL *",
                [1, 2, 3],
                format_func=lambda x: f"Loại {x}: {['V=⅓×D×R×C', 'V=D×R×C', 'V=½×D×R×C'][x-1]}"
            )
        with col2:
            if length and width and height:
                if volume_type == 1:
                    calc_vol = (length * width * height) / 3
                elif volume_type == 2:
                    calc_vol = length * width * height
                else:
                    calc_vol = (length * width * height) / 2
                st.info(f"📊 KL dự kiến: **{calc_vol:.2f} m³**")
                volume = calc_vol
            else:
                st.warning("⚠️ Nhập Dài, Rộng, Cao/Sâu")
                volume = 0

        st.markdown("### 📋 Thông tin bổ sung")
        col1, col2, col3 = st.columns(3)
        with col1:
            solution = st.text_area("Biện pháp xử lý", height=60)
        with col2:
            occurred_date = st.date_input("Ngày xảy ra")
        with col3:
            note = st.text_area("Ghi chú", height=60)

        st.markdown("---")

        if st.form_submit_button("💾 Lưu công việc", use_container_width=True):
            if route_id and kilometer and description:
                if save_work(route_id, kilometer, description, position, length, width, height, volume_type, volume, solution, occurred_date, note):
                    st.success("✅ Đã lưu thành công!")
                    st.balloons()
            else:
                st.error("❌ Nhập đầy đủ thông tin bắt buộc (*)")


# ============== WORK LIST ==============
def show_work_list():
    """Danh sách công việc"""
    st.markdown("## 📋 Danh sách công việc")

    col1, col2, col3 = st.columns(3)
    with col1:
        status_filter = st.selectbox("Lọc trạng thái", ["Tất cả", "pending", "in_progress", "completed"])
    with col2:
        date_from = st.date_input("Từ ngày", value=None)
    with col3:
        date_to = st.date_input("Đến ngày", value=None)

    conn = get_db_connection()
    query = """
        SELECT d.id, r.route_code, d.kilometer, d.description,
               d.length, d.width, d.height, d.volume_type, d.volume,
               d.status, d.occurred_date, d.note, d.created_by, d.created_at
        FROM damage_records d
        JOIN routes r ON d.route_id = r.id
        WHERE 1=1
    """
    params = []

    if st.session_state.current_route != "Tất cả các tuyến":
        query += " AND r.route_code = ?"
        params.append(st.session_state.current_route)

    if status_filter != "Tất cả":
        query += " AND d.status = ?"
        params.append(status_filter)

    if date_from:
        query += " AND d.occurred_date >= ?"
        params.append(str(date_from))

    if date_to:
        query += " AND d.occurred_date <= ?"
        params.append(str(date_to))

    query += " ORDER BY d.created_at DESC"

    df = pd.read_sql(query, conn, params=params if params else None)
    conn.close()

    st.markdown(f"**Tìm thấy {len(df)} công việc**")

    if not df.empty:
        df['status_name'] = df['status'].map({
            'pending': '⏳ Chờ xử lý',
            'in_progress': '🔄 Đang xử lý',
            'completed': '✅ Hoàn thành'
        })

        display_df = df[['route_code', 'kilometer', 'description', 'volume', 'status_name', 'occurred_date', 'created_by']]
        display_df.columns = ['Tuyến', 'Lý trình', 'Mô tả', 'KL (m³)', 'Trạng thái', 'Ngày', 'Người nhập']

        st.dataframe(display_df, use_container_width=True, hide_index=True)

        csv = df.to_csv(index=False)
        st.download_button("📥 Tải CSV", csv, f"danh_sach_{datetime.now().strftime('%Y%m%d')}.csv", "text/csv")
    else:
        st.info("Chưa có công việc nào.")


# ============== UPDATE/DELETE ==============
def show_update_delete():
    """Cập nhật/Xóa"""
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

    record_options = [f"{r['id']} - {r['route_code']} - {r['kilometer']} - {str(r['description'])[:30]}..."
                      for _, r in records.iterrows()]
    selected = st.selectbox("Chọn công việc:", record_options)
    record_id = int(selected.split(" - ")[0])
    record = records[records['id'] == record_id].iloc[0]

    st.markdown("---")
    st.markdown("### 📝 Chỉnh sửa")

    with st.form("edit_form"):
        col1, col2 = st.columns(2)
        with col1:
            new_status = st.selectbox("Trạng thái", ["pending", "in_progress", "completed"],
                                       index=["pending", "in_progress", "completed"].index(record['status']))
        with col2:
            completed_date = st.date_input("Ngày hoàn thành", value=None)

        new_note = st.text_area("Ghi chú", value=str(record.get('note', '')))

        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.form_submit_button("💾 Cập nhật", use_container_width=True):
                update_record(record_id, new_status, new_note, completed_date)
        with col_btn2:
            if st.form_submit_button("🗑️ Xóa", use_container_width=True):
                if st.session_state.get('confirm_delete'):
                    delete_record(record_id)
                else:
                    st.session_state.confirm_delete = True
                    st.warning("⚠️ Nhấn Xóa lần nữa để xác nhận.")


def update_record(record_id, status, note, completed_date):
    conn = get_db_connection()
    cur = conn.cursor()
    if completed_date:
        cur.execute("""
            UPDATE damage_records SET status=?, note=?, completed_date=?, updated_at=CURRENT_TIMESTAMP WHERE id=?
        """, (status, note, str(completed_date), record_id))
    else:
        cur.execute("""
            UPDATE damage_records SET status=?, note=?, updated_at=CURRENT_TIMESTAMP WHERE id=?
        """, (status, note, record_id))
    conn.commit()
    conn.close()
    st.success("✅ Đã cập nhật!")
    st.rerun()


def delete_record(record_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM damage_records WHERE id=?", (record_id,))
    conn.commit()
    conn.close()
    st.success("✅ Đã xóa!")
    st.session_state.confirm_delete = False
    st.rerun()


# ============== STATISTICS ==============
def show_statistics():
    """Thống kê"""
    st.markdown("## 📈 Thống kê chi tiết")

    conn = get_db_connection()

    tab1, tab2, tab3 = st.tabs(["📊 Theo tuyến", "📅 Theo thời gian", "📋 Theo hạng mục"])

    with tab1:
        st.markdown("### Khối lượng theo tuyến")
        route_stats = pd.read_sql("""
            SELECT r.route_code, r.route_type,
                   COUNT(d.id) as total_records,
                   COALESCE(SUM(d.volume), 0) as total_volume,
                   COALESCE(SUM(CASE WHEN d.status='completed' THEN d.volume ELSE 0 END), 0) as completed_volume
            FROM routes r
            LEFT JOIN damage_records d ON r.id = d.route_id
            GROUP BY r.route_code, r.route_type
            ORDER BY r.route_type, r.route_code
        """, conn)

        if not route_stats.empty:
            fig = make_subplots(rows=1, cols=2, subplot_titles=["KL theo tuyến", "Tỷ lệ hoàn thành"])
            fig.add_trace(go.Bar(x=route_stats['route_code'], y=route_stats['total_volume'], name="Tổng"), row=1, col=1)
            fig.add_trace(go.Bar(x=route_stats['route_code'], y=route_stats['completed_volume'], name="Đã xử lý"), row=1, col=1)

            completed_sum = route_stats['completed_volume'].sum()
            pending_sum = route_stats['total_volume'].sum() - completed_sum
            fig.add_trace(go.Pie(values=[completed_sum, pending_sum], labels=['Đã xử lý', 'Chưa xử lý']), row=1, col=2)
            fig.update_layout(height=400, showlegend=True)
            st.plotly_chart(fig, use_container_width=True)

            route_stats['rate'] = (route_stats['completed_volume'] / route_stats['total_volume'] * 100).round(1)
            st.dataframe(route_stats, use_container_width=True, hide_index=True)

    with tab2:
        st.markdown("### Theo thời gian")
        time_stats = pd.read_sql("""
            SELECT DATE(occurred_date) as date, COUNT(*) as c, SUM(volume) as v
            FROM damage_records WHERE occurred_date IS NOT NULL
            GROUP BY DATE(occurred_date) ORDER BY date
        """, conn)

        if not time_stats.empty:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=time_stats['date'], y=time_stats['c'], mode='lines+markers', name="Số CV"))
            st.plotly_chart(fig, use_container_width=True)

    with tab3:
        st.markdown("### Theo hạng mục")
        desc_stats = pd.read_sql("""
            SELECT description, COUNT(*) as c, SUM(volume) as v
            FROM damage_records GROUP BY description ORDER BY v DESC LIMIT 15
        """, conn)

        if not desc_stats.empty:
            fig = px.bar(desc_stats, x='description', y='v', title="Top hạng mục")
            st.plotly_chart(fig, use_container_width=True)

    conn.close()


# ============== EXPORT ==============
def show_export():
    """Xuất báo cáo"""
    st.markdown("## 📥 Xuất báo cáo")

    conn = get_db_connection()

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### 📊 PL1 - Tổng hợp")
        if st.button("📥 Xuất Excel"):
            summary = pd.read_sql("""
                SELECT r.route_code, r.route_name,
                       COUNT(d.id) as total_records,
                       COALESCE(SUM(d.volume), 0) as total_volume,
                       COUNT(CASE WHEN d.status='completed' THEN 1 END) as completed_records,
                       COALESCE(SUM(CASE WHEN d.status='completed' THEN d.volume ELSE 0 END), 0) as completed_volume
                FROM routes r
                LEFT JOIN damage_records d ON r.id = d.route_id
                GROUP BY r.route_code, r.route_name
                ORDER BY r.route_type, r.route_code
            """, conn)

            output = BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                summary.to_excel(writer, sheet_name='PL1 Tổng hợp', index=False)

            st.download_button("⬇️ Tải PL1", output.getvalue(),
                             f"PL1_{datetime.now().strftime('%Y%m%d')}.xlsx",
                             "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    with col2:
        st.markdown("### 📋 Chi tiết")
        if st.button("📥 Xuất chi tiết"):
            detail = pd.read_sql("""
                SELECT r.route_code, d.kilometer, d.description, d.length, d.width, d.height,
                       d.volume_type, d.volume, d.status, d.occurred_date, d.note
                FROM damage_records d
                JOIN routes r ON d.route_id = r.id
                ORDER BY r.route_code, d.occurred_date
            """, conn)

            output = BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                detail.to_excel(writer, sheet_name='Chi tiết', index=False)

            st.download_button("⬇️ Tải chi tiết", output.getvalue(),
                             f"Chi_tiet_{datetime.now().strftime('%Y%m%d')}.xlsx",
                             "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    st.markdown("---")

    col1, col2, col3, col4 = st.columns(4)
    total = pd.read_sql("SELECT COUNT(*) as c, SUM(volume) as v FROM damage_records", conn)
    completed = pd.read_sql("SELECT COUNT(*) as c FROM damage_records WHERE status='completed'", conn)

    with col1:
        st.metric("Tổng CV", total['c'][0])
    with col2:
        st.metric("Tổng KL", f"{total['v'][0]:,.1f}" if total['v'][0] else "0")
    with col3:
        st.metric("Đã xử lý", completed['c'][0])
    with col4:
        rate = (completed['c'][0] / total['c'][0] * 100) if total['c'][0] > 0 else 0
        st.metric("Tỷ lệ", f"{rate:.1f}%")

    conn.close()


# ============== USER MANAGEMENT ==============
def show_user_management():
    """Quản lý người dùng"""
    if st.session_state.user.get('role') != 'admin':
        st.warning("⚠️ Chỉ admin mới có quyền.")
        return

    st.markdown("## ⚙️ Quản lý người dùng")

    conn = get_db_connection()
    users = pd.read_sql("SELECT id, username, full_name, role, created_at FROM users ORDER BY created_at", conn)
    conn.close()

    st.markdown("### 👥 Danh sách")
    st.dataframe(users, use_container_width=True, hide_index=True)

    st.markdown("---")
    st.markdown("### ➕ Thêm người dùng")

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
                    st.success("✅ Đã thêm!")
                    st.rerun()
                else:
                    st.error("❌ Tài khoản đã tồn tại!")


# ============== MAIN ==============
def main():
    """Main function"""
    # Initialize database
    init_database()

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
