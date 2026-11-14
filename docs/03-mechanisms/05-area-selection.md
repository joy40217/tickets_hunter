# 機制 05：區域選擇 (Stage 5)

**文件說明**：說明搶票系統的區域選擇機制、關鍵字與排除關鍵字的比對規則、自動遞補，並指出各平台負責的函式
**最後更新**：2026-11-14

> **閱讀方式**：本文件只說明流程、設計原因與容易踩到的陷阱，並指出負責的函式。
> 實際的選擇器、等待時間與判斷條件以 `src/platforms/` 內對應函式為準，本文件不複製程式碼，避免兩邊不一致。
> 逐步的判斷流程（以拓元為範本）與關鍵字格式，見 [日期與區域選擇的判斷流程](../02-development/logic_flowcharts.md)。

---

## 概述

**目的**：從可用的座位區域（或票種）中選擇目標
**輸入**：區域關鍵字（多組依序嘗試，組內空格表示同時符合）+ 區域排序方式 + 排除關鍵字
**輸出**：點選目標區域，進入下一頁
**關鍵設計**：
- **依序比對，第一組有結果就停止**（Early Return）：關鍵字的順序就是優先順序
- **批次讀取**：先一次讀回所有區域的文字與剩餘數量，再在程式端比對，避免逐一查詢元素
- **條件式遞補**：全部不符時是否改選其他區域，由「區域自動遞補」決定
- **排除關鍵字**：先濾掉不想要的區域，遞補時也不會選到
- **剩餘數量檢查**：購買多張時略過數量不足的區域

---

## 核心流程

```
1. 取得區域列表
   - 拓元：一次讀回所有區域的文字與剩餘數量文字
   - ibon：CDP 穿透 Shadow DOM
   - 其他平台：標準 DOM 查詢

2. 過濾不可用的項目
   - 停用、已售完
   - 符合排除關鍵字
   - 剩餘數量不足（購買多張時）

3. 依關鍵字順序比對
   - 這一組有符合的區域 → 停止，不再試下一組
   - 沒有 → 試下一組

4. 全部不符時
   - 「區域自動遞補」開啟 → 以空關鍵字再掃描一次，依「區域排序方式」選
   - 關閉（預設） → 不選

5. 從候選中依「區域排序方式」挑出目標並點選

6. 沒有選到 → 依「自動刷新頁面間隔(秒)」重新整理後再試
```

### 注意事項

- **嚴格模式不是停下來等使用者。** 「區域自動遞補」關閉且關鍵字全部不符時，程式記錄原因後，
  照「自動刷新頁面間隔(秒)」重新整理並再試一次；間隔設為 0 時不重新整理，頁面停在原處。
- 遞補時仍然套用排除關鍵字與剩餘數量檢查，不是無條件選第一個。
- 排序方式為 `from top to bottom` 時，拓元找到第一個符合的區域就停止掃描；其他排序方式會收集這一組所有符合的區域再挑。
- 遞補的時機各平台不完全相同（例如有的平台在第一組關鍵字沒比對到時就遞補），以該平台的函式為準。

---

## 區域關鍵字

- 設定檔內的格式是每組加雙引號、以逗號分隔，例如 `"\"搖滾 A區\",\"站票\""`；設定介面顯示成分號分隔（`搖滾 A區;站票`）。
- `util.parse_keyword_string_to_array()` 把設定值解析成**字串清單**，例如 `["搖滾 A區", "站票"]`，不是巢狀清單。
  組內的空格在比對時才拆開：`搖滾 A區` 表示區域文字必須同時含有「搖滾」與「A區」。
- 各組之間是依序嘗試，不是「任一組符合就全部收集」。
- 關鍵字內可以有逗號（例如票價 `3,280`），因為分組靠的是引號。
- 手動編輯設定檔時寫成分號或漏掉引號會解析失敗，得到空清單。拓元在這種情況下一組都不比對，
  而且**不會觸發遞補**，結果是每次都不選、照間隔重新整理。
- 比對前文字只經過 `util.format_keyword_string()` 處理，它只移除全形空白，不轉換大小寫或全半形。

---

## 排除關鍵字

設定鍵是最上層的 `keyword_exclude`（介面名稱「排除關鍵字」），預設值包含輪椅、身障、身心、障礙、愛心、
Restricted View、燈柱遮蔽、視線不完整。

- 套用函式：`util.reset_row_text_if_match_keyword_exclude()`，內部呼叫 `util.is_row_match_keyword()`。
- 格式與區域關鍵字相同：多組之間任一組符合就排除；組內以空格分開的字詞必須全部出現才算符合。
- **比對區分大小寫**：`restricted view` 不會排除「Restricted View」。
- 日期列與區域列都會套用，不是只有區域。
- **套用前要先確認文字非空。** 比對函式對空字串會回報為相符，取不到文字的項目會被當成已排除，
  連帶從遞補清單中消失。
- 排除在關鍵字比對之前套用，所以即使區域符合關鍵字（例如「搖滾區輪椅席」符合「搖滾區」），仍然會被排除。

---

## 剩餘數量檢查（拓元）

負責函式：`nodriver_get_tixcraft_target_area()`。

- 只在張數大於 1 且「不足張數仍購買」（`tixcraft.allow_less_tickets`）關閉時檢查。
- 剩餘數量是從區域的數量文字中**以正規表示式取第一個數字**（例如「剩餘 3」「3 seat(s) remaining」），
  小於購買張數就略過該區域。
- 數量文字裡沒有數字（例如只寫「熱賣中」）時無法判斷，會保留該區域，由票數頁把關。
- 舊版用固定字串 `@1@`–`@9@` 比對，實際上從未比對成功，已於 #358 改掉；不要照舊寫法實作。

---

## 記錄訊息（拓元）

區域選擇每次只輸出一行結果，標籤是 `[AREA SELECT]`：

- 選到：`[AREA SELECT] Selected area: 搖滾A區 (keyword #1 '搖滾 A區' matched; 12 areas: 2 excluded by keyword_exclude)`
- 沒選到：`[AREA SELECT] No area selected: <原因>; reloading in Ns`

統計（總數、被排除的數量、數量不足的數量）由 `_tixcraft_area_counts()` 產生。逐區、逐關鍵字的比對過程不輸出。
其他平台的標籤與內容各自不同，以該平台函式為準。

---

## 重繪環境下的區域點擊（Cityline）

**適用情境**：頁面在選擇過程中持續重繪（售罄狀態非同步載入、主迴圈每輪重新點擊日期），配對階段抓到的 element handle 在點擊前就已失效（detached）。

**問題**：失效 handle 的 `query_selector('input[type=radio]')` 回傳 None，radio 靜默沒點 → Stage 5 回傳 False → 日期↔區域無限迴圈（Issue #367 的「跳動」現象）。

**解法**（`src/platforms/cityline.py`）：

1. **乾淨比對文字**：`_cityline_area_match_text()` 只抽取 `.price-degree`（區名）+ `.price-num`（價格）組成比對字串，不用整列文字。整列含狀態字、剩餘座位、隱藏 i18n 等雜訊，短關鍵字（如 `"GA"`、`"799"`）會誤中雜訊而選錯區，且誤中方式因活動而異。
2. **單次過濾**：`_cityline_collect_available_areas()` 一次把售罄與 `keyword_exclude` 濾掉，關鍵字比對與條件回退共用同一份乾淨候選清單——被排除的區域不可能在回退時被自動選取。
3. **live-DOM 重查點擊**：`_cityline_click_area_radio()` 在單次 `tab.evaluate` 內用乾淨文字對即時 DOM 重查該列並點擊 radio（原子操作，無 stale handle、無時間差）；失敗才回退到原 handle，找不到 radio 時明確記 log（不再靜默）。

**與標準模式的關係**：Stage 5 主流程不變——共用 `util.is_row_match_keyword()` 比對、條件回退機制、`util.get_target_item_from_matched_list()` 選擇——僅「比對文字來源」與「點擊執行」兩步為平台特有處理。其他平台頁面在選擇期間穩定，直接點擊配對階段的 handle 即可；若日後有平台出現同類重繪競態，可複用此模式。

---

---

## 平台實作差異

| 平台 | 模組 | 負責函式 | 特點 |
|------|------|---------|------|
| 拓元／添翼／Indievox | `tixcraft.py` | `nodriver_tixcraft_area_auto_select()`、`nodriver_get_tixcraft_target_area()` | 主要參考範例；批次讀取、剩餘數量檢查 |
| Ticketmaster | `tixcraft.py` | `nodriver_ticketmaster_area_auto_select()` | 區域資訊由 `nodriver_ticketmaster_parse_zone_info()` 取得 |
| KKTIX | `kktix.py` | `nodriver_kktix_travel_price_list()`、`nodriver_kktix_assign_ticket_number()` | 選的是票種列；遞補設定在 `nodriver_kktix_reg_new_main()` 讀取 |
| ibon | `ibon.py` | `nodriver_ibon_area_auto_select()`、`nodriver_ibon_event_area_auto_select()` | Shadow DOM；關鍵字迴圈在 `nodriver_ibon_main()` |
| 遠大 | `ticketplus.py` | `nodriver_ticketplus_unified_select()` | 區域與票種在同一頁的展開面板內 |
| 寬宏／年代／UDN | `kham.py` | `nodriver_kham_area_auto_select()` | 三個網站共用；支援表格與下拉選單 |
| 全網 | `famiticket.py` | `nodriver_fami_area_auto_select()` | |
| Cityline | `cityline.py` | `nodriver_cityline_area_auto_select()` | 乾淨比對文字與即時重查點擊（見上） |
| HKTicketing 系列 | `hkticketing.py` | `nodriver_hkticketing_area_auto_select()`、`nodriver_hkticketing_type02_area_auto_select()` | 兩種網站架構各一個 |
| FANSI GO | `fansigo.py` | `nodriver_fansigo_area_auto_select()` | |
| FunOne | `funone.py` | `nodriver_funone_area_auto_select()` | |

各平台的頁面流程與注意事項見 `docs/04-implementation/platform-examples/` 內對應的平台文件。

---

## 實作檢查清單

- [ ] **關鍵字**
  - [ ] 用 `util.parse_keyword_string_to_array()` 解析
  - [ ] 多組依序嘗試，有結果就停止
  - [ ] 組內以空格分開的字詞必須全部出現
- [ ] **排除關鍵字**
  - [ ] 用 `util.reset_row_text_if_match_keyword_exclude()`，套用前先確認文字非空
  - [ ] 關鍵字比對與遞補共用同一份過濾後的清單
- [ ] **條件式遞補**
  - [ ] 以 `config_dict.get('area_auto_fallback', False)` 讀取，預設關閉
  - [ ] 關閉時不選；開啟時依排序方式從過濾後的清單中選
- [ ] **數量檢查**：頁面有顯示剩餘數量時，略過數量不足的區域
- [ ] **排序方式**：交給 `util.get_target_index_by_mode()` 或 `util.get_target_item_from_matched_list()`
- [ ] **沒選到時**
  - [ ] 依 `advanced.auto_reload_page_interval` 決定是否重新整理，間隔 0 不重新整理
  - [ ] 等待使用 `wait_before_reload()`，可被暫停與停止中斷
- [ ] **點選**：點選後確認狀態確實改變；頁面會重繪時參考 Cityline 的做法
- [ ] **除錯輸出**：使用 `DebugLogger`；一次選擇輸出一行結果與原因

---

## 常見問題 (FAQ)

### Q1：為什麼要依序比對、有結果就停止？

關鍵字的順序代表使用者的優先順序。例如設定 `搖滾A區;搖滾B區;站票`，只要搖滾A區可以買就應該選它。
如果把三組的符合項目全部收集起來再依排序方式挑，就可能選到站票。

### Q2：區域關鍵字和排除關鍵字有什麼差別？

- **區域關鍵字**：想要的區域。
- **排除關鍵字**：不要的區域。

排除先套用，區域關鍵字再從剩下的區域中比對。所以「搖滾區輪椅席」即使符合區域關鍵字「搖滾區」，
只要排除關鍵字裡有「輪椅」就不會被選到，遞補時也一樣。

設定檔內的寫法（兩個鍵的層級不同，排除關鍵字在最上層）：

```json
{
  "keyword_exclude": "\"輪椅\",\"身障\",\"Restricted View\"",
  "area_auto_select": {
    "area_keyword": "\"搖滾區\",\"站票\""
  }
}
```

### Q3：全部不符時會發生什麼事？

依「區域自動遞補」而定：

- **關閉（預設）**：不選任何區域，記錄原因後照「自動刷新頁面間隔(秒)」重新整理，下一輪再比對。用途是避免買到不想要的區域。
- **開啟**：依「區域排序方式」從未被排除、數量足夠的區域中選一個。用途是「只要能買到就好」。

### Q4：空格和多組關鍵字怎麼搭配？

- `搖滾A區;搖滾B區;搖滾C區`（設定介面的寫法）：三組依序嘗試，先找搖滾A區，沒有才找搖滾B區。
- `搖滾 A區;搖滾 B區`：第一組要求區域文字同時含有「搖滾」與「A區」，第二組要求同時含有「搖滾」與「B區」。

空格適合用來縮小範圍，例如 `A區 前排` 只會選到同時寫著 A區 與 前排 的區域。

---

## 相關文件

- [日期與區域選擇的判斷流程](../02-development/logic_flowcharts.md) - 逐步流程、關鍵字格式、共用函式
- [機制 04：日期選擇](04-date-selection.md)
- [機制 06：票數設定](06-ticket-count.md)
- [TixCraft 參考實作](../04-implementation/platform-examples/tixcraft-reference.md)
- [12-Stage 標準](../02-development/ticket_automation_standard.md)

---

## 版本歷史

| 版本 | 日期 | 變更內容 |
|------|------|---------|
| v1.0 | 2024 | 初版：基本區域選擇邏輯 |
| v1.1 | 2025-10 | 新增 AND 邏輯支援與排除關鍵字 |
| v1.2 | 2025-11 | Feature 003：依序比對與條件式遞補 |
| v1.3 | 2025-12-18 | util 共用函式重構 |
| v1.4 | 2026-07-02 | Cityline 抗重繪模式（Issue #366/#367） |
| v1.5 | 2026-11-14 | 改寫為指向函式：移除程式片段；修正剩餘數量的判斷方式、排除關鍵字區分大小寫、嚴格模式的重新整理行為、關鍵字解析結果 |
