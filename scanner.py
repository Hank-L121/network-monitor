from dotenv import load_dotenv
import os

load_dotenv()
import scapy.all as scapy  # 用來發送網路封包和掃描網路
import psutil              # 用來讀取系統資訊，包含網路介面
import mysql.connector     # 用來連接 MySQL 資料庫
import socket              # 用來判斷 IPv4 位址，比 scapy.conf.AF_INET 更通用
import ipaddress           # 用來把 IP 和子網路遮罩轉換成網路範圍
import subprocess
from datetime import datetime  # 用來取得當前時間

# 建立資料庫連線的函式，之後每個功能都呼叫這個，不用重複寫連線程式碼
def get_connection():
    return mysql.connector.connect(
        host="localhost",      # MySQL 伺服器位置，本機用 localhost
        user="root",           # MySQL 使用者名稱
        password=os.getenv("DB_PASSWORD"),  
        database="network_monitor_db"  # 指定使用的資料庫
    )

# 取得本機的區域網路 IP 範圍
# 例如你的 IP 是 192.168.0.149，這個函式會回傳 192.168.0.0/24
# /24 代表掃描 192.168.0.1 ~ 192.168.0.254 整個區段
def get_local_network():
    # psutil.net_if_addrs() 取得電腦上所有網路介面的資訊
    # 例如 Wi-Fi、乙太網路、藍牙等
    interfaces = psutil.net_if_addrs()
    
    for interface_name, addresses in interfaces.items():
        for addr in addresses:
            # socket.AF_INET 代表 IPv4 位址（例如 192.168.0.149）
            if addr.family == socket.AF_INET:
                ip = addr.address      # 取得 IP 位址
                netmask = addr.netmask # 取得子網路遮罩（例如 255.255.255.0）
                
                # 排除兩種不是真正區網的 IP：
                # 127.x.x.x 是本機迴路位址，只有自己電腦看得到
                # 169.254.x.x 是 Windows 找不到 DHCP 時自動產生的備用 IP
                if ip.startswith("127.") or ip.startswith("169.254."):
                    continue  # 跳過這個，繼續找下一個介面
                
                # ipaddress.IPv4Network 把 IP 和子網路遮罩轉換成網路範圍
                # strict=False 允許 IP 不是網路位址（例如 192.168.0.149 而不是 192.168.0.0）
                network = ipaddress.IPv4Network(f"{ip}/{netmask}", strict=False)
                print(f"偵測到網路介面：{interface_name}，IP：{ip}")
                return str(network)  # 回傳格式像 192.168.0.0/24
    
    return None  # 如果找不到合適的介面就回傳 None

# 掃描區域網路內的所有裝置
# 改用 ping 方式，比 ARP 在 Windows 上更穩定
def scan_network(network):
    print(f"\n開始掃描網路：{network}")
    
    # ipaddress.IPv4Network 把網路範圍字串轉成可以迭代的物件
    # hosts() 回傳這個網段內所有可用的 IP（排除網路位址和廣播位址）
    net = ipaddress.IPv4Network(network)
    
    devices = []
    
    for ip in net.hosts():  # 逐一對每個 IP 發送 ping
        ip_str = str(ip)
        
        # subprocess.run() 執行系統指令
        # ping -n 1 代表只 ping 一次，-w 500 代表等待500毫秒
        # stdout 和 stderr 導向 DEVNULL 代表不顯示輸出
        result = subprocess.run(
            ["ping", "-n", "1", "-w", "500", ip_str],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        
        if result.returncode == 0:
            # returncode 是 0 代表 ping 成功，裝置在線
            devices.append({
                "ip": ip_str,
                "mac": "N/A"  # ping 無法取得 MAC，先填 N/A
            })
            print(f"發現裝置：{ip_str}")
    
    return devices

# 把掃描結果存入資料庫
def save_devices(devices):
    conn = get_connection()
    cursor = conn.cursor()
    
    # 取得現在時間，所有這次掃描的裝置都用同一個時間戳記
    scan_time = datetime.now()
    
    for device in devices:
        # 每個掃描到的裝置寫入一筆資料到 devices 資料表
        sql = """
            INSERT INTO devices (ip, mac, status, scan_time)
            VALUES (%s, %s, %s, %s)
        """
        # "線上" 因為能回應 ARP 就代表裝置在線
        cursor.execute(sql, (device["ip"], device["mac"], "線上", scan_time))
    
    conn.commit()  # 確認所有資料寫入資料庫
    print(f"已儲存 {len(devices)} 筆裝置資料到資料庫")
    
    cursor.close()
    conn.close()

# 檢查是否有新裝置出現（資安警告的核心邏輯）
# 做法：把這次掃描到的 IP 跟資料庫裡已知的 IP 比較
# 如果出現資料庫沒有記錄過的 IP，代表有新裝置連進來，記錄警告
def check_new_devices(current_devices):
    conn = get_connection()
    cursor = conn.cursor()
    
    # 查詢資料庫裡所有已知的 IP
    # DISTINCT 代表去除重複，只取不同的 IP 值
    cursor.execute("SELECT DISTINCT ip FROM devices")
    
    # 用集合 (set) 儲存已知 IP
    # 集合的特性是查詢速度快，適合用來做比對
    # {row[0] for row in cursor.fetchall()} 是集合生成式，把查詢結果轉成集合
    known_ips = {row[0] for row in cursor.fetchall()}
    
    alert_time = datetime.now()  # 記錄警告發生的時間
    new_device_count = 0         # 計算這次發現幾個新裝置
    
    for device in current_devices:
        if device["ip"] not in known_ips:
            # 這個 IP 在資料庫裡沒有記錄過，是新裝置
            new_device_count += 1
            
            # 把警告寫入 alerts 資料表
            sql = """
                INSERT INTO alerts (alert_type, description, ip, alert_time)
                VALUES (%s, %s, %s, %s)
            """
            description = f"偵測到新裝置，MAC：{device['mac']}"
            cursor.execute(sql, ("新裝置", description, device["ip"], alert_time))
            print(f"⚠️  警告：偵測到新裝置 IP={device['ip']} MAC={device['mac']}")
    
    if new_device_count == 0:
        print("✅ 未偵測到新裝置，網路狀態正常")
    
    conn.commit()
    cursor.close()
    conn.close()

# 在終端機顯示這次掃描結果
def show_scan_result(devices):
    if not devices:
        # list 是空的代表沒有掃描到任何裝置
        print("未掃描到任何裝置")
        return  # 直接結束這個函式，不往下執行
    
    print(f"\n===== 掃描結果：共 {len(devices)} 台裝置 =====")
    
    # enumerate(devices, 1) 讓迴圈同時取得編號和內容，從 1 開始編號
    for i, device in enumerate(devices, 1):
        print(f"{i}. IP：{device['ip']} | MAC：{device['mac']}")

# 主程式：把所有函式串起來，依序執行
def main():
    print("===== 網路安全監控系統 =====")
    
    # 第一步：取得本機區網範圍
    network = get_local_network()
    if not network:
        # 如果回傳 None 代表找不到網路介面，結束程式
        print("無法取得網路資訊，請確認網路連線")
        return
    
    # 第二步：完整掃描
    devices = scan_network(network)
    
    # 第三步：在終端機顯示掃描結果
    show_scan_result(devices)
    
    # 第四步：把掃描結果存入資料庫
    save_devices(devices)
    
    # 第五步：比對新裝置，產生資安警告
    check_new_devices(devices)