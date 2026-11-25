# Debug Logger 統一規格書

**文件說明**：定義 DebugLogger 的時間戳格式、類別架構與全專案遷移規則（v3.2）
**最後更新**：2026-11-26

> v3.2 新增輸出等級、重複訊息合併與記錄檔，見[第 13 節](#13-v32-輸出等級重複合併與記錄檔)。第 3、10 節的程式碼是 v3.1 當時的樣子，現況以第 13 節為準。

---

## 1. 需求摘要

### 1.1 問題

目前除錯訊息（`advanced.verbose` 啟用時）沒有時間戳，無法追蹤事件時間差異。全專案有 ~1300 處 `if show_debug_message: print(...)` 分散在各處，缺乏統一管理。

### 1.2 目標

建立統一的 `DebugLogger` 工具類，自動加時間戳 `[HH:MM:SS]`，漸進式替換全專案 debug print。

### 1.3 決策紀錄

| 項目 | 決策 | 原因 |
|------|------|------|
| 時間格式 | `[HH:MM:SS]` | 搶票情境秒級足夠，簡潔 |
| 替換範圍 | 僅受 `show_debug_message` 保護的 ~1300 處 | 無保護的 print 保持原樣 |
| 寫死值的處理 | 5 種模式全部統一：util.py 10 函式 + nodriver 11 參數 + 13 處函式內寫死 | 消除不一致 |
| 多行處理 | 每次 `debug.log()` 都加時間戳 | API 簡潔、每行可獨立追蹤 |
| 架構方案 | 方案 C：DebugLogger 類放 util.py | 不新增檔案、簡潔 API |
| **[v3.0] 設定分離** | `verbose` 和 `show_timestamp` 為兩個獨立開關 | 時間戳可用於所有輸出，不限 debug |
| **[v3.0] 全域時間戳** | `show_timestamp` 啟用時所有 print 都加時間戳 | 入口覆寫 print 實作，零改動 |

---

## 2. 現狀分析

### 2.1 資料統計

| 項目 | 數量 |
|------|------|
| 全專案 `print()` 總數 | ~2018 |
| `if show_debug_message:` 保護的 print | ~1300 |
| 無保護的 print（不在本次範圍） | ~600 |
| `nodriver_tixcraft.py` 中的 debug print | ~1268 |
| `util.py` 中的 debug print | ~35 |
| 帶字首標籤的 print（如 `[KKTIX]`） | ~111 |
| 多行 print 區塊（2+ prints 同一 if） | 75 |
| 巢狀條件（業務邏輯 + debug 混合） | 56 |
| 條件組合（or/and 指派） | 3 |
| **模式 2**：util.py True/False 配對（開發者切換） | 10 函式 |
| **模式 3**：函式參數預設值（`show_debug_message=True/False`） | 11 函式 |
| **模式 4**：nodriver 函式內寫死 | 13 處 |
| 使用 `show_debug` 變數名（非 `show_debug_message`） | 2 函式 |
| print 多位置參數如 `print("key:", value)` | 82 |

### 2.2 現有指派模式（5 種）

```python
# 模式 1：從 config 讀取（標準，最常見）
show_debug_message = util.get_debug_mode(config_dict)

# 模式 2：寫死的 True/False 配對（util.py 開發者切換）
show_debug_message = True    # debug.
show_debug_message = False   # online

# 模式 3：函式參數預設值 + config 覆蓋（nodriver fami 系列）
async def nodriver_fami_login(tab, config_dict, show_debug_message=True):
    if config_dict["advanced"].get("verbose", False):
        show_debug_message = True

# 模式 4：函式內寫死（nodriver 各平台）
show_debug_message = False               # 靜默模式
show_debug_message = True                # 永遠開啟（開發中）
show_debug_message = False               # 從 config 讀取
if config_dict:
    show_debug_message = config_dict.get("advanced", {}).get("verbose", False)

# 模式 5：條件組合（3 處）
# A. Cloudflare bypass + 模式覆蓋（handle_cloudflare_challenge）
show_debug_message = (config_dict["advanced"]["verbose"] or
                     CLOUDFLARE_BYPASS_MODE == "debug")
if CLOUDFLARE_BYPASS_MODE == "auto":
    show_debug_message = False

# B. force_show_debug 參數
show_debug_message = config_dict["advanced"].get("verbose", False) or force_show_debug

# C. 三重 AND
if show_debug_message and is_in_queue and force_show_debug:
```

### 2.3 寫死值完整清單

#### 模式 2：util.py True/False 配對（10 處）

開發者的「手動開關」——開發時改 `True` 除錯，上線前改回 `False`。
實際效果：**永遠等於 False**（因為第二行覆蓋第一行）。

| # | 函式名 | 設計意圖 |
|---|--------|----------|
| 1 | `guess_answer_list_from_multi_options` | 多選項猜答案 |
| 2 | `get_offical_hint_string_from_symbol` | 官方提示解析 |
| 3 | `guess_answer_list_from_hint` | 從提示猜答案 |
| 4 | `get_answer_list_by_question` | 題目解析 |
| 5 | `get_matched_blocks_by_keyword_item_set` | 關鍵字區塊配對 |
| 6 | `guess_tixcraft_question` | 拓元驗證碼猜測 |
| 7 | `kktix_get_web_datetime` | KKTIX 日期解析 |
| 8 | `get_answer_string_from_web_date` | 從網頁日期推答案 |
| 9 | `get_answer_string_from_web_time` | 從網頁時間推答案 |
| 10 | `get_answer_list_from_question_string` | 核心樞紐：題目字串解析 |

**特殊**：#5 `get_matched_blocks_by_keyword_item_set` 已有 `config_dict` 參數，且函式內有 `if config_dict["advanced"]["verbose"]: show_debug_message = True` 邏輯，是唯一已正確讀取設定的函式。

#### 模式 3：nodriver 函式參數預設值（10 處）

函式簽名帶 `show_debug_message` 參數，內部又用 `config_dict` 覆蓋。
效果：**參數預設值被覆蓋，實際由 config 控制**。參數是冗餘的。

| # | 函式名 | 預設值 | 有 config_dict |
|---|--------|--------|---------------|
| 1 | `nodriver_check_checkbox_enhanced` | `False` | 無（純參數控制） |
| 2 | `nodriver_kktix_check_ticket_page_status` | `False` | 無（純參數控制） |
| 3 | `check_kktix_got_ticket` | `False` | 有（但未覆蓋） |
| 4 | `nodriver_fami_login` | `True` | 有（會覆蓋） |
| 5 | `nodriver_fami_activity` | `True` | 有（會覆蓋） |
| 6 | `nodriver_fami_verify` | `True` | 有（會覆蓋） |
| 7 | `nodriver_fami_date_auto_select` | `True` | 有（會覆蓋） |
| 8 | `nodriver_fami_area_auto_select` | `True` | 有（會覆蓋） |
| 9 | `nodriver_fami_date_to_area` | `True` | 有（會覆蓋） |
| 10 | `nodriver_fami_ticket_select` | `True` | 有（會覆蓋） |
| 11 | `nodriver_fami_home_auto_select` | `True` | 有（會覆蓋） |

**分類**：
- #1, #2：無 config_dict，純靠呼叫端傳參 → 改為接收 `config_dict` 或 `enabled`
- #3：有 config_dict 但未用於覆蓋 → 移除參數，改用 config
- #4-#11（fami 系列）：已有 config_dict 且會覆蓋 → 移除 `show_debug_message` 參數

#### 模式 4：nodriver 函式內寫死（12 處）

函式內部直接寫死 `show_debug_message = True/False`。

| # | 函式名 | 寫死的值 | 設計意圖 | 轉換方式 |
|---|--------|----------|----------|----------|
| 1 | `handle_cloudflare_challenge` | `False` | auto 模式靜默 | 見模式 5-A |
| 2 | `nodriver_tixcraft_get_ocr_answer` | `False` | OCR 靜默（效能考量） | `enabled=False` |
| 3 | `nodriver_kham_login` | `True` | 開發中永遠開啟 | `config_dict` |
| 4 | `nodriver_hkticketing_login` | `True` | 開發中永遠開啟 | `config_dict` |
| 5 | `nodriver_hkticketing_date_buy_button_press` | `False` → config | 已正確讀取 config | 直接替換 |
| 6 | `nodriver_hkticketing_ticket_delivery_option` | `False` → config | 已正確讀取 config | 直接替換 |
| 7 | `nodriver_hkticketing_next_button_press` | `False` → config | 已正確讀取 config | 直接替換 |
| 8 | `nodriver_hkticketing_go_to_payment` | `False` → config | 已正確讀取 config | 直接替換 |
| 9 | `nodriver_hkticketing_type02_clear_session` | `False` → config | 已正確讀取 config | 直接替換 |
| 10 | `nodriver_hkticketing_type02_check_traffic_overload` | `False` → config | 已正確讀取 config | 直接替換 |
| 11 | `nodriver_hkticketing_type02_dismiss_modal` | `False` → config | 已正確讀取 config | 直接替換 |
| 12 | `nodriver_hkticketing_type02_event_page_buy_button` | `False` → config | 已正確讀取 config | 直接替換 |
| 13 | `nodriver_hkticketing_type02_next_button_press` | `False` → config | 已正確讀取 config | 直接替換 |

**分類**：
- #2：刻意靜默（OCR 高頻呼叫）→ 保持 `enabled=False`
- #3, #4：永遠開啟（開發中功能）→ 改為從 config_dict 讀取
- #5-#13：已有正確 config 讀取邏輯 → 直接替換為 DebugLogger

### 2.4 字首標籤清單

| 標籤 | 出現次數 | 用途 |
|------|----------|------|
| `[KKTIX]` / `[KKTIX AREA]` | 22+ | KKTIX 平台流程 |
| `[TICKETMASTER]` | 32+ | TicketMaster 平台 |
| `[CLOUDFLARE]` | 11+ | Cloudflare 驗證 |
| `[TIXCRAFT CAPTCHA]` | 10+ | 拓元 OCR 驗證碼 |
| `[FAMI]` | 20+ | 全家票券 |
| `[DATE SELECT]` | 8+ | 日期選擇 |
| `[AREA SELECT]` | 2+ | 區域選擇 |
| `[TIXCRAFT TICKET SELECT]` | 2+ | 票種選擇 |
| `[MCP DEBUG]` | 2 | MCP 除錯 |
| `[TOUR IBON]` | 4+ | ibon 票券 |
| `[FUNONE]` | 4+ | FunOne 平台 |
| `[KKTIX SOLD OUT]` | 1+ | 售罄偵測 |
| 無標籤（純 key-value） | ~800+ | 變數值輸出 |

---

## 3. 技術設計

### 3.1 DebugLogger 類

**位置**：`src/util.py`，在 `get_debug_mode()` 函式之後

```python
class DebugLogger:
    """
    Unified debug output. Timestamp controlled by show_timestamp setting.

    Behaves like print() for multiple arguments (space-joined, same line).
    DebugLogger 本身不加時間戳，時間戳由 show_timestamp + builtins.print 覆寫統一控制。

    Usage:
        debug = DebugLogger(config_dict)
        debug.log("[KKTIX] Starting process")
        debug.log("[KKTIX] key:", value)   # same line: [KKTIX] key: value
    """

    def __init__(self, config_dict=None, enabled=None):
        if enabled is not None:
            self.enabled = enabled
        elif config_dict:
            self.enabled = get_debug_mode(config_dict)
        else:
            self.enabled = False

    def log(self, *args):
        if not self.enabled or not args:
            return
        text = " ".join(str(a) for a in args)
        print(text)

def create_debug_logger(config_dict=None, enabled=None):
    """Create DebugLogger instance."""
    return DebugLogger(config_dict, enabled)
```

### 3.2 API 設計

| 方法 | 用途 | 範例 |
|------|------|------|
| `DebugLogger(config_dict)` | 建構子 | `debug = DebugLogger(config_dict)` |
| `DebugLogger(enabled=True)` | 強制啟用 | `debug = DebugLogger(enabled=cf_debug)` |
| `debug.log(*args)` | 輸出（加時間戳，同 print 行為） | `debug.log("[TAG] msg")` |
| `debug.log("key:", val)` | 多參數空格串接（同 print） | `debug.log("count:", 5)` |
| `create_debug_logger(config_dict)` | 便利建構函式 | `debug = util.create_debug_logger(config_dict)` |

### 3.3 關鍵 API 決策

> **[v2.0 修正] `log()` 多參數行為 = print() 行為**
>
> 原始設計：`log(msg1, msg2)` → 多行輸出（第一行有時間戳，後續無）
> 修正後：`log(msg1, msg2)` → 空格串接同一行（與 `print(msg1, msg2)` 一致）
>
> **原因**：專案有 82 處 `print("label:", value)` 格式的 debug 輸出。
> 如果 `log()` 把多參數當多行，這 82 處全部會壞掉。
> 改用 `" ".join()` 後，`print("key:", val)` → `debug.log("key:", val)` 可無痛替換。

> **[v2.0 修正] 多行 print 區塊處理方式**
>
> 原始設計：`debug.log(line1, line2, line3)` 只在第一行加時間戳
> 修正後：每個 `debug.log()` 獨立，各自有時間戳
>
> ```python
> # 多行 print 區塊替換為多次 debug.log() 呼叫
> debug.log(f"[KKTIX AREA] ========================================")
> debug.log(f"[KKTIX AREA] Match Summary:")
> debug.log(f"[KKTIX AREA]   Total: {total_checked}")
> ```
> 每行都有時間戳，更利於除錯追蹤。

### 3.4 輸出格式

```
# show_timestamp=true 時的輸出（所有 print 都加時間戳）：
[14:23:45] [KKTIX] Starting process
[14:23:45] [KKTIX] Ticket selected: A1 (keyword match)
[14:23:46] [KKTIX AREA] ========================================
[14:23:46] [KKTIX AREA] Match Summary:
[14:23:46] [KKTIX AREA]   Total ticket types checked: 5
[14:23:46] key: value
[14:23:47] [CLOUDFLARE] Starting challenge...

# show_timestamp=false 時的輸出（無時間戳）：
[KKTIX] Starting process
[KKTIX] Ticket selected: A1 (keyword match)
[KKTIX AREA] Match Summary:
key: value
```

---

## 4. 替換模式對照

### 4.1 標準單行 print（~910 處）

```python
# 替換前
show_debug_message = util.get_debug_mode(config_dict)
if show_debug_message:
    print("[KKTIX] No price list found")

# 替換後
debug = util.create_debug_logger(config_dict)
debug.log("[KKTIX] No price list found")
```

### 4.2 多位置參數 print（82 處）

```python
# 替換前
if show_debug_message:
    print("matched pattern:", matched_pattern)

# 替換後（行為完全一致，" ".join 處理）
debug.log("matched pattern:", matched_pattern)
```

### 4.3 多行 print 區塊（75 處）

```python
# 替換前
if show_debug_message:
    print(f"[KKTIX AREA] ========================================")
    print(f"[KKTIX AREA] Match Summary:")
    print(f"[KKTIX AREA]   Total: {total_checked}")

# 替換後（每行獨立呼叫，各自有時間戳）
debug.log(f"[KKTIX AREA] ========================================")
debug.log(f"[KKTIX AREA] Match Summary:")
debug.log(f"[KKTIX AREA]   Total: {total_checked}")
```

### 4.4 巢狀條件（56 處）

```python
# 替換前
if is_ticket_number_assigned and show_debug_message:
    print("KKTIX ticket number completed")

# 替換後（業務條件保留，debug 開關由 logger 處理）
if is_ticket_number_assigned:
    debug.log("KKTIX ticket number completed")
```

### 4.5 Cloudflare 條件組合（3 處）

```python
# 替換前
show_debug_message = (config_dict["advanced"]["verbose"] or
                     CLOUDFLARE_BYPASS_MODE == "debug")
if CLOUDFLARE_BYPASS_MODE == "auto":
    show_debug_message = False

# 替換後（使用 enabled 參數）
cf_debug = (config_dict.get("advanced", {}).get("verbose", False) or
           CLOUDFLARE_BYPASS_MODE == "debug")
if CLOUDFLARE_BYPASS_MODE == "auto":
    cf_debug = False
debug = util.create_debug_logger(enabled=cf_debug)
```

### 4.6 force_show_debug 參數

```python
# 替換前
show_debug_message = config_dict["advanced"].get("verbose", False) or force_show_debug

# 替換後
debug = util.create_debug_logger(
    enabled=(config_dict.get("advanced", {}).get("verbose", False) or force_show_debug)
)
```

### 4.7 模式 2：util.py 寫死的 True/False 配對（10 處）

```python
# 替換前（10 個函式，全部相同模式）
def guess_answer_list_from_multi_options(tmp_text):
    show_debug_message = True    # debug.
    show_debug_message = False   # online
    if show_debug_message:
        print("matched pattern:", matched_pattern)

# 替換後（新增 config_dict 參數，由設定檔控制）
def guess_answer_list_from_multi_options(tmp_text, config_dict=None):
    debug = create_debug_logger(config_dict)
    debug.log("matched pattern:", matched_pattern)
```

**特殊：`get_matched_blocks_by_keyword_item_set`（`src/util.py`）**

```python
# 替換前（已有 config_dict，有 3 行賦值邏輯）
def get_matched_blocks_by_keyword_item_set(config_dict, auto_select_mode, ...):
    show_debug_message = True    # debug.
    show_debug_message = False   # online
    if config_dict["advanced"]["verbose"]:
        show_debug_message = True

# 替換後（已有 config_dict，直接用）
def get_matched_blocks_by_keyword_item_set(config_dict, auto_select_mode, ...):
    debug = create_debug_logger(config_dict)
```

### 4.8 模式 3：nodriver 函式參數預設值（11 處）

**4.8a Fami 系列（8 處）— 移除 show_debug_message 參數**

```python
# 替換前（8 個 fami 函式，全部相同模式）
async def nodriver_fami_login(tab, config_dict, show_debug_message=True):
    if config_dict["advanced"].get("verbose", False):
        show_debug_message = True
    if show_debug_message:
        print("[FAMI LOGIN] Starting...")

# 替換後（移除參數，由 config_dict 統一控制）
async def nodriver_fami_login(tab, config_dict):
    debug = util.create_debug_logger(config_dict)
    debug.log("[FAMI LOGIN] Starting...")
```

> **注意**：需同步修改所有呼叫端，移除傳入的 `show_debug_message` 參數。

**4.8b 無 config_dict 的函式（2 處）— 改接收 config_dict**

```python
# 替換前
async def nodriver_check_checkbox_enhanced(tab, select_query, show_debug_message=False):
    if show_debug_message:
        print(f"Checking checkbox: {select_query}")

# 替換後（加 config_dict 或保留 enabled 參數）
async def nodriver_check_checkbox_enhanced(tab, select_query, config_dict=None):
    debug = util.create_debug_logger(config_dict)
    debug.log(f"Checking checkbox: {select_query}")
```

**4.8c 有 config_dict 但未覆蓋的函式（1 處）**

```python
# 替換前
def check_kktix_got_ticket(url, config_dict, show_debug_message=False):
    ...

# 替換後（移除參數，改用 config_dict）
def check_kktix_got_ticket(url, config_dict):
    debug = util.create_debug_logger(config_dict)
```

### 4.9 模式 4：nodriver 函式內寫死（13 處）

**4.9a 已有 config 讀取邏輯（9 處 hkticketing）— 直接替換**

```python
# 替換前（hkticketing 系列，9 個函式相同模式）
async def nodriver_hkticketing_date_buy_button_press(tab, config_dict=None):
    show_debug_message = False
    if config_dict:
        show_debug_message = config_dict.get("advanced", {}).get("verbose", False)
    if show_debug_message:
        print("[HKTICKETING] ...")

# 替換後（3 行賦值邏輯 → 1 行）
async def nodriver_hkticketing_date_buy_button_press(tab, config_dict=None):
    debug = util.create_debug_logger(config_dict)
    debug.log("[HKTICKETING] ...")
```

**4.9b 永遠開啟（2 處：kham_login, hkticketing_login）— 改用 config**

```python
# 替換前（nodriver_kham_login）
async def nodriver_kham_login(tab, account, password, ocr=None):
    show_debug_message = True    # 永遠開啟，無 config

# 替換後（需由呼叫端傳入 config_dict）
async def nodriver_kham_login(tab, account, password, config_dict=None, ocr=None):
    debug = util.create_debug_logger(config_dict)
```

> **注意**：`nodriver_kham_login` 和 `nodriver_hkticketing_login` 目前函式簽名沒有 `config_dict`，需新增參數並更新呼叫端。

**4.9c 刻意靜默（1 處：OCR）— 保持 enabled=False**

```python
# 替換前（nodriver_tixcraft_get_ocr_answer）
async def nodriver_tixcraft_get_ocr_answer(...):
    show_debug_message = False    # OCR 高頻呼叫，永遠靜默

# 替換後（明確標記為刻意靜默）
async def nodriver_tixcraft_get_ocr_answer(...):
    debug = util.create_debug_logger(enabled=False)  # OCR: intentionally silent
```

### 4.10 show_debug 變數名差異（2 函式）

```python
# 替換前（detect_cloudflare_challenge）
async def detect_cloudflare_challenge(tab, show_debug=False):
    if show_debug:
        print(f"Cloudflare detection error: {exc}")

# 替換後
async def detect_cloudflare_challenge(tab, show_debug=False):
    debug = create_debug_logger(enabled=show_debug)
    debug.log(f"Cloudflare detection error: {exc}")
```

---

## 5. 影響檔案與呼叫鏈

### 5.1 修改檔案

| 檔案 | 改動型別 | 預估改動量 |
|------|----------|-----------|
| `src/util.py` | 新增 DebugLogger 類 + 改造 10 函式 | +40 行新增、~35 處替換 |
| `src/nodriver_tixcraft.py` | 替換 debug print | ~1268 處替換 |

### 5.2 util.py 需改造的函式（含呼叫鏈分析）

| 函式名 | 改動 | 呼叫端 | 風險 |
|--------|------|--------|------|
| `guess_answer_list_from_multi_options` | 加 `config_dict` | util 內部 1 處 | 低 |
| `get_offical_hint_string_from_symbol` | 加 `config_dict` | util 內部 2 處 | 低 |
| `guess_answer_list_from_hint` | 加 `config_dict` | util 內部 2 處 | 低 |
| `get_answer_list_by_question` | 加 `config_dict` | util 內部 1 處 | 中 |
| `get_matched_blocks_by_keyword_item_set` | **已有 config_dict** | 不需動 | 無 |
| `guess_tixcraft_question` | 加 `config_dict` | nodriver 1 處（有 config） | 低 |
| `kktix_get_web_datetime` | 加 `config_dict` | util 內部 2 處 | 低 |
| `get_answer_string_from_web_date` | 加 `config_dict` | util 內部 1 處 | 中 |

### 5.3 額外需修改的函式（呼叫鏈分析發現）

| 函式名 | 原因 | 風險 |
|--------|------|------|
| `get_answer_list_from_question_string` | **核心樞紐**：被多個外部函式呼叫，需加 `config_dict` | 中 |
| `get_answer_string_from_web_time` | 與 `get_answer_string_from_web_date` 對稱 | 低 |

### 5.4 呼叫鏈圖

```
nodriver_tixcraft.py                    util.py
========================               ========================================

nodriver_kktix_reg_captcha()   ----->  get_answer_list_from_question_string() [*樞紐]
  (config_dict: OK)                      |-- get_answer_string_from_web_date()
                                         |     '-- kktix_get_web_datetime()
nodriver_ibon_verification_    ----->     |-- get_answer_string_from_web_time()
  question()                             |     '-- kktix_get_web_datetime()
  (config_dict: OK)                      '-- get_answer_list_by_question()
                                               |-- guess_answer_list_from_multi_options()
nodriver_tixcraft_input_       ----->  guess_tixcraft_question()
  check_code()                           '-- get_answer_list_from_question_string()
  (config_dict: OK)                           '-- (同上)

                                       get_matched_blocks_by_keyword()
                                         '-- get_matched_blocks_by_keyword_item_set()
                                              (已有 config_dict: OK)
```

**關鍵結論**：所有外部呼叫端（nodriver_tixcraft.py 中）都已有 `config_dict` 可傳遞。風險可控。

### 5.5 建議改動順序（由內而外）

1. 底層：`guess_answer_list_from_multi_options`, `get_offical_hint_string_from_symbol`, `kktix_get_web_datetime`
2. 中間：`guess_answer_list_from_hint`, `get_answer_list_by_question`, `get_answer_string_from_web_date`, `get_answer_string_from_web_time`
3. 樞紐：`get_answer_list_from_question_string`
4. 頂層：`guess_tixcraft_question`
5. 外部呼叫端：更新 nodriver_tixcraft.py 中 3 處呼叫

---

## 6. 特殊模式處理策略

### 6.1 巢狀條件（56 處）

業務邏輯保留在外層 if，debug 開關移入 logger 內部。

```python
# 替換前：if 業務條件 and show_debug_message:
# 替換後：if 業務條件: debug.log(...)
```

### 6.2 條件組合（3 處）

使用 `enabled` 參數建立 DebugLogger。

### 6.3 show_debug 變數名（2 函式）

- `detect_cloudflare_challenge(tab, show_debug=False)` → 使用 `enabled=show_debug`
- `debug_kktix_page_state(tab, show_debug=True)` → 使用 `enabled=show_debug`

### 6.4 獨立 debug 體系（不納入 DebugLogger）

| 變數 | 位置 | 原因 |
|------|------|------|
| `CLOUDFLARE_BYPASS_MODE` | `src/nodriver_common.py` | 模組級常數，控制 Cloudflare 策略 |
| `mcp_debug_enabled` | `src/nodriver_common.py` | MCP 專屬開關，不走 verbose |

### 6.5 非標準 print 參數

**無。** 所有 debug print 都使用 print 預設參數（無 `end=`, `flush=`, `sep=`）。

---

## 7. 實施計畫

### 7.1 Phase 1：基礎建設（PR #1）

**範圍**：
- 在 `util.py` 新增 `DebugLogger` 類和 `create_debug_logger()` 函式
- 改造 `util.py` 中 10 個函式（8 原始 + 2 呼叫鏈發現）
- 追蹤呼叫端，補傳 `config_dict`

**風險**：中（函式簽名變更需追蹤所有呼叫端）

**驗證**：
- 執行快速測試確認啟動無錯
- 確認 `verbose: true` 時有時間戳輸出

### 7.2 Phase 2：局部試點（PR #2）

**範圍**：
- 選定 1 個函式（如 `nodriver_kktix_travel_price_list`）完整替換
- 驗證替換模式的正確性

**風險**：低（單一函式隔離）

### 7.3 Phase 3：分批替換（PR #3~#6）

**策略**：按平台分批

| 批次 | 平台 | 預估處數 |
|------|------|----------|
| 3.1 | KKTIX | ~400 |
| 3.2 | TixCraft | ~300 |
| 3.3 | TicketPlus | ~250 |
| 3.4 | 其他（iBon、Cityline、FamiTicket 等） | ~318 |

**每批驗證**：執行快速測試 + 檢查 `.temp/logs.txt` 格式

### 7.4 Phase 4：清理

- 移除殘留的 `show_debug_message` 變數宣告
- 更新文件
- 關閉 Issue #211

---

## 8. 風險評估

| 風險 | 機率 | 影響 | 緩解 |
|------|------|------|------|
| util.py 函式簽名變更導致呼叫端漏改 | 中 | 高（RuntimeError） | 預設 `config_dict=None` + 逐一追蹤 |
| `log()` 多參數行為與 `print()` 不一致 | **已解決** | **已解決** | v2.0 改用 `" ".join()` |
| 多行 print 替換格式錯誤 | 低 | 低（顯示問題） | 每行獨立 `debug.log()`，無格式風險 |
| 大批次替換引入 typo | 低 | 中 | 分批 commit + 每批測試 |
| 效能影響 | 極低 | 低 | `datetime.now()` ~1-2us，DebugLogger init ~1us |
| 條件組合情境遺漏 | 低 | 中 | 已完整列出 3 處 + 56 處巢狀條件 |
| 巢狀條件替換邏輯錯誤 | 低 | 中 | 統一策略：業務條件留外層，debug 留 logger |

---

## 9. 向後相容

- 新舊模式可共存：`debug.log()` 和 `if show_debug_message: print()` 可同時存在
- `get_debug_mode()` 函式保留不變
- `show_debug_message` 變數在未替換的函式中繼續使用
- 分階段替換，任何 PR 可獨立復原

---

## 10. [v3.0] 新設定：`show_timestamp`（顯示時間戳記）

### 10.1 設計概念

將「時間戳」和「verbose」分成兩個獨立開關：

| 設定 | 功能 | 影響範圍 |
|------|------|----------|
| `verbose` | 是否輸出詳細除錯訊息 | 僅 DebugLogger 控制的 ~1300 處 |
| `show_timestamp`（新） | 是否在**所有**輸出前加時間戳 | 全部 print 輸出（~2018 處） |

**組合效果**：

| verbose | show_timestamp | 結果 |
|---------|---------------|------|
| false | false | 只有正常輸出，無時間戳 |
| false | true | 正常輸出 + 時間戳 |
| true | false | 正常 + 除錯輸出，無時間戳 |
| true | true | 正常 + 除錯輸出 + 全部有時間戳 |

### 10.2 settings.json

```json
"advanced": {
    "verbose": true,
    "show_timestamp": false,
    ...
}
```

### 10.3 設定層改動

| 檔案 | 改動 | 量 |
|------|------|-----|
| `src/settings.py` | 新增預設值 `config_dict["advanced"]["show_timestamp"] = False` | +1 行 |
| `src/settings.json` | 新增 `"show_timestamp": false` | +1 行 |
| `src/www/settings.html` | 新增 checkbox（在 verbose 之後） | +8 行 |
| `src/www/settings.js` | 變數宣告 + load + save | +3 行 |

### 10.4 全域時間戳實作方式

**方案：在 `nodriver_tixcraft.py` 入口覆寫 `builtins.print`**

```python
# nodriver_tixcraft.py 主入口，在 UTF-8 設定之後
import builtins
_original_print = builtins.print

def _timestamped_print(*args, **kwargs):
    timestamp = datetime.now().strftime("[%H:%M:%S]")
    _original_print(timestamp, *args, **kwargs)

# 根據設定決定是否啟用
if config_dict.get("advanced", {}).get("show_timestamp", False):
    builtins.print = _timestamped_print
```

**優點**：
- 零改動現有 ~2018 處 print
- 只影響搶票引擎，不影響 settings.py 等管理介面
- 可隨時開關

**DebugLogger 整合**：
- `debug.log()` 內部呼叫 `print()`
- DebugLogger **不自行加時間戳**，時間戳完全由 `show_timestamp` + `builtins.print` 覆寫統一控制
- `show_timestamp` 開啟時：所有輸出（一般 + 除錯）都有時間戳
- `show_timestamp` 關閉時：所有輸出都沒有時間戳

```python
class DebugLogger:
    def __init__(self, config_dict=None, enabled=None):
        if enabled is not None:
            self.enabled = enabled
        elif config_dict:
            self.enabled = get_debug_mode(config_dict)
        else:
            self.enabled = False

    def log(self, *args):
        if not self.enabled or not args:
            return
        text = " ".join(str(a) for a in args)
        # 時間戳由 show_timestamp 的 builtins.print 覆寫統一處理
        print(text)
```

### 10.5 UI 名稱對照

| 技術名稱 | UI 名稱 |
|----------|---------|
| `advanced.verbose` | 輸出除錯訊息 |
| `advanced.show_timestamp` | 顯示時間戳記 |

---

## 11. [v3.0] 文件同步計畫

### 11.1 目的

確保 DebugLogger 規範被未來開發者遵守。多層防護策略：

| 層級 | 作用 |
|------|------|
| L1 | 專案開發規範（每次 session 自動載入，最高強制力） |
| L2 | coding_templates.md（寫新功能時的範本來源） |
| L3 | 開發工作流程（任務觸發時載入） |
| L4 | Hook（可選，最後安全網，偵測舊模式新增） |

### 11.2 開發規範更新

Debug 輸出規範：

| 規範 | 說明 |
|------|------|
| 統一使用 DebugLogger | `debug = util.create_debug_logger(config_dict)` + `debug.log(...)` |
| 禁止舊模式 | 禁止 `if show_debug_message: print(...)` |
| 規格書 | `docs/04-implementation/debug-logger-spec.md` |

### 11.3 需更新的文件清單

#### P0（Phase 1 同步更新）

| 文件 | 更新內容 |
|------|----------|
| `docs/02-development/coding_templates.md` | **全部範本**替換為 DebugLogger（~15 區塊） |
| `docs/02-development/development_guide.md` | 必要元素 + 實作範例改為 DebugLogger |
| `docs/02-development/structure.md` | 函式索引新增 `DebugLogger` / `create_debug_logger` |

#### P1（Phase 2-3 同步更新）

| 文件 | 更新內容 |
|------|----------|
| 開發工作流程文件 | 記錄輸出範例更新 |

#### P2（Phase 4 清理同步）

| 文件 | 更新內容 |
|------|----------|
| `docs/03-mechanisms/` 14 個文件 | 範例程式碼中的 print 更新 |
| `docs/03-mechanisms/README.md` | 共用函式表格新增 DebugLogger |

---

## 12. 不在本次範圍

| 項目 | 原因 |
|------|------|
| Python logging 模組整合 | 過度設計，目前 print + 重新導向足夠 |
| ~~Log level 分層（DEBUG/INFO/WARNING）~~ | v3.2 已加入 `warn()` / `error()`，見第 13 節 |
| ~~記錄檔案輪轉~~ | v3.2 已改為程式內寫檔並保留 7 天，見第 13 節 |
| 新增 `debug_logger.py` 獨立模組 | 不新增檔案，放 util.py 即可 |
| `mcp_debug_enabled` 整合 | 獨立體系，不納入 DebugLogger |

---

## 13. [v3.2] 輸出等級、重複合併與記錄檔

### 13.1 為什麼改

v3.1 只有開和關：`debug.log()` 在 verbose 關閉時完全不輸出，而程式裡大量的 `except Exception: pass` 不論開關都不輸出。結果是程式寫錯（例如呼叫了不存在的函式）和頁面還沒載入完，在畫面上看起來一樣，都是「沒有反應」。另外主迴圈約每 50 ms 跑一輪，同一句訊息會重複上百行；輸出也只存在於視窗，關掉就沒了。

### 13.2 DebugLogger 的三個等級

| 方法 | 何時顯示 | 用途 |
|------|---------|------|
| `debug.log(*args)` | verbose 開啟時 | 流程細節（既有呼叫不需要改） |
| `debug.warn(*args)` | 一律 | 使用者該知道、但程式還能繼續的狀況；自動加上 `[WARNING]` |
| `debug.error(*args)` | 一律 | 這一步做不下去；自動加上 `[ERROR]` |
| `debug.exception(tag)` | 看例外種類 | 取代 `except Exception: pass`；在 except 區塊內會自動取得正在處理的例外，也可以明確傳入 `debug.exception(tag, exc)` |

`debug.exception()` 用 `util.is_program_error(exc)` 分類：

- **程式錯誤，一律顯示**：`NameError`、`ImportError`、`SyntaxError`、`NotImplementedError`，以及訊息裡沒有 `NoneType` 的 `AttributeError`、`TypeError`。
- **一般狀況，照 verbose 開關**：其餘全部，包含逾時、連線中斷、`KeyError`、`IndexError`，以及對 `None` 取屬性（元素還沒出現時的常見情形）。

訊息由 `util.describe_exception(exc)` 產生，格式為 `型別: 訊息 (檔名:行號 in 函式)`，位置取的是呼叫堆疊中最靠近出錯點、且屬於本專案的那一層。

```python
try:
    await tab.reload()
except Exception:
    debug.exception("[REFRESH] page reload at target time failed:")
```

不需要改寫 `except` 那一行，所以既有的 `except:` 可以原樣保留，攔截範圍不變。`debug.exception()` 本身不會丟出例外。

函式沒有收到 `config_dict` 時，用 `util.create_process_debug_logger()` 取得記錄器：它從已安裝的 `OutputRouter` 讀取目前的 verbose 設定。

### 13.3 OutputRouter：所有輸出的單一出口

`nodriver_tixcraft.py` 的 `main()` 以 `util.install_output_router(config_dict, show_timestamp)` 取代原本的 `_prefixed_print`。`util.OutputRouter` 接手 `builtins.print`，每一行依序做：

1. **遮蔽機密**：設定檔中 `accounts.*_password`、`tixcraft_sid`、`ibonqware`、`funone_session_cookie`、`fansigo_cookie`、`advanced.discord_webhook_url`、`advanced.telegram_bot_token` 的值（6 個字元以上），以及符合 Discord Webhook、Telegram Bot 網址格式的權杖，換成 `***`。
2. **合併重複**：完全相同的一行在 `advanced.log_dedupe_seconds` 秒內只輸出一次，被合併的次數在下次輸出時補上 `(repeated N more times)`。分隔線與空白行不合併；帶 `end=`、`file=` 等參數的 `print()` 原樣放行。
3. **加前綴**：`[HH:MM:SS]`（`show_timestamp` 啟用時）。多開時的具名實例另加 `[實例名稱]`；預設實例（`default`）不加，因為單獨執行時每行都是同一個名稱。
4. **上色**（只有視窗）：`[ERROR]` 整行紅色、`[WARNING]` 黃色、`[SUCCESS]` 綠色；只有網址的一行（換頁時）粗體；其他行開頭的 `[標籤]` 青色；時間與重複次數變暗。輸出被重新導向或使用 `NO_COLOR` 環境變數時不上色；Windows 主控台會先切換到 VT 模式，切換失敗（Windows 10 以前）就不上色。`advanced.log_color` 可以關閉。
5. **寫檔**：`advanced.log_to_file` 啟用時，附加到 `<app_root>/logs/<實例>_<YYYYMMDD>.log`，每行帶完整日期時間，不含實例名稱（檔名已經有）也不含顏色碼；超過 7 天的檔案在第一次寫入時清掉；寫入失敗時警告一次後停止寫檔。

這幾個設定都是每次輸出時從 `config_dict` 讀取，所以會跟著設定檔即時套用。`show_timestamp` 維持啟動時讀取一次。

### 13.4 主迴圈新增的輸出

| 訊息 | 等級 | 時機 |
|------|------|------|
| `[ROUTE] TixCraft -> nodriver_tixcraft_main` | log | 網址改變、且交給的處理函式和上一個網址不同時，列出處理函式。同一個平台內換頁不重複印 |
| `[ROUTE] no platform handler for this URL, ...` | log | 網址改變，但沒有任何平台會處理 |
| `[WARNING] [ROUTE] homepage is not a supported ticketing site, ...` | warn | 啟動時，設定的網址不屬於任何支援的平台 |
| `[ERROR] [DISPATCH] platform handler failed, trying again on the next loop: ...` | error | 平台處理函式丟出例外。主迴圈攔下後下一輪照常再試，不再結束程式；完整 traceback 寫進記錄檔，同一個錯誤只寫一次 |
| `[ERROR] uncaught exception, the program is stopping:` + traceback | 只寫檔 | 分派以外的地方有例外沒被攔下、程式即將結束（視窗上的 traceback 由 Python 自己印出） |

對照表是 `CONST_ROUTE_TABLE`，內容必須與 `main()` 結尾的 `if '...' in url` 判斷一致；新增平台時兩邊一起改。

### 13.5 設定

```json
"advanced": {
  "log_to_file": true,
  "log_dedupe_seconds": 1,
  "log_color": true
}
```

三者皆宣告於 `settings.py` 的 `get_default_config()`，沒有介面欄位。

### 13.6 各模組的套用進度

「無聲的例外」指 `except` 之後直接 `pass`、什麼都不輸出的地方。「處理時」是當初逐一檢查後改為回報的數量，「目前」是 2026-11-17 對程式重新計算的結果；之後合併進來的程式會讓兩者對不上，以「目前」為準。

| 模組 | 處理時 | 目前仍無聲 | 說明 |
|------|--------|-----------:|------|
| `platforms/tixcraft.py` | 37 → 7 | 12 | 另補 3 則動作與原因訊息 |
| `platforms/ibon.py` | 32 → 11 | 17 | 另補 tour.ibon 三個步驟未執行時的訊息 |
| `platforms/ticketplus.py` | 11 → 2 | 0 | 另補登入、對話框、確認按鈕的訊息 |
| `platforms/kktix.py` | 17 → 2 | 3 | 另補活動頁購票按鈕、訪客視窗的訊息 |
| `platforms/kham.py` | 23 處改為回報 | 6 | 日期與區域的結果合併成一行 |
| `platforms/hkticketing.py` | 24 處改為回報 | 4 | 日期與區域的結果合併成一行 |
| `platforms/cityline.py` | 11 處改為回報 | 1 | 重新載入前的等待可以暫停 |
| `platforms/funone.py` | 8 處改為回報 | 1 | 票況更新的等待可以暫停 |
| `platforms/famiticket.py` | 沒有單獨統計 | 0 | 日期與區域的結果合併成一行 |
| `platforms/fansigo.py` | 沒有單獨統計 | 1 | |
| `nodriver_common.py` | 5 處改為回報 | 4 | ddddocr 匯入失敗、強制勾選、Cloudflare 偵測與點選的後備流程 |
| `util.py` | 3 處改為回報 | 4 | 設定檔寫入失敗一律顯示；關鍵字與「使用者自定字典」格式無法解析時各警告一次 |

攔到例外後的回報已全面改用 `debug.exception()`（共 285 處）：程式本身的錯誤一律顯示並附上位置，其餘照 verbose 開關。原本「只在 verbose 顯示的例外仍用 `debug.log()`」的問題已不存在。

刻意保留無聲的有三類：失敗本來就是常態的地方（預期中的逾時、沒有對話框可關、關鍵字不是 JSON 格式時的後備解析）、清理用的呼叫，以及驗證碼與驗證問題相關的函式。上表「目前仍無聲」的多半屬於這三類；共用模組剩下的 8 處都已在程式內註明保留的原因。

### 13.7 訊息標籤

標籤寫在訊息最前面，全部大寫，格式是 `[平台]` 或 `[平台 階段]`，例如 `[KHAM LOGIN]`、`[TICKETPLUS QUEUE]`。

- **平台模組的標籤一律以平台名稱開頭。** 同一個檔案處理多個平台時依函式決定：`tixcraft.py` 分 `TIXCRAFT` 與 `TICKETMASTER`，`kham.py` 分 `KHAM`、`UDN` 與 `ERA TICKET`（年代售票），`ibon.py` 分 `IBON` 與 `TOUR IBON`。
- **不用函式名稱當標籤**，也不把等級寫進標籤（`ERROR`、`SUCCESS`、`INFO`、`DEBUG`）。等級由 `debug.warn()`、`debug.error()`、`debug.exception()` 表達。
- **跨平台共用的六個標籤維持不加平台名稱**：`[DATE KEYWORD]`、`[DATE SELECT]`、`[DATE FALLBACK]`、`[AREA KEYWORD]`、`[AREA SELECT]`、`[AREA FALLBACK]`。使用者手冊教使用者用這些字樣找記錄。
- **`[SUCCESS]` 是上色用的標記**，不是一般標籤，維持原樣。
- **共用模組用功能名稱當標籤**，例如 `[CLOUDFLARE]`、`[TURNSTILE]`、`[SETTINGS]`、`[ANSWER]`。
- `print()` 給使用者看的訊息、縮排的清單列（例如逐列印出的場次）不加標籤。網頁腳本裡的 `console.log` 不在此限，它只出現在瀏覽器的主控台。

- **同一個階段只用一種寫法。** 登入寫 `LOGIN`（不用 `SIGNIN`），驗證碼寫 `CAPTCHA`（不用 `OCR`；`IBON CAPTCHA OCR` 這類階段內的細分保留），Cloudflare 寫 `CLOUDFLARE`（不用 `CF`），區域寫 `AREA`（不用 `ZONE`）。
- **不用實作手法當標籤**，例如 `PIERCE`、`CDP CLICK`、`DOMSNAPSHOT`、`DOM`，改用它所屬的階段。
- **不要自己在標籤前寫 `[ERROR]` 或 `[WARNING]`。** 這兩個字樣由 `debug.error()`、`debug.warn()` 自動加上，代表「一律顯示」，整行會變色。寫進 `debug.log()` 會讓只在 verbose 顯示的細節看起來像錯誤；寫進 `debug.exception()` 則沒有必要，它遇到程式本身的錯誤時會自己改用 `error()`。不經過 DebugLogger 的 `print()` 只有在確實要一律顯示的錯誤才寫 `[ERROR]`，例如 `[ERROR] [URL] Browser connection lost`。
- **`[平台 DATE]` 與 `[平台 DATE SELECT]` 不算重複。** 後者是選定或沒選到日期的結果，沿用跨平台的 `DATE SELECT` 字樣，方便用同一個詞搜尋；前者是日期頁的其他過程。`KEYWORD`、`FALLBACK` 與區域的三個標籤同理。

整理記錄：2026-11-17 依上述規則改名 372 處、補上標籤 171 處；2026-11-25 合併同一階段的不同寫法，改名 167 處；2026-11-26 拿掉 21 處自己寫的 `[ERROR]`（`debug.exception()` 16 處；`debug.log()` 5 處，其中寬宏 3 處攔到例外的改用 `debug.exception()`，遠大「下一步」按鈕等不到的 2 處維持 verbose 細節）。還沒處理的：

- 補上的標籤由函式名稱推得，只分到平台與主要階段，沒有逐則檢視訊息內容。

---

## 附錄 A：Team Review 發現摘要（Round 1）

### A.1 call-chain-analyzer 發現

- `get_matched_blocks_by_keyword_item_set` 已有 config_dict，不需改動
- 核心樞紐函式 `get_answer_list_from_question_string` 不在原始清單中但必須一起改
- 所有外部呼叫端都已有 config_dict 可傳遞

### A.2 special-pattern-finder 發現

- 56 處巢狀條件（業務 + debug 混合），需統一替換策略
- 75 處多行 print 區塊（最大 10+ prints）
- 3 處條件組合指派
- 2 個函式使用 `show_debug` 而非 `show_debug_message`
- 0 處非標準 print 參數（好消息）
- `mcp_debug_enabled` 和 `CLOUDFLARE_BYPASS_MODE` 為獨立體系

### A.3 api-edge-case-reviewer 發現

- **重大修正**：原始 `log()` 多參數行為與 `print()` 不一致，82 處受影響
- 修正為 `" ".join(str(a) for a in args)` 後問題解決
- DebugLogger 實例建立成本極低（< 1us），高頻函式不需快取
- `print(exc)` 輸出正常，`str(exc)` 自動處理
- 迴圈中的 debug print 效能影響可忽略

---

## 附錄 B：Team Review 發現摘要（Round 2 - 文件/設定/Skill）

### B.1 docs-scanner 發現

- **coding_templates.md 是最關鍵文件**：~15 個範本區塊全部使用舊模式，是未來開發者的複製貼上來源
- 共 ~25 個文件需要更新（3 高、6 中、5 低、14 機制文件延後）
- 不建議新增獨立文件，DebugLogger 規範應整合到現有文件

### B.2 settings-analyzer 發現

- `show_timestamp` 設定層改動極小：settings.py +1 行、settings.json +1 行、HTML +8 行、JS +3 行
- 全域時間戳建議在 `nodriver_tixcraft.py` 入口覆寫 `builtins.print`（零改動現有 print）
- DebugLogger 需處理與全域時間戳的重複問題（檢查 `show_timestamp` 避免雙重時間戳）
- Tornado handler 無需改動（通用 JSON 存取）

### B.3 skill-analyzer 發現

- **4 層防護策略**：開發規範 → coding_templates → 開發工作流程 → Hook
- 開發規範需新增 Debug 輸出標準
- 開發工作流程的記錄範例需替換
