import pandas as pd
import pyodbc
import numpy as np

# 1. Cấu hình kết nối SQL Server
SERVER = '127.0.0.1,1433'
DATABASE = 'SalesDW'
conn_str = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes'

try:
    # 2. Đọc Dữ liệu từ file CSV
    print("Đang đọc và tiền xử lý file OnlineRetail.csv...")
    # Sửa lỗi UnicodeDecodeError bằng encoding='latin1'
    df = pd.read_csv('OnlineRetail.csv', encoding='latin1')

    # 3. TIỀN XỬ LÝ VÀ CHUẨN BỊ CỘT ProductDescription
    df.columns = ['InvoiceNo', 'StockCode', 'Description', 'Quantity', 'InvoiceDate', 'UnitPrice', 'CustomerID', 'Country']
    df.dropna(subset=['CustomerID'], inplace=True)
    df = df[df['Quantity'] > 0]
    df['SalesAmount'] = df['Quantity'] * df['UnitPrice']
    df['InvoiceDate'] = pd.to_datetime(df['InvoiceDate']).dt.date

    # 3.5. Chuẩn bị các cột theo thứ tự của Staging Table (Thêm Description)
    df_staging = df.rename(columns={'InvoiceNo': 'OrderID',
                                    'InvoiceDate': 'OrderDate',
                                    'StockCode': 'ProductID',
                                    'Description': 'ProductDescription',
                                    'CustomerID': 'CustomerName'
                                    })

    cols_to_insert = ['OrderID', 'OrderDate', 'ProductID', 'ProductDescription', 'Quantity', 'SalesAmount', 'CustomerName']
    df_staging = df_staging[cols_to_insert]

    # 4. Chuẩn bị kết nối SQL Server
    print(f"Đang cố gắng kết nối tới SQL Server bằng IP/Port: {SERVER}...")
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()
    print("✅ Kết nối SQL Server thành công!")

    # 5. TẠO LẠI BẢNG STAGING (Đã thêm ProductDescription)
    cursor.execute("IF OBJECT_ID('dbo.Staging_SalesData', 'U') IS NOT NULL DROP TABLE dbo.Staging_SalesData;")

    create_table_query = """
    CREATE TABLE dbo.Staging_SalesData (
        OrderID NVARCHAR(50),
        OrderDate DATE,
        ProductID NVARCHAR(50),
        ProductDescription NVARCHAR(500), -- << CỘT ĐÃ ĐƯỢC THÊM
        Quantity INT,
        SalesAmount FLOAT,
        CustomerName NVARCHAR(255)
    );
    """
    cursor.execute(create_table_query)
    conn.commit()
    print("Bảng Staging_SalesData đã được làm mới và sẵn sàng (có ProductDescription).")

    # 6. Nạp dữ liệu vào SQL Server
    insert_query = """
    INSERT INTO dbo.Staging_SalesData (OrderID, OrderDate, ProductID, ProductDescription, Quantity, SalesAmount, CustomerName)
    VALUES (?, ?, ?, ?, ?, ?, ?) 
    """

    count = 0
    for index, row in df_staging.iterrows():
        cursor.execute(insert_query,
                       row['OrderID'],
                       row['OrderDate'],
                       row['ProductID'],
                       row['ProductDescription'],
                       int(row['Quantity']),
                       float(row['SalesAmount']),
                       str(row['CustomerName']))
        count += 1

    conn.commit()
    print(f"🎉 Hoàn tất nạp {count} hàng vào SQL Server.")

except pyodbc.Error as ex:
    # ... xử lý lỗi kết nối ...
    print(f"*** LỖI KẾT NỐI/SQL XẢY RA ***: {ex.args[0]}")
except Exception as e:
    print(f"*** LỖI XỬ LÝ DỮ LIỆU ***: {e}")
finally:
    if 'conn' in locals() and conn:
        conn.close()
        print("Đã đóng kết nối SQL Server.")