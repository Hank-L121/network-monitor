from dotenv import load_dotenv
import os

load_dotenv()
import mysql.connector

# 建立連線到 MySQL 伺服器
# 這裡還不指定資料庫，因為資料庫還不存在
conn = mysql.connector.connect(
    host="localhost",      # MySQL 伺服器位置，本機用 localhost
    user="root",           # MySQL 使用者名稱
    password=os.getenv("DB_PASSWORD")  
)

# cursor 是真正執行 SQL 指令的工具
# conn 是電話線，cursor 是嘴巴，說話（執行SQL）靠 cursor
cursor = conn.cursor()

# 建立資料庫，IF NOT EXISTS 避免重複執行時報錯
cursor.execute("CREATE DATABASE IF NOT EXISTS network_monitor_db")

# 切換到這個資料庫，之後所有操作都在這裡進行
cursor.execute("USE network_monitor_db")

# 建立 devices 資料表，記錄掃描到的網路裝置
cursor.execute("""
    CREATE TABLE IF NOT EXISTS devices (
        id INT AUTO_INCREMENT PRIMARY KEY,  -- 唯一編號，自動累加不用手動填
        ip VARCHAR(20) NOT NULL,            -- IP最長15字元，NOT NULL因為沒IP就沒意義
        mac VARCHAR(20),                    -- MAC位址，有時掃不到所以允許空白
        status VARCHAR(20),                 -- 裝置狀態，例如：線上、離線
        scan_time DATETIME                  -- 記錄這筆資料是什麼時間掃描到的
    )
""")
print("devices 資料表建立成功！")

# 建立 alerts 資料表，記錄異常警告事件
cursor.execute("""
    CREATE TABLE IF NOT EXISTS alerts (
        id INT AUTO_INCREMENT PRIMARY KEY,  -- 唯一編號，自動累加
        alert_type VARCHAR(50),             -- 警告類型，例如：新裝置、可疑Port
        description VARCHAR(255),           -- 警告詳細說明，給較長的255字元
        ip VARCHAR(20),                     -- 哪個IP觸發了警告
        alert_time DATETIME                 -- 警告發生的時間
    )
""")
print("alerts 資料表建立成功！")

# 確認所有操作寫入資料庫，少了這行變更不會生效
conn.commit()

# 關閉 cursor 和連線，釋放資源，養成好習慣
cursor.close()
conn.close()