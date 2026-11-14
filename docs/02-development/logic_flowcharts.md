# 日期與區域選擇的判斷流程

**文件說明**：說明日期選擇（階段 4）與區域選擇（階段 5）的判斷流程、關鍵字格式、遞補與重新整理規則，並指出負責的函式。
**最後更新**：2026-11-14

> **閱讀方式**：本文件只說明流程、設計原因與容易踩到的陷阱，並指出負責的函式。
> 流程以拓元（`src/platforms/tixcraft.py`）為範本；實際的選擇器、等待時間與判斷條件以對應函式為準，
> 本文件不複製程式碼，避免兩邊不一致。其他平台的細節見 `docs/04-implementation/platform-examples/` 內各平台文件。

---

## 目錄

1. [關鍵字格式](#1-關鍵字格式)
2. [日期選擇流程](#2-日期選擇流程)
3. [區域選擇流程](#3-區域選擇流程)
4. [遞補與重新整理](#4-遞補與重新整理)
5. [共用工具函式](#5-共用工具函式)
6. [各平台負責函式](#6-各平台負責函式)
7. [案例](#7-案例)
8. [新增平台時的檢查清單](#8-新增平台時的檢查清單)

---

## 1. 關鍵字格式

日期關鍵字、區域關鍵字、排除關鍵字共用同一套格式。**設定介面與設定檔的寫法不同**，這是最容易寫錯的地方。

| 位置 | 寫法 | 範例 |
|------|------|------|
| 設定介面（使用者輸入） | 分號分隔各組，空格表示同時符合 | `208 304;305` |
| `settings.json`（程式讀取） | 每組加雙引號、以逗號分隔 | `"\"208 304\",\"305\""` |

- 兩種寫法由 `util.format_config_keyword_for_json()`（介面 → 設定檔）與
  `util.format_keyword_for_display()`（設定檔 → 介面）互轉，分隔字元定義在 `CONST_KEYWORD_DELIMITER`。
- 程式讀到設定值後，一律當成 JSON 陣列內容解析（`util.parse_keyword_string_to_array()`，
  或直接 `json.loads("[" + 關鍵字 + "]")`）。
- 各組之間是「依序嘗試」：第一組找不到才試第二組。
- 同一組內以空格分開的字詞必須**全部**出現才算符合（AND）。
- 關鍵字內可以有逗號（例如票價 `3,280`），因為分組靠的是引號而不是逗號。

### 注意事項

- **手動編輯 `settings.json` 時不要寫分號。** 寫成 `"208 304;305"` 會解析失敗，得到空清單：
  - 區域關鍵字：一組都不會比對，而且**不會觸發自動遞補**（遞補的前提是「有關鍵字但全部不符」），結果是每次都不選、照間隔重新整理。
  - 排除關鍵字：`util.is_row_match_keyword()` 解析失敗後視為沒有排除項，排除功能失效。
  - 日期關鍵字：解析失敗時當成「全部不符」，依「日期自動遞補」的設定決定遞補或重新整理。
- 例外：`util.is_text_match_keyword()` 會自行把分號寫法轉成 JSON 寫法，所以用它比對的地方兩種寫法都能用。
  日期、區域的主流程不是用這個函式，不能依賴這個例外。
- `util.format_keyword_string()` 只移除全形空白，不做大小寫或全半形轉換。關鍵字要和頁面文字逐字相同才會符合。
- 比對函式對空字串會回報為相符。套用排除關鍵字前要先確認文字非空，否則取不到文字的項目會被當成已排除。

---

## 2. 日期選擇流程

負責函式：`nodriver_tixcraft_date_auto_select()`。

```
1. 冷卻與開關
   - 售完冷卻時間未到 → 先等到冷卻結束
   - 主開關 date_auto_select.enable 關閉 → 直接結束，不選也不重新整理

2. 讀取日期列（#gameList 表格的每一列）
   - 最多等 3 秒讓列表出現，再一次讀回所有列的 HTML

3. 逐列過濾，留下「可購買」的列
   - 文字為空，或符合排除關鍵字 → 略過
   - 倒數開賣列：
       tixcraft.auto_reload_coming_soon_page 開啟 → 停止掃描，稍後重新整理
       關閉 → 略過這一列
   - 沒有「立即訂購」等購買字樣 → 略過
   - tixcraft.pass_date_is_sold_out 開啟且列尾出現售完字樣 → 略過

4. 比對日期關鍵字
   - 沒有設定關鍵字 → 候選 = 全部可購買的列
   - 有設定 → 依關鍵字順序逐組比對，第一個符合的列就是目標，立即停止
     （同一組內以空格分開的字詞必須全部出現）

5. 全部不符時
   - 「日期自動遞補」開啟 → 候選 = 全部可購買的列
   - 關閉（預設） → 不選

6. 從候選中依「日期排序方式」挑出目標
   - 關鍵字命中時候選只有一列，排序方式不影響結果

7. 在目標列內點選（依序嘗試）
   ① 列內的 button[data-href] → 取出網址直接前往
   ② 列內的連結
   ③ 列內的按鈕

8. 沒有點到任何日期 → 記錄原因，依第 4 節的規則重新整理
```

### 注意事項

- **點選只在目標列內找元素，不能搜尋整頁。** 整頁搜尋 `button[data-href]` 會拿到第一個場次的網址，等於忽略關鍵字。
- 日期列同樣套用排除關鍵字，不是只有區域才套用。
- 關鍵字命中採「先符合先選」：關鍵字的順序就是優先順序，排序方式只在沒有關鍵字或遞補時才用得到。
- 倒數開賣的判斷字樣依頁面語言而定，語言只讀一次並存在 `_state['html_lang']`。
- 沒選到日期的原因由 `_tixcraft_no_date_reason()` 產生，和重新整理的決定寫在同一行記錄。

---

## 3. 區域選擇流程

負責函式：`nodriver_tixcraft_area_auto_select()`（流程控制）與 `nodriver_get_tixcraft_target_area()`（掃描單一組關鍵字）。

```
1. 暫停檢查與開關
   - 主開關 area_auto_select.enable 關閉 → 直接結束

2. 讀取區域清單（.zone 內的連結）
   - 一次讀回每個區域的文字與剩餘數量文字，供後續各組關鍵字重複使用

3. 有設定區域關鍵字 → 解析成陣列並去除重複，依序逐組掃描
   每一組的掃描（nodriver_get_tixcraft_target_area）：
   - 文字為空，或符合排除關鍵字 → 略過
   - 這一組以空格分開的字詞沒有全部出現 → 略過
   - 張數大於 1 且「不足張數仍購買」關閉：
       剩餘數量文字內有數字，且小於購買張數 → 略過
       沒有數字（例如只寫「熱賣中」） → 保留
   - 通過 → 加入候選
   - 排序方式是 from top to bottom → 找到第一個就停止掃描
   有候選就停止，不再試下一組

4. 沒有設定區域關鍵字 → 以空關鍵字掃描一次（全部區域都算符合）

5. 所有關鍵字組都沒有候選時
   - 「區域自動遞補」開啟 → 以空關鍵字再掃描一次
   - 關閉（預設） → 不選

6. 從候選中依「區域排序方式」挑出目標並點選
   - 一般點選失敗時改用腳本點選

7. 沒有候選 → 記錄原因，依第 4 節的規則重新整理
```

### 注意事項

- **全部不符不等於自動改選其他區域。** 只有「區域自動遞補」開啟才會遞補，預設關閉，避免買到不想要的票。
- 遞補時仍然套用排除關鍵字與剩餘數量檢查，不是無條件選第一個。
- 剩餘數量是從文字中取第一個數字（例如「剩餘 3」），不是比對固定字串。頁面沒有顯示數字時無法判斷，會保留該區域，由票數頁把關。
- 排序方式為 `from top to bottom` 時，找到第一個符合的區域就停止掃描，所以記錄中的區域統計只涵蓋已掃描的部分。
- 掃描過程不逐區記錄，只由呼叫端輸出一行摘要（選了哪一區、為什麼，或沒選的原因與統計），統計文字由 `_tixcraft_area_counts()` 產生。

---

## 4. 遞補與重新整理

### 遞補設定

| 設定（介面名稱） | 設定鍵 | 預設 | 說明 |
|------|------|------|------|
| 日期自動遞補 | `date_auto_fallback` | `false` | 日期關鍵字全部不符時，是否改從所有可購買的日期中選 |
| 區域自動遞補 | `area_auto_fallback` | `false` | 區域關鍵字全部不符時，是否改從所有可用的區域中選 |

兩個設定鍵都在設定檔最上層。關閉時稱為嚴格模式。

### 沒選到時的行為

嚴格模式下關鍵字全部不符，**不是停下來等使用者手動處理**，而是照「自動刷新頁面間隔(秒)」重新整理後再試一次：

| 自動刷新頁面間隔(秒) | 行為 |
|------|------|
| 大於 0（預設 5） | 等待該秒數後重新整理頁面；等待期間按暫停或停止會取消這次重新整理 |
| 0 或負數 | 不重新整理，頁面停在原處；主迴圈下一輪會再呼叫同一個函式重新判斷 |

- 判斷是否允許重新整理：`_is_page_reload_enabled()`。
- 等待：`nodriver_common.wait_before_reload()`，可被暫停與停止中斷。
- 同樣的規則也適用於「全部售完」「全部被排除」「頁面上還沒有清單」等沒選到的情況。

### 注意事項

- `tab.reload()` 送出指令後立刻返回，不等頁面載入完成；下一輪讀取前要自己等清單出現。
- 主迴圈約每 50 毫秒跑一輪。間隔設為 0 時函式會被反覆呼叫，所以「沒選到」的路徑不能有副作用，記錄也要避免每輪重複輸出。

---

## 5. 共用工具函式

以下函式都在 `src/util.py`，新增平台時直接使用，不要重寫。

| 用途 | 函式 | 說明 |
|------|------|------|
| 解析關鍵字 | `parse_keyword_string_to_array()` | 設定值 → 陣列；解析失敗回傳空清單 |
| 介面 → 設定檔 | `format_config_keyword_for_json()` | 分號寫法轉成 JSON 寫法 |
| 設定檔 → 介面 | `format_keyword_for_display()` | JSON 寫法轉成分號寫法 |
| 單段文字比對 | `is_text_match_keyword()` | 第一個參數是關鍵字，第二個才是文字 |
| 排除關鍵字 | `reset_row_text_if_match_keyword_exclude()` | 文字符合排除關鍵字時回傳 True |
| 列文字比對 | `is_row_match_keyword()` | 排除關鍵字實際使用的比對函式 |
| 文字整理 | `format_keyword_string()` | 只移除全形空白 |
| 依排序方式取索引 | `get_target_index_by_mode()` | 需要索引時使用（例如交給頁面腳本） |
| 依排序方式取項目 | `get_target_item_from_matched_list()` | 需要物件時使用；清單為空回傳 None |
| 去除 HTML 標籤 | `remove_html_tags()` | 由列的 HTML 取得純文字 |

排序方式的四個值定義為 `CONST_FROM_TOP_TO_BOTTOM`、`CONST_FROM_BOTTOM_TO_TOP`、`CONST_CENTER`、`CONST_RANDOM`。

等待與暫停相關函式在 `src/nodriver_common.py`：`check_and_handle_pause()`、`sleep_with_pause_check()`、
`asyncio_sleep_with_pause_check()`、`wait_before_reload()`。

---

## 6. 各平台負責函式

所有平台都已讀取兩個遞補設定。下表列出讀取設定的函式，流程細節以各函式為準。

| 平台 | 模組 | 日期（讀取 `date_auto_fallback`） | 區域（讀取 `area_auto_fallback`） |
|------|------|------|------|
| 拓元／添翼／Indievox | `tixcraft.py` | `nodriver_tixcraft_date_auto_select()` | `nodriver_tixcraft_area_auto_select()`、`nodriver_tixcraft_assign_ticket_number()` |
| Ticketmaster | `tixcraft.py` | `nodriver_ticketmaster_date_auto_select()` | `nodriver_ticketmaster_area_auto_select()` |
| KKTIX | `kktix.py` | `nodriver_kktix_date_auto_select()` | `nodriver_kktix_reg_new_main()` |
| ibon | `ibon.py` | `nodriver_ibon_date_auto_select_pierce()`、`nodriver_ibon_date_auto_select_domsnapshot()` | `nodriver_ibon_area_auto_select()`、`nodriver_ibon_event_area_auto_select()`、`nodriver_ibon_main()` |
| 遠大 | `ticketplus.py` | `nodriver_ticketplus_date_auto_select()` | `nodriver_ticketplus_unified_select()` |
| 寬宏／年代／UDN | `kham.py` | `nodriver_kham_date_auto_select()`、`nodriver_kham_main()` | `nodriver_kham_area_auto_select()`、`nodriver_kham_main()` |
| 全網 | `famiticket.py` | `nodriver_fami_date_auto_select()` | `nodriver_fami_area_auto_select()` |
| Cityline | `cityline.py` | `nodriver_cityline_date_auto_select()` | `nodriver_cityline_area_auto_select()` |
| HKTicketing 系列 | `hkticketing.py` | `nodriver_hkticketing_date_assign()`、`nodriver_hkticketing_type02_date_assign()` | `nodriver_hkticketing_area_auto_select()`、`nodriver_hkticketing_type02_area_auto_select()` |
| FANSI GO | `fansigo.py` | `nodriver_fansigo_date_auto_select()` | `nodriver_fansigo_area_auto_select()` |
| FunOne | `funone.py` | `nodriver_funone_date_auto_select()` | `nodriver_funone_area_auto_select()`、`nodriver_funone_assign_ticket_number()` |

日期關鍵字的解析方式有兩種，行為相同：拓元、Ticketmaster、KKTIX、寬宏的日期函式直接用 `json.loads`，
其餘平台用 `util.parse_keyword_string_to_array()`。新程式一律使用後者。

---

## 7. 案例

以下案例以拓元為例，設定值以設定介面的寫法表示。記錄文字僅示意內容，實際格式以程式為準。

### 案例 1：日期關鍵字命中

- 日期關鍵字：`11/16`；可購買的日期有 11/15、11/16 兩列。
- 第一組關鍵字比對到 11/16 那一列，立即選定，不看排序方式。
- 在該列內找到 `button[data-href]`，取出網址前往區域頁。
- 記錄：選到的日期文字，以及是第幾組關鍵字命中。

### 案例 2：區域關鍵字依序嘗試

- 區域關鍵字：`208 304;305`；排序方式：隨機；張數：2。
- 第一組 `208 304`：沒有任何區域同時含有「208」與「304」，沒有候選。
- 第二組 `305`：「東305包廂 剩餘 3」「西305包廂 剩餘 3」都符合，剩餘數量也足夠，兩個都進候選。
- 從兩個候選中隨機選一個並點選。
- 記錄：選到的區域、第 2 組關鍵字命中，以及區域統計。

### 案例 3：全部不符（嚴格模式）

- 區域關鍵字：`VIP;搖滾區`；「區域自動遞補」關閉；自動刷新頁面間隔 5 秒。
- 兩組都沒有候選。「搖滾站票區」不含「搖滾區」三個字連在一起，所以不符合。
- 不選任何區域，記錄原因後等待 5 秒重新整理，下一輪再比對一次。
- 若把「區域自動遞補」打開，則會改用空關鍵字掃描，依排序方式從未被排除、數量足夠的區域中選一個。

### 案例 4：剩餘數量不足

- 張數：4；「不足張數仍購買」關閉。
- 「東302包廂 剩餘 8」保留；「東303包廂 剩餘 2」略過；「西308包廂 熱賣中」沒有數字，保留。
- 記錄的統計會寫出有幾個區域因為數量不足被略過。

### 案例 5：設定檔寫成分號

- 手動把 `settings.json` 的區域關鍵字改成 `"VIP;搖滾區"`（沒有引號分組）。
- 解析失敗，得到空清單，一組都不比對，也不會遞補。
- 現象：區域頁每隔 5 秒重新整理一次，永遠不選。改回 `"\"VIP\",\"搖滾區\""` 或從設定介面重新儲存即可。

---

## 8. 新增平台時的檢查清單

- [ ] 函式開頭檢查主開關（`date_auto_select.enable`、`area_auto_select.enable`）
- [ ] 以 `config_dict.get('date_auto_fallback', False)`／`config_dict.get('area_auto_fallback', False)` 讀取遞補設定，預設關閉
- [ ] 關鍵字用 `util.parse_keyword_string_to_array()` 解析，依序嘗試，第一組有結果就停止
- [ ] 日期列與區域列都套用排除關鍵字，套用前先確認文字非空
- [ ] 遞補時仍然套用排除關鍵字與數量檢查
- [ ] 點選只在目標項目內找元素，點選後確認頁面確實前進
- [ ] 沒選到時依 `advanced.auto_reload_page_interval` 決定是否重新整理，間隔 0 不重新整理
- [ ] 等待使用可被暫停中斷的函式（`wait_before_reload()` 等），不用 `tab.sleep()`
- [ ] 除錯輸出使用 `DebugLogger`，訊息用英文，不含 emoji
- [ ] 嚴格模式與遞補模式都實際跑過一次

---

## 延伸閱讀

- `docs/02-development/ticket_automation_standard.md` — 12 階段標準
- `docs/03-mechanisms/04-date-selection.md`、`docs/03-mechanisms/05-area-selection.md` — 兩個階段的機制說明
- `docs/04-implementation/platform-examples/tixcraft-reference.md` — 拓元平台參考
- `docs/02-development/ticket_seat_selection_algorithm.md` — 年代售票座位選擇演算法

---

## 版本歷史

| 日期 | 內容 |
|------|------|
| 2025-11-01 | 新增早期返回與條件式遞補（Feature 003） |
| 2026-11-14 | 改寫為指向函式：移除程式範本與虛構的輔助函式；修正設定檔關鍵字格式、遞補預設、嚴格模式的重新整理行為、點選範圍、剩餘數量判斷；各平台遞補狀態更新為全部已實作 |
