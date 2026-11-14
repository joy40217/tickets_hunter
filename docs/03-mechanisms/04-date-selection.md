# 機制 04：日期選擇 (Stage 4)

**文件說明**：說明搶票系統的日期選擇機制、關鍵字比對與自動遞補規則，並指出各平台負責的函式
**最後更新**：2026-11-14

> **閱讀方式**：本文件只說明流程、設計原因與容易踩到的陷阱，並指出負責的函式。
> 實際的選擇器、等待時間與判斷條件以 `src/platforms/` 內對應函式為準，本文件不複製程式碼，避免兩邊不一致。
> 逐步的判斷流程（以拓元為範本）與關鍵字格式，見 [日期與區域選擇的判斷流程](../02-development/logic_flowcharts.md)。

---

## 概述

**目的**：從可用日期列表中選擇目標演出日期
**輸入**：日期關鍵字（多組依序嘗試，組內空格表示同時符合）+ 日期排序方式
**輸出**：點選目標日期的購票按鈕，進入下一頁
**關鍵設計**：
- **依序比對，第一個相符就停止**（Early Return）：關鍵字的順序就是優先順序
- **條件式遞補**：全部不符時是否改選其他日期，由「日期自動遞補」決定
- **Shadow DOM 穿透**：ibon 的日期按鈕在 closed Shadow DOM 內，需要用 CDP 讀取

---

## 核心流程

```
1. 取得日期列表
   - 一般平台：標準 DOM 查詢
   - ibon：CDP 穿透 Shadow DOM

2. 過濾不可購買的項目
   - 已售完（拓元由 tixcraft.pass_date_is_sold_out 控制）
   - 沒有購買按鈕、按鈕停用、尚未開賣
   - 符合排除關鍵字

3. 依關鍵字順序比對
   - 第一組有符合的日期 → 選定並停止
   - 沒有 → 試下一組

4. 全部不符時
   - 「日期自動遞補」開啟 → 依「日期排序方式」從可購買的日期中選
   - 關閉（預設） → 不選

5. 點選目標日期

6. 沒有選到 → 依「自動刷新頁面間隔(秒)」重新整理後再試
```

### 注意事項

- **嚴格模式不是停下來等使用者。** 「日期自動遞補」關閉且關鍵字全部不符時，程式不選任何日期，
  接著照「自動刷新頁面間隔(秒)」重新整理並再試一次；間隔設為 0 時不重新整理，頁面停在原處。
- 關鍵字命中時直接選第一個符合的日期，「日期排序方式」只在沒有設定關鍵字或遞補時才用得到。
- 日期列也會套用排除關鍵字。套用前要先確認文字非空，否則取不到文字的項目會被當成已排除。
- 點選只在目標項目內找按鈕或連結，不搜尋整頁。

---

## 關鍵字的解析與比對

- 設定檔內的格式是每組加雙引號、以逗號分隔，例如 `"\"10/03 週六\",\"10/04\""`；
  設定介面顯示成分號分隔（`10/03 週六;10/04`）。兩者的轉換見 `logic_flowcharts.md` 第 1 節。
- `util.parse_keyword_string_to_array()` **只做 JSON 解析**：把設定值當成 JSON 陣列的內容，
  回傳**字串清單**，例如 `["10/03 週六", "10/04"]`。
  - 不會產生巢狀清單。組內的空格是在比對時才拆開，逐一檢查是否都出現。
  - 不處理純文字。沒有引號的 `10/03,10/04` 或分號寫法會解析失敗，回傳空清單。
- 解析失敗時的結果：拓元的日期函式當成「全部不符」，再依「日期自動遞補」決定遞補或重新整理。
- 拓元、Ticketmaster、KKTIX、寬宏的日期函式直接用 `json.loads` 解析，行為相同；其餘平台用
  `util.parse_keyword_string_to_array()`。新程式一律使用後者。
- 依排序方式挑選用 `util.get_target_index_by_mode()`（取索引）或
  `util.get_target_item_from_matched_list()`（取項目），不要自己重寫四種模式的判斷。

---

## 記錄訊息

拓元的日期選擇每次只輸出一行結果，標籤是 `[DATE SELECT]`：

- 選到：選到的日期文字，以及是哪一組關鍵字命中，或是依排序方式選的
- 遞補：`[DATE FALLBACK]`，說明沒有日期符合關鍵字、改依排序方式選擇
- 沒選到：原因（頁面沒有日期列、尚未開賣、全部不可購買、關鍵字不符且未開遞補、點選失敗）與接下來是否重新整理

逐列、逐關鍵字的比對過程不輸出。舊文件中的 `[DATE KEYWORD]` 逐項記錄已不存在；該標籤目前只用在關鍵字解析失敗的例外訊息。
其他平台的標籤與內容各自不同，以該平台函式為準。

---

## ibon 的 Shadow DOM

ibon 的日期按鈕放在 closed Shadow DOM 內，頁面腳本的 `querySelector` 找不到，必須透過 CDP。進入點是
`nodriver_ibon_date_auto_select()`，它依序嘗試兩種方法：

| 順序 | 函式 | 方法 | 特性 |
|------|------|------|------|
| 1 | `nodriver_ibon_date_auto_select_pierce()` | CDP `DOM.getDocument(pierce=True)` 穿透 Shadow DOM | 較快，優先使用 |
| 2 | `nodriver_ibon_date_auto_select_domsnapshot()` | CDP DOMSnapshot 把整頁（含 Shadow DOM）攤平成一份結構 | 較慢但較穩，第一種失敗或丟出例外時才用 |

兩個函式各自讀取日期關鍵字與「日期自動遞補」，行為要保持一致；修改其中一個時要檢查另一個。
Shadow DOM 的處理方式另見 [Shadow DOM 穿透指南](../06-api-reference/shadow_dom_pierce_guide.md)。

---

## 平台實作差異

| 平台 | 模組 | 負責函式 | 特點 |
|------|------|---------|------|
| 拓元／添翼／Indievox | `tixcraft.py` | `nodriver_tixcraft_date_auto_select()` | 主要參考範例；優先取列內按鈕的 `data-href` 直接前往 |
| Ticketmaster | `tixcraft.py` | `nodriver_ticketmaster_date_auto_select()` | 與拓元共用模組，頁面結構不同 |
| KKTIX | `kktix.py` | `nodriver_kktix_date_auto_select()` | 活動列表頁的場次選擇 |
| ibon | `ibon.py` | `nodriver_ibon_date_auto_select()` | Shadow DOM，兩種方法依序嘗試（見上） |
| 遠大 | `ticketplus.py` | `nodriver_ticketplus_date_auto_select()` | 兩條選擇路徑（見下） |
| 寬宏／年代／UDN | `kham.py` | `nodriver_kham_date_auto_select()` | 三個網站共用，依網域切換清單的選擇器 |
| 全網 | `famiticket.py` | `nodriver_fami_date_auto_select()` | |
| Cityline | `cityline.py` | `nodriver_cityline_date_auto_select()` | |
| HKTicketing 系列 | `hkticketing.py` | `nodriver_hkticketing_date_auto_select()` 等 | 兩種網站架構各有一組函式 |
| FANSI GO | `fansigo.py` | `nodriver_fansigo_date_auto_select()` | |
| FunOne | `funone.py` | `nodriver_funone_date_auto_select()` | |

各平台的頁面流程與注意事項見 `docs/04-implementation/platform-examples/` 內對應的平台文件。

---

## TicketPlus 的雙路徑與排除關鍵字

`nodriver_ticketplus_date_auto_select` 有兩條**非互斥**的選擇路徑，第一條失敗會自動落到第二條：

| 順序 | 路徑 | 取得場次的方式 | 動作 |
|------|------|---------------|------|
| 1 | Vue data | `document.querySelector('.eventClass').__vue__.$data.sessions`，過濾 `loadingStatusFinished` | 字串組出 order URL 後直接導航 |
| 2 | 注入 JS | 在 JS 端以共用選擇器片段重新收集 session container | `dispatchEvent(MouseEvent)` 點擊該列的 `button.nextBtn` |

Vue data 路徑在正式版 Vue 未暴露 `__vue__` 時會回傳 `ready:false`，此時實際運作的只有注入 JS 路徑。

### 排除關鍵字的套用位置（Common Trap）

`keyword_exclude` 在**兩條路徑各自的候選收集階段**都要套用，且判定一律在 Python 端以 `_ticketplus_filter_excluded()` 呼叫 `util.reset_row_text_if_match_keyword_exclude()` 完成。

這有兩個必要理由：

1. **不能只靠 Python 端掃 DOM 的那份清單。** `formated_area_list` 雖然套過排除，但它只被當成「有沒有場次可選」的閘門，不是候選來源。若只依賴它，排除就退化成 all-or-nothing：全部場次被排除時正確地不選，但只排除其中幾場時，兩條路徑仍會選取被排除的場次。
2. **判定必須留在 Python 端。** 在 JS 內用 `includes()` 比對會失去 `util.format_keyword_string()` 的全形空白正規化與空格 AND 邏輯，導致 TicketPlus 的排除語意與其他平台不一致。

注入 JS 路徑因此拆成「收集 → Python 過濾 → 點擊」三段：收集階段回傳每列的 index 與 `textContent`，Python 端算出允許的 index 清單，再以 `json.dumps()` 傳回點擊階段做 `filter`。兩段共用模組常數 `_TICKETPLUS_SESSION_CONTAINERS_JS` 定義候選集，避免兩次查詢的認定分歧導致 index 錯位。

---

## 實作檢查清單

- [ ] **關鍵字**
  - [ ] 用 `util.parse_keyword_string_to_array()` 解析
  - [ ] 多組依序嘗試，第一組有結果就停止
  - [ ] 組內以空格分開的字詞必須全部出現
- [ ] **條件式遞補**
  - [ ] 以 `config_dict.get('date_auto_fallback', False)` 讀取，預設關閉
  - [ ] 關閉時不選；開啟時依排序方式從可購買的日期中選
- [ ] **過濾**
  - [ ] 已售完、按鈕停用、尚未開賣
  - [ ] 排除關鍵字（先確認文字非空）
  - [ ] 遞補時也只從過濾後的清單中選
- [ ] **排序方式**：`from top to bottom`、`from bottom to top`、`center`、`random` 都交給 util 的函式處理
- [ ] **沒選到時**
  - [ ] 依 `advanced.auto_reload_page_interval` 決定是否重新整理，間隔 0 不重新整理
  - [ ] 等待使用 `wait_before_reload()`，可被暫停與停止中斷
- [ ] **除錯輸出**：使用 `DebugLogger`；一次選擇輸出一行結果與原因
- [ ] **點選**：只在目標項目內找元素；點選後確認頁面確實前進

---

## 常見問題 (FAQ)

### Q1：為什麼要「第一個相符就停止」？

關鍵字的順序代表使用者的優先順序。例如設定 `10/03;10/04;10/05`，只要 10/03 可以買就應該選它。
如果先把所有關鍵字的符合項目收集起來再依排序方式挑，就可能選到 10/05，違背使用者的意思。

### Q2：全部不符時會發生什麼事？

依「日期自動遞補」而定：

- **關閉（預設）**：不選任何日期，照「自動刷新頁面間隔(秒)」重新整理後再比對一次。用途是避免買到不想要的場次。
- **開啟**：依「日期排序方式」從可購買的日期中選一個。用途是「只要能買到就好」。

### Q3：手動編輯設定檔時，關鍵字要怎麼寫？

每一組都要加雙引號，再以逗號分隔，整串是一個字串：

```json
{
  "date_auto_select": {
    "date_keyword": "\"10/03 週六\",\"10/04\""
  }
}
```

不要寫成 `"10/03,10/04"` 或 `"10/03;10/04"`，這兩種寫法都會解析失敗。從設定介面輸入則用分號分隔，介面會自動轉換。

### Q4：ibon 為什麼不能用一般的元素查詢？

ibon 的日期按鈕在 closed Shadow DOM 內，頁面腳本取不到 `shadowRoot`。程式改用 CDP 直接讀瀏覽器的 DOM，
先試穿透（pierce），失敗再用 DOMSnapshot。詳見上方「ibon 的 Shadow DOM」。

---

## 相關文件

- [日期與區域選擇的判斷流程](../02-development/logic_flowcharts.md) - 逐步流程、關鍵字格式、共用函式
- [KKTIX 參考實作](../04-implementation/platform-examples/kktix-reference.md)
- [iBon 參考實作](../04-implementation/platform-examples/ibon-reference.md)
- [12-Stage 標準](../02-development/ticket_automation_standard.md)
- [程式碼結構分析](../02-development/structure.md)

---

## 版本歷史

| 版本 | 日期 | 變更內容 |
|------|------|---------|
| v1.0 | 2024 | 初版：基本日期選擇邏輯 |
| v1.1 | 2025-10 | 新增 AND/OR 邏輯支援 |
| v1.2 | 2025-11 | Feature 003：依序比對與條件式遞補 |
| v1.3 | 2025-12-18 | util 共用函式重構（`parse_keyword_string_to_array`、`get_target_index_by_mode`） |
| v1.4 | 2026-08 | 補充 TicketPlus 雙路徑與排除關鍵字套用位置 |
| v1.5 | 2026-11-14 | 改寫為指向函式：移除程式片段；修正解析函式的說明、嚴格模式的重新整理行為、ibon 兩種方法的順序、記錄訊息 |
