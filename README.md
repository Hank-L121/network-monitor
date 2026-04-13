# 網路安全監控系統

## 專案簡介
本系統模擬企業 MIS 部門日常網路維運與資安監控需求，
使用 Python 自動掃描區域網路內的連線裝置，
偵測未知裝置並產生資安警告，所有記錄存入 MySQL 資料庫，
並支援匯出 Excel 報表，適用於中小型企業的網路資產管理與異常偵測。

## 使用技術
- **語言**：Python 3.9
- **資料庫**：MySQL 8.0
- **套件**：scapy、psutil、mysql-connector-python、openpyxl
- **工具**：VS Code、Npcap

## 功能說明
| 功能 | 說明 |
|------|------|
| 網路掃描 | 自動偵測本機區網範圍，用 ping 掃描所有在線裝置 |
| 裝置記錄 | 每次掃描結果存入 MySQL，可查詢歷史記錄 |
| 資安警告 | 比對歷史記錄，偵測到新裝置自動產生警告 |
| 查看記錄 | 查詢裝置掃描記錄與資安警告記錄 |
| 匯出報表 | 將掃描記錄與警告記錄匯出為 Excel，檔名含時間戳記 |

## 資料庫結構
資料庫名稱：`network_monitor_db`

資料表一：`devices`（裝置掃描記錄）

| 欄位 | 型別 | 說明 |
|------|------|------|
| id | INT, AUTO_INCREMENT | 唯一識別碼（主鍵） |
| ip | VARCHAR(20) | 裝置 IP 位址 |
| mac | VARCHAR(20) | 裝置 MAC 位址 |
| status | VARCHAR(20) | 裝置狀態（線上／離線） |
| scan_time | DATETIME | 掃描時間 |

資料表二：`alerts`（資安警告記錄）

| 欄位 | 型別 | 說明 |
|------|------|------|
| id | INT, AUTO_INCREMENT | 唯一識別碼（主鍵） |
| alert_type | VARCHAR(50) | 警告類型（例如：新裝置） |
| description | VARCHAR(255) | 警告詳細說明 |
| ip | VARCHAR(20) | 觸發警告的 IP 位址 |
| alert_time | DATETIME | 警告發生時間 |

## 執行方式
1. 確認已安裝 Python 3.9、MySQL 8.0、Npcap
2. 安裝相依套件：
```
pip install scapy psutil mysql-connector-python openpyxl
```
3. 執行資料庫初始化：
```
python setup_db.py
```
4. 啟動主程式（需以系統管理員身份執行）：
```
python main.py
```

## 資安應用情境
- 定期執行掃描，監控區網內的裝置變化
- 陌生裝置連入區網時自動產生警告記錄
- 透過歷史記錄追蹤網路裝置的上下線狀態
- 匯出報表供主管或資安人員審閱

## 學習重點
- Python 網路掃描（scapy、ping、subprocess）
- Python 系統資訊讀取（psutil）
- SQL CRUD 操作與 DISTINCT 查詢
- Python 模組化設計（scanner.py + main.py）
- Python 例外處理與輸入驗證
- Python 產生多工作表 Excel 報表（openpyxl）

## 開發者
李柏翰 ／ LEE PO-HAN