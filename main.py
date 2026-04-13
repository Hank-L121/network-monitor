from dotenv import load_dotenv
import os

load_dotenv()
import scanner          # 引入我們寫好的 scanner.py，使用裡面的函式
import mysql.connector
import openpyxl
from datetime import datetime

# 建立資料庫連線，跟 scanner.py 一樣
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=os.getenv("DB_PASSWORD"),
        database="network_monitor_db"
    )

# 查詢所有掃描記錄
def show_devices():
    conn = get_connection()
    cursor = conn.cursor()
    
    # 取得最新100筆掃描記錄，ORDER BY scan_time DESC 讓最新的排在前面
    cursor.execute("SELECT * FROM devices ORDER BY scan_time DESC LIMIT 100")
    results = cursor.fetchall()
    
    if not results:
        print("目前沒有任何掃描記錄")
    else:
        print(f"\n===== 裝置掃描記錄：共 {len(results)} 筆 =====")
        for row in results:
            # row[0]=id, row[1]=ip, row[2]=mac, row[3]=status, row[4]=scan_time
            print(f"ID:{row[0]} | IP:{row[1]} | MAC:{row[2]} | 狀態:{row[3]} | 時間:{row[4]}")
    
    cursor.close()
    conn.close()

# 查詢所有警告記錄
def show_alerts():
    conn = get_connection()
    cursor = conn.cursor()
    
    # 取得最新100筆警告記錄
    cursor.execute("SELECT * FROM alerts ORDER BY alert_time DESC LIMIT 100")
    results = cursor.fetchall()
    
    if not results:
        print("目前沒有任何警告記錄")
    else:
        print(f"\n===== 資安警告記錄：共 {len(results)} 筆 =====")
        for row in results:
            # row[0]=id, row[1]=alert_type, row[2]=description, row[3]=ip, row[4]=alert_time
            print(f"ID:{row[0]} | 類型:{row[1]} | 說明:{row[2]} | IP:{row[3]} | 時間:{row[4]}")
    
    cursor.close()
    conn.close()

# 匯出掃描記錄和警告記錄到 Excel
def export_to_excel():
    conn = get_connection()
    cursor = conn.cursor()
    
    # 建立 Excel 檔案
    wb = openpyxl.Workbook()
    
    # 第一個工作表：裝置掃描記錄
    ws1 = wb.active          # active 是預設的第一個工作表
    ws1.title = "裝置掃描記錄"
    ws1.append(["ID", "IP位址", "MAC位址", "狀態", "掃描時間"])  # 寫入標題列
    
    cursor.execute("SELECT * FROM devices ORDER BY scan_time DESC")
    for row in cursor.fetchall():
        ws1.append(list(row))  # 把每筆資料轉成 list 再寫入
    
    # 第二個工作表：資安警告記錄
    # wb.create_sheet() 新增一個工作表
    ws2 = wb.create_sheet(title="資安警告記錄")
    ws2.append(["ID", "警告類型", "說明", "IP位址", "警告時間"])
    
    cursor.execute("SELECT * FROM alerts ORDER BY alert_time DESC")
    for row in cursor.fetchall():
        ws2.append(list(row))
    
    # 用日期當檔名，避免覆蓋舊檔
    filename = f"網路監控報表_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    wb.save(filename)
    print(f"匯出成功！檔案名稱：{filename}")
    
    cursor.close()
    conn.close()

# 主選單
def main():
    while True:
        print("\n===== 網路安全監控系統 =====")
        print("1. 執行網路掃描")
        print("2. 查看裝置記錄")
        print("3. 查看資安警告")
        print("4. 匯出 Excel 報表")
        print("5. 離開")
        
        choice = input("請選擇功能（1-5）：")
        
        if choice == "1":
            # 呼叫 scanner.py 裡的函式執行掃描
            network = scanner.get_local_network()
            if network:
                devices = scanner.scan_network(network)
                scanner.show_scan_result(devices)
                scanner.save_devices(devices)
                scanner.check_new_devices(devices)
            else:
                print("無法取得網路資訊")
        
        elif choice == "2":
            show_devices()
        
        elif choice == "3":
            show_alerts()
        
        elif choice == "4":
            export_to_excel()
        
        elif choice == "5":
            print("已離開系統")
            break
        
        else:
            print("無效選項，請重新輸入")

main()