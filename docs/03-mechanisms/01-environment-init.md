# 機制 01：環境初始化 (Stage 1)

**文件說明**：說明搶票自動化系統的環境初始化機制，包含設定載入、瀏覽器啟動與網路封鎖
**最後更新**：2026-11-14

---

## 概述

環境初始化是整個自動化購票系統的第一個階段。系統透過 `cli()` → `main()` 進入點，依序完成：設定載入、輸出路由器安裝、瀏覽器啟動、網路封鎖、前往首頁並注入 Cookie、視窗調整、OCR 初始化。

**核心目標**：建立穩定的 ZenDriver 瀏覽器環境，確保後續階段可順利運作。

**優先度**：🔴 P1 - 核心流程，必須完成

---

## 機制流程

### 1. 程式進入點與設定載入

#### 1.1 CLI 參數解析

`cli()` 使用 `argparse` 解析命令列參數，支援以下覆寫項：

| 參數 | 用途 | 範例 |
|------|------|------|
| `--input` | 指定 settings.json 路徑 | `--input src/settings.json` |
| `--instance` | 多開時的實例名稱（未指定時取 `--input` 的檔名） | `--instance acc2` |
| `--homepage` | 覆寫首頁 URL | `--homepage https://tixcraft.com/...` |
| `--ticket_number` | 覆寫票數 | `--ticket_number 2` |
| `--headless` | 無頭模式 | `--headless True` |
| `--browser` | 瀏覽器型別（目前啟動時固定使用 Chrome） | `--browser chrome` |
| `--window_size` | 覆寫視窗大小 | `--window_size 1024,768` |
| `--proxy_server` | 覆寫代理伺服器 | `--proxy_server 127.0.0.1:8080` |
| `--date_auto_select_mode`、`--date_keyword` | 覆寫日期排序方式與日期關鍵字 | `--date_keyword "\"11/16\""` |
| `--area_auto_select_mode`、`--area_keyword` | 覆寫區域排序方式與區域關鍵字 | `--area_keyword "\"VIP\""` |
| `--mcp_debug` | MCP 除錯模式 | `--mcp_debug 9222` |
| `--mcp_connect` | 連線既有 Chrome | `--mcp_connect 9222` |

`cli()` 最終呼叫 `asyncio.run(main(args))` 啟動非同步主流程。

#### 1.2 設定檔載入

`get_config_dict(args)` 負責：

1. 讀取 `settings.json` 並以 `json.load()` 解析
2. 呼叫 `settings.migrate_config()` 進行版本遷移
3. 將 CLI 參數覆寫至 `config_dict` 對應路徑
4. 特殊處理：headless 模式且有填拓元 Cookie（`accounts.tixcraft_sid`）時，自動啟用 OCR 與 OCR 自動送出

**實作位置**：`src/nodriver_common.py`（get_config_dict）

### 2. 瀏覽器啟動

#### 2.1 Chrome 可用性檢查

`get_extension_config()` 在啟動前先呼叫 `chrome_downloader.ensure_chrome_available()` 確認 Chrome 是否可用。

若系統未安裝 Chrome，嘗試自動下載；下載失敗則丟出 `FileNotFoundError`。

#### 2.2 ZenDriver 瀏覽器參數

`get_nodriver_browser_args()` 回傳經過 Cloudflare 驗證的啟動參數清單：

**核心參數**（約 30 項）：
- 效能最佳化：`--disable-animations`, `--disable-background-networking`, `--disable-smooth-scrolling`
- 隱私保護：`--disable-sync`, `--disable-translate`, `--no-pings`
- 穩定性：`--disable-breakpad`, `--disable-component-update`, `--disable-dev-shm-usage`
- 語系設定：`--lang=zh-TW`
- 反偵測：`--no-first-run`, `--no-default-browser-check`

**專家模式**（`CLOUDFLARE_ENABLE_EXPERT_MODE = False`，定義於 `src/nodriver_common.py`）：
啟用時額外加入 `--no-sandbox` 與 `--disable-web-security`，可增強繞過能力但提高被偵測風險。

**實作位置**：`src/nodriver_common.py`（get_nodriver_browser_args）

#### 2.3 Config 組裝與瀏覽器啟動

`get_extension_config()`（`src/nodriver_common.py`）組裝 `zendriver.Config` 物件，支援三種模式：

| 模式 | 觸發條件 | 行為 |
|------|---------|------|
| MCP Connect | `--mcp_connect` | 連線既有 Chrome，不啟動新瀏覽器 |
| MCP Debug | `--mcp_debug` | 正常啟動，事後輸出實際 CDP port |
| 一般模式 | 預設 | 自動啟動 Chrome 並管理生命週期 |

`main()` 中的啟動流程：

1. `get_extension_config()` → 組裝 Config
2. `nodriver_overwrite_prefs(conf)` → 覆寫 Chrome Preferences（關閉密碼管理、通知、翻譯等）
3. `driver = await uc.start(conf)` → 啟動瀏覽器
4. `nodrver_block_urls()` → 在初始分頁啟用網路封鎖
5. `nodriver_goto_homepage()` → 導航至首頁並注入 Cookie
6. `nodriver_resize_window()` → 調整視窗大小（headless 模式下略過）

**順序很重要**：網路封鎖要在前往首頁**之前**啟用，首頁的追蹤腳本才不會在封鎖生效前載入。只有在瀏覽器沒有初始分頁時，才會改在前往首頁之後對新分頁啟用封鎖。前往首頁失敗時程式直接結束。

**實作位置**：`src/nodriver_tixcraft.py`（`main`、`nodriver_goto_homepage`、`nodrver_block_urls`）；`get_extension_config` / `nodriver_overwrite_prefs` / `nodriver_resize_window` 位於 `src/nodriver_common.py`

### 3. 網路封鎖清單

`nodrver_block_urls()` 透過 CDP `network.set_blocked_ur_ls()` 封鎖不必要的網路請求，分為三類：

**追蹤與分析腳本**（永遠封鎖）：
- Google Analytics / Tag Manager / Syndication
- Facebook Pixel（不影響 FB 登入）
- Rollbar、Smartlook、Appier 等第三方追蹤
- Twitter / YouTube 嵌入
- 客服聊天元件、LINE Tag、Dcard／TikTok 等廣告追蹤

**操作錄製類追蹤**（依首頁平台決定）：
- Clarity（`clarity.ms`）與 Hotjar：首頁**不是**遠大（TicketPlus）時才封鎖
- 首頁是遠大時不封鎖：遠大的伺服器端偵測需要真實的 Clarity 回報，封鎖後會拿到假的工作階段資料。判斷依據是設定的 `homepage`，不是目前所在的網址

**平台廣告腳本**：
- Ticketmaster: `adblock.js`, `ads.js`
- 注意：Cityline 的 `others.min.js` **不可封鎖**（購買按鈕依賴此檔案）

**選擇性封鎖**（由設定控制）：
- `hide_some_image` 啟用時：封鎖字型檔案（woff/ttf）、活動圖片、favicon
- `block_facebook_network` 啟用時：封鎖所有 facebook.com 與 fbcdn.net 請求

**實作位置**：`src/nodriver_tixcraft.py`（nodrver_block_urls）

### 4. 暫停機制

系統透過 `MAXBOT_INT28_IDLE.txt` 檔案實作暫停：

- `check_and_handle_pause()`（`src/nodriver_common.py`）：檢查暫停檔案是否存在
- 檔案存在 → 主迴圈跳過所有平台邏輯，僅執行 KKTIX 暫停登入
- 檔案刪除 → 自動恢復執行

**進階暫停輔助函式**（`src/nodriver_common.py`）：
- `sleep_with_pause_check()`、`asyncio_sleep_with_pause_check()` — 延遲前檢查暫停（只在開始前檢查一次）
- `wait_before_reload()` — 重新整理前的等待，每 0.5 秒檢查一次暫停與停止
- `evaluate_with_pause_check()` — JS 執行前檢查暫停

停止則由 `check_and_handle_quit()` 檢查停止檔（`MAXBOT_INT28_QUIT.txt`），主迴圈偵測到後關閉瀏覽器並結束。

### 5. 設定熱更新

`reload_config()` 在主迴圈中持續監控設定檔的修改時間（以啟動時實際載入的檔案為準，使用 `--input` 時監控的是該檔案），當檔案變更時自動重新載入以下欄位：

**最上層**：`ticket_number`, `date_auto_select`, `area_auto_select`, `keyword_exclude`, `ocr_captcha`, `tixcraft`, `kktix`, `cityline`, `refresh_datetime`, `contact`, `date_auto_fallback`, `area_auto_fallback`

**`advanced` 底下**：`play_sound`, `disable_adjacent_seat`, `hide_some_image`, `auto_guess_options`, `user_guess_string`, `auto_reload_page_interval`, `verbose`, `tixcraft_soft_block_delay`, `idle_keyword`, `resume_keyword`, `idle_keyword_second`, `resume_keyword_second`, `discord_webhook_url`, `telegram_bot_token`, `telegram_chat_id`, `discount_code`, `log_to_file`, `log_dedupe_seconds`, `log_color`

不在清單內的設定（例如 `homepage`、`accounts`、`advanced.headless`）要重新啟動才會生效。完整說明見 [機制 14：設定熱更新](14-hot-reload.md)。

### 6. 輸出路由器與 OCR 初始化

`main()` 中的其他初始化：

- **輸出路由器**：`util.install_output_router()` 一律安裝，不論 `show_timestamp` 是否啟用。所有 `print()` 與 DebugLogger 的輸出都經過它：`show_timestamp` 只決定要不要加時間字首；多開時加上實例標籤、合併重複的行、遮蔽機密、上色與寫入記錄檔都由它處理
- **OCR 初始化**（`ocr_captcha.enable` 開啟時）：先由 `create_ocr_for_platform()` 選模型，拿不到才退回 `ddddocr` 內建模型並設定辨識範圍為小寫字母。選模型的順序：
  1. `ocr_captcha.use_universal` 關閉 → 不用通用模型，直接退回內建模型
  2. `ocr_captcha.path` 被改成預設以外的路徑 → 使用該路徑的模型
  3. 首頁是拓元、Indievox、Ticketmaster → 先試 `assets/model/tixcraft_tm`
  4. 其餘（或上一步的模型檔不存在）→ `assets/model/universal`
- **定時開搶閘門**：`check_refresh_datetime_gate()` 在指定時刻前阻擋所有平台搶票邏輯，時間到達後立即重載頁面並放行

---

## 故障排除

### Chrome 找不到
**症狀**：`FileNotFoundError: Could not find or download Chrome browser`
**原因**：系統未安裝 Chrome 且自動下載失敗
**解法**：手動安裝 Chrome，或檢查 `src/webdriver/` 目錄權限

### ZenDriver 連線失敗
**症狀**：`Failed to connect to browser`
**原因**：前一個瀏覽器實例未正確關閉、port 衝突
**解法**：關閉殘留的 Chrome 行程後重試

### 網路封鎖導致功能異常
**症狀**：特定平台按鈕無法點擊或頁面不完整
**原因**：封鎖清單誤擋了平台必要的腳本
**解法**：檢查 `nodrver_block_urls()` 中的清單，確認未封鎖必要資源

---

## 相關程式

| 檔案 | 內容 |
|------|------|
| `src/nodriver_tixcraft.py` | 主迴圈與 URL 路由（`cli()` / `main()` 進入點、`reload_config`、`nodrver_block_urls`） |
| `src/nodriver_common.py` | 共用瀏覽器基礎設施（Config 組裝、瀏覽器參數、暫停機制） |
| `src/settings.py` | 設定預設值與遷移邏輯 |
| `src/util.py` | 共用工具函式（`get_app_root` 等） |
| `src/chrome_downloader.py` | Chrome 自動下載 |
| `src/settings.json` | 使用者設定檔（不進版控） |

---

## 相關文件

- [機制 14：設定檔 Hot Reload (Stage 0)](14-hot-reload.md) — 搶票執行中即時修改設定，無需重新啟動程式
- [機制 17：多開實例（Multi-Instance）](17-multi-instance.md) — 同時執行多個搶票實例的隔離機制——實例識別、狀態目錄、暫停語意、heartbeat 儀表板與平台限制
- [機制 18：通用 OCR 模型選擇（跨階段）](18-universal-ocr-model.md) — 說明驗證碼 OCR 的雙模型（universal / tixcraft_tm）自訓練架構、依平台自動選模型的決策邏輯，以及找不到模型時回退官方 ddddocr 的機制
- [機制 03：頁面監控 (Stage 3)](03-page-monitoring.md) — 說明搶票系統的主迴圈結構、URL 路由分派與各平台頁面監控機制
