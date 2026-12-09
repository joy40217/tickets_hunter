# 專案架構概覽

**文件說明**：介紹 Tickets Hunter 專案的整體架構、核心程式模組與檔案組織結構
**目標受眾**：開發者。一般使用者請改看 [guide/](../../guide/README.md)
**最後更新**：2026-12-10

---

> **專案**：Tickets Hunter - 多平台搶票自動化系統

## 專案概述

Tickets Hunter 是一個多平台搶票自動化系統，支援台灣及海外（港澳、新加坡、澳洲）主要售票平台，採用 ZenDriver First 開發策略，提供強大的反偵測能力與自動化購票功能。

### 主要特色
- **多平台支援**：支援 17 個售票平台（另有 Urbtix 列在設定選單中，但尚未實作）
- **反偵測能力**：ZenDriver 引擎提供最強反偵測（zendriver 是 nodriver 的活躍 fork，支援 Chrome 145+）
- **智慧選擇**：支援 AND/OR 邏輯關鍵字篩選
- **OCR 驗證碼**：自動辨識與填寫驗證碼
- **設定驅動**：所有行為透過 settings.json 控制

---

## 主程式架構

### 核心程式
| 檔案 | 說明 | 維護狀態 |
|------|------|----------|
| `nodriver_tixcraft.py` | ZenDriver 反偵測引擎（**推薦**） | 積極開發 |
| `settings.json` | 主設定檔 | 持續更新 |
| `settings.py` | 網頁設定介面 | 持續更新 |

### 平台函式命名規範
```
nodriver_[平台名]_main()     - NoDriver 版本主控制器
nodriver_[平台名]_[功能]()   - NoDriver 版本功能函式
```

**範例**：
- `nodriver_tixcraft_main()` - TixCraft NoDriver 主函式
- `nodriver_kktix_main()` - KKTIX NoDriver 主函式
- `nodriver_ibon_main()` - iBon NoDriver 主函式

### Debug 除錯配置
```python
debug = util.create_debug_logger(config_dict)
debug.log("[TAG] message")
```
啟用方式：設定介面 → 進階設定 → 輸出除錯訊息（`advanced.verbose`）
時間戳記顯示：設定介面 → 進階設定 → 顯示時間戳（`advanced.show_timestamp`）

---

## 平台支援狀態

各平台在 12 階段的實作狀態見 [函式結構分析與平台索引](../02-development/structure.md#平台實作狀態)，這裡只列有哪些平台，不另外列完成度。

### 已有實作（17 個平台）

| 平台 | 說明 |
|------|------|
| **TixCraft 拓元** | Tixcraft Family 成員 |
| **Teamear 添翼** | Tixcraft Family 成員 |
| **Indievox 獨立音樂** | Tixcraft Family 成員 |
| **KKTIX** | 台灣主流平台 |
| **TicketPlus 遠大** | 台灣主流平台 |
| **iBon** | 台灣主流平台（Shadow DOM） |
| **KHAM 寬宏** | 年代/寬宏系統 |
| **年代售票** | 年代/寬宏系統 |
| **UDN 售票** | 年代/寬宏系統 |
| **Ticketmaster SG** | 新加坡，與拓元共用 `tixcraft.py` |
| **HK Ticketing** | 香港平台 |
| **澳門銀河** | 與 HK Ticketing 共用 `hkticketing.py` |
| **Ticketek** | 澳洲，與 HK Ticketing 共用 `hkticketing.py` |
| **FamiTicket** | 全家網票務 |
| **FunOne** | 台灣平台 |
| **Cityline** | 香港平台 |
| **FANSI GO** | 台灣平台 |

另外，**中職售票**（中信兄弟／味全龍／富邦悍將，以及同系統的籃球隊中信特攻／富邦勇士）使用寬宏 UTK 系統的 RWD 版，併入 `kham.py`，算在寬宏系統內，不另計平台數。目前尚未真站實測，只有中信特攻的頁面選擇器在未登入狀態下比對過。

### 未實作（1 個平台）
| 平台 | 說明 |
|------|------|
| **Urbtix** | 設定介面的首頁選單選得到，但主迴圈沒有對應的處理，選了不會動作 |

---

## 瀏覽器驅動

**遵循憲法第 I 條 ZenDriver First 原則**

搶票程式固定使用 ZenDriver（nodriver 的活躍 fork）驅動 Chrome，沒有其他模式可以選擇。

- **要求**：Python 3.11（建議 3.11.9），async/await
- **備注**：`settings.json` 裡的 `webdriver_type` 是舊版留下的欄位，目前程式不會讀取

---

## 系統架構圖

```
                    ┌─────────────────────────────────────┐
                    │          settings.json               │
                    │           (配置管理)                  │
                    └─────────────────────────────────────┘
                                     │
              ┌──────────────────────┼──────────────────────┐
              │                                             │
              ▼                                             ▼
    ┌─────────────────┐                        ┌─────────────────┐
    │   ZenDriver     │                        │     Chrome      │
    │  (推薦/優先)     │                        │   (維護模式)     │
    └─────────────────┘                        └─────────────────┘
              │                                             │
              └──────────────────────┼──────────────────────┘
                                     │
                    ┌─────────────────────────────────────┐
                    │       Tickets Hunter 主程式          │
                    │      (nodriver_tixcraft.py)         │
                    └─────────────────────────────────────┘
                                     │
    ┌────────────┬────────────┬──────┼──────┬────────────┬────────────┐
    │            │            │      │      │            │            │
    ▼            ▼            ▼      ▼      ▼            ▼            ▼
┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
│TixCraft│ │ KKTIX  │ │  iBon  │ │Ticket+ │ │  KHAM  │ │HKTicket│ │  其他  │
│  拓元   │ │        │ │        │ │  遠大  │ │  寬宏  │ │ 快達票 │ │  平台  │
└────────┘ └────────┘ └────────┘ └────────┘ └────────┘ └────────┘ └────────┘
```

---

## 目錄結構

```
tickets_hunter/
├── src/                          # 原始碼目錄
│   ├── nodriver_tixcraft.py      # 主程式（路由 + 主迴圈）⭐
│   ├── nodriver_common.py        # 共用瀏覽器基礎設施
│   ├── settings.py               # 設定 CRUD + Web Server
│   ├── util.py                   # 共用工具函式
│   ├── platforms/                # 各平台邏輯模組
│   │   ├── tixcraft.py           # TixCraft / Teamear / Indievox
│   │   ├── kktix.py              # KKTIX
│   │   ├── ticketplus.py         # TicketPlus
│   │   ├── ibon.py               # iBon
│   │   ├── kham.py               # KHAM / 年代 / UDN / 中職售票
│   │   ├── famiticket.py         # FamiTicket
│   │   ├── funone.py             # FunOne
│   │   ├── cityline.py           # Cityline
│   │   ├── hkticketing.py        # HK Ticketing
│   │   └── fansigo.py            # FANSI GO
│   ├── assets/                   # 靜態資源
│   │   ├── model/                # OCR 模型（通用 + 平台專用）
│   │   └── sounds/               # 通知音效
│   └── www/                      # 網頁設定介面
│       ├── settings.html
│       └── settings.js
├── tests/                        # 測試目錄（維護者另行維護，公開庫不含）
│   ├── unit/                     # util.py 純函式單元測試
│   ├── integration/              # 整合測試（含平台選擇器）
│   ├── platform_logic/           # 平台邏輯測試
│   └── stages/                   # 12 階段測試
├── tools/                        # 開發工具
│   └── captcha_trainer/          # OCR 驗證碼訓練工具
├── build_scripts/                # 打包設定
│   └── nodriver_tixcraft.spec    # PyInstaller 設定
├── guide/                        # 使用者操作指南
├── docs/                         # 開發文件
│   ├── 01-getting-started/       # 入門指南
│   ├── 02-development/           # 開發指南
│   ├── 03-mechanisms/            # 機制說明
│   ├── 04-implementation/        # 實作參考
│   ├── 06-api-reference/         # API 參考
│   └── 07-deployment/            # 部署指南
├── CHANGELOG.md                  # 更新記錄
└── requirement.txt               # 套件依賴
```

---

## 開發環境需求

### Python 版本
| 版本 | 狀態 | 說明 |
|------|------|------|
| Python 3.10 | 不支援 | Pillow 13、tornado 6.6 需要 3.11 以上 |
| **Python 3.11** | 推薦 | 完整支援 |
| **Python 3.12** | 可能支援 | 部分套件相容性待驗證 |
| Python 3.13+ | 不支援 | ddddocr 不相容 |

### 必要套件
| 套件 | 說明 | 重要性 |
|------|------|--------|
| `zendriver` | 進階反偵測引擎（nodriver 的活躍 fork） | 核心 |
| `ddddocr` | OCR 驗證碼辨識 | 選用 |
| `onnxruntime` | 通用 OCR 模型推論 | 核心 |
| `requests` | HTTP 請求處理 | 核心 |
| `tornado` | 設定介面 Web Server | 核心 |

### 瀏覽器支援
- Chrome/Chromium 90+（建議使用最新穩定版）
- 自動下載對應 ChromeDriver 版本

---

## 檔案存取規則

### 允許存取
- `*.py` - 所有 Python 程式檔案
- `settings.json` - 主設定檔
- `/www/**` - 網頁介面相關檔案
- `/docs/**` - 文件目錄

### 禁止存取
- `/node_modules/` - Node.js 依賴包
- `/.git/` - Git 版本控制
- `*.log` - 記錄檔案
- `*.tmp` - 暫存檔案
- `/webdriver/*/data/**` - 瀏覽器擴充套件內部資料

---

## 文件架構關聯圖

```
ticket_automation_standard.md  ← 定義標準架構（12 階段功能模組）
    ↓
structure.md  ← 平台實作分析（函式索引 + 各階段的實作狀態）
    ↓
development_guide.md  ← 開發規範指南（檢查清單 + 拆分原則）
```

---

## 核心原則（憲法速記）

| 原則 | 關鍵字 | 說明 |
|------|--------|------|
| **I. ZenDriver First** | 技術優先順序 | ZenDriver > Chrome（維護模式） |
| **II. 資料結構優先** | 設計先行 | 結構決定一切 |
| **III. 三問法則** | 決策守門 | 核心？簡單？相容？ |
| **IV. 單一職責** | 函式設計 | 小函式組合 |
| **V. 設定驅動** | 使用者友善 | settings.json 控制所有行為 |

**完整設計原則**：詳見專案內部文件

---

## 相關文件

- [安裝與環境設定](setup.md) — 引導開發者完成 Tickets Hunter 環境設定、依賴套件安裝與開發環境準備
- [搶票自動化標準功能定義](../02-development/ticket_automation_standard.md) — 定義完整搶票程式的 12 階段標準架構、功能模組拆分規範與開發評估標準
- [函式結構分析與平台索引](../02-development/structure.md) — 提供 Tickets Hunter 專案的模組結構、核心函式索引、平台實作分析與各階段的實作狀態
- [程式開發規範指南](../02-development/development_guide.md) — 定義 Tickets Hunter 專案的開發規範、WebDriver 除錯流程、程式碼風格標準與最佳實踐
