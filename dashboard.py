import streamlit as st
import pandas as pd
import pyodbc
import plotly.express as px
from datetime import datetime

# --- CUSTOM CSS (Sửa lỗi UnicodeDecodeError) ---
def local_css(file_name):
    """Hàm nhúng file CSS tùy chỉnh."""
    try:
        # THÊM encoding='utf-8' ĐỂ FIX LỖI
        with open(file_name, encoding='utf-8') as f:
            st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)
    except FileNotFoundError:
        st.warning(f"File CSS '{file_name}' không tìm thấy. Hiệu ứng động sẽ không được áp dụng.")

# 1. Cấu hình kết nối SQL Server
SERVER = '127.0.0.1,1433'
DATABASE = 'SalesDW'
conn_str = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes'


# --- 2. HÀM XỬ LÝ DỮ LIỆU VÀ KẾT NỐI ---

@st.cache_data(ttl=600)
def load_data():
    try:
        conn = pyodbc.connect(conn_str)
        # Lấy OrderDate, ProductID, ProductName, Quantity, Revenue
        query = """
        SELECT 
            fs.OrderDate, 
            dp.ProductID, 
            dp.ProductName, -- Lấy tên sản phẩm đã được ETL
            fs.TotalQuantity, 
            fs.TotalRevenue
        FROM FactSales fs
        JOIN DimProduct dp ON fs.ProductSK = dp.ProductSK
        ORDER BY fs.OrderDate;
        """
        df = pd.read_sql(query, conn)
        conn.close()

        df['OrderDate'] = pd.to_datetime(df['OrderDate'])
        return df
    except pyodbc.Error as e:
        st.error(f"❌ Lỗi kết nối hoặc truy vấn SQL: {e}")
        return pd.DataFrame()


# Hàm chạy lại quy trình ETL (Exec Stored Procedure)
def run_etl_process():
    try:
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        cursor.execute("EXEC ETL_Transform_SalesData;")
        conn.commit()

        st.success("✅ Quy trình ETL hoàn tất! Dữ liệu mới đã được nạp.")
        st.cache_data.clear()
    except pyodbc.Error as e:
        st.error(f"❌ Lỗi khi thực thi Procedure ETL: {e}")
    finally:
        if conn:
            conn.close()


# --- 3. XÂY DỰNG GIAO DIỆN STREAMLIT ---

st.set_page_config(layout="wide", page_title="Phân Tích Bán Lẻ")

# Áp dụng CSS
local_css("style.css")

st.title("🛍️ Phân Tích Dữ Liệu Bán Lẻ (SalesDW)")

# 3.1. Nút bấm chức năng (Chạy lại ETL)
st.subheader("🛠 Cập Nhật Dữ Liệu")
# if st.button("Chạy Lại Quy Trình ETL"):
#     run_etl_process()

df_sales = load_data()

if df_sales.empty:
    st.warning("Không tải được dữ liệu từ SQL Server.")
else:
    # 3.2. Thanh Bộ Lọc (Filter)
    st.sidebar.header("Bộ Lọc Dữ Liệu")
    min_date = df_sales['OrderDate'].min().date()
    max_date = df_sales['OrderDate'].max().date()

    date_range = st.sidebar.date_input(
        "Chọn Khoảng Ngày",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

    if len(date_range) == 2:
        start_date = pd.to_datetime(date_range[0])
        end_date = pd.to_datetime(date_range[1])
        df_filtered = df_sales[
            (df_sales['OrderDate'] >= start_date) &
            (df_sales['OrderDate'] <= end_date)
            ]
    else:
        df_filtered = df_sales

    # 3.3. Các chỉ số KPI
    col1, col2, col3 = st.columns(3)
    total_revenue = df_filtered['TotalRevenue'].sum()
    total_orders = df_filtered['OrderDate'].nunique()
    total_quantity = df_filtered['TotalQuantity'].sum()

    col1.metric("Tổng Doanh Thu ($)", f"{total_revenue:,.2f}")
    col2.metric("Số Ngày Giao Dịch", total_orders)
    col3.metric("Tổng Số Lượng Bán", f"{total_quantity:,.0f}")

    st.markdown("---")

    # 3.4. Biểu đồ Nâng cao (Plotly)
    df_daily_revenue = df_filtered.groupby('OrderDate')['TotalRevenue'].sum().reset_index()
    fig_line = px.line(df_daily_revenue, x='OrderDate', y='TotalRevenue',
                       title="Doanh Thu Hàng Ngày (USD)",
                       labels={'TotalRevenue': 'Doanh Thu', 'OrderDate': 'Ngày'},
                       template="plotly_white")
    st.plotly_chart(fig_line, use_container_width=True)

    # 3.5. Biểu đồ Top 10 Sản phẩm
    df_top_products = df_filtered.groupby(['ProductID', 'ProductName'])['TotalRevenue'].sum().nlargest(10).reset_index()
    fig_bar = px.bar(df_top_products, x='ProductName', y='TotalRevenue',
                     title="Top 10 Sản Phẩm Theo Doanh Thu",
                     labels={'TotalRevenue': 'Doanh Thu (USD)', 'ProductName': 'Tên Sản Phẩm'},
                     template="plotly_white")
    st.plotly_chart(fig_bar, use_container_width=True)

    st.markdown("---")

    # 3.6. Bảng Dữ liệu Chi tiết
    st.header("🔍 Dữ Liệu Chi Tiết")
    st.dataframe(df_filtered)

#  streamlit run dashboard.py