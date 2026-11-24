# 平台實作參考：TicketPlus

**文件說明**：TicketPlus (遠大售票) 平台的實作參考，涵蓋送出後等待與排隊監控、訂單失敗對話方塊、展開面板選擇、代碼框填寫等技術重點。
**最後更新**：2026-11-25

> **閱讀方式**：本文件只說明流程、設計原因與容易踩到的陷阱，並指出負責的函式。
> 實際的選擇器、等待時間與判斷條件以 `src/platforms/ticketplus.py` 內對應函式為準，本文件不複製程式碼，避免兩邊不一致。

---

## 平台概述

**平台名稱**：TicketPlus (遠大售票)
**市場地位**：台灣中型票務平台
**主要業務**：演唱會、展覽、運動賽事
**實作狀態**：見 [平台實作狀態](../../02-development/structure.md#平台實作狀態)
**難度級別**：高

---

## 平台特性

### 核心特點
✅ **優勢**：
- Vue.js SPA 架構
- 區域與票數在同一頁完成，由單一函式處理
- 送出後的三種結果（進入確認頁、訂單失敗、排隊）都有對應處理
- 支援優惠代碼與信用卡卡號前綴填入

⚠️ **挑戰**：
- 多種版面（展開面板、票種列）
- 票區需要先展開才看得到加號按鈕
- Vuetify 會把已關閉的對話方塊留在頁面上，容易誤判
- 排隊機制需要等待，不能重複操作

### 特殊機制

1. **排隊偵測**
   - 以頁面上的排隊用字判斷，用字清單是常數 `CONST_TICKETPLUS_QUEUE_KEYWORDS`
   - 偵測到排隊時停止操作，只監控狀態
   - 監控有時間上限，不會無限等待

2. **版面偵測**
   - `nodriver_ticketplus_detect_layout_style()` 把版面分成 1 到 3 三種，無法判斷時為 0
   - 偵測結果目前只用於除錯記錄；實際的選擇由統一選擇器自行判斷頁面結構

3. **展開面板**（Accordion）
   - 票區需要先點選展開
   - 展開後連按加號按鈕設定票數

4. **對話方塊**
   - 實名驗證提示、「其他活動推薦」、「訂單失敗」各有一個處理函式

---

## 核心函式索引

所有函式都在 `src/platforms/ticketplus.py`；找函式請直接搜尋名稱。

| 階段 | 函式名稱 | 說明 |
|------|---------|------|
| Main | `nodriver_ticketplus_main()` | 主控制流程（URL 路由），回傳狀態 dict 給主迴圈 |
| Stage 2 | `nodriver_ticketplus_account_auto_fill()` | 首頁登入流程：檢查登入狀態、開啟登入表單 |
| Stage 2 | `nodriver_ticketplus_account_sign_in()` | 填入帳號（手機號碼）與密碼 |
| Stage 2 | `nodriver_ticketplus_is_signin()` | 由 Cookie 判斷是否已登入 |
| Stage 3 | `nodriver_ticketplus_wait_for_vue_ready()` | 等訂購頁的票區內容出現 |
| Stage 3 | `nodriver_ticketplus_detect_layout_style()` | 版面偵測，回傳 dict |
| Stage 4 | `nodriver_ticketplus_date_auto_select()` | 日期自動選擇 |
| Stage 5 + 6 | `nodriver_ticketplus_unified_select()` | 區域與票數在同一頁完成，合併為單一函式 |
| Stage 8 | `nodriver_ticketplus_order_exclusive_code()` | 優惠代碼與信用卡卡號前綴填入 |
| Stage 9 | `nodriver_ticketplus_ticket_agree()` | 同意條款（只勾條款，不勾行銷類選項）|
| Stage 10 | `nodriver_ticketplus_order()` | 訂購頁主流程：選票、代碼、條款、下一步、送出後等待 |
| Stage 10 | `nodriver_ticketplus_click_next_button_unified()` | 下一步按鈕 |
| Stage 10 | `nodriver_ticketplus_check_next_button()` | 下一步按鈕狀態檢查（目前只用於除錯記錄）|
| Stage 11 | `nodriver_ticketplus_check_queue_status()` | 排隊狀態偵測，回傳布林值 |
| Stage 11 | `_ticketplus_wait_after_submit()` | 送出後輪詢結果 |
| Stage 11 | `_ticketplus_monitor_queue()` | 排隊監控 |
| Stage 11 | `nodriver_ticketplus_confirm()` | 確認頁處理：勾選條款並按下確認按鈕 |
| Stage 12 | `nodriver_ticketplus_accept_order_fail()` | 偵測並關閉訂單失敗對話方塊 |
| Util | `nodriver_ticketplus_accept_realname_card()` | 關閉實名驗證對話方塊 |
| Util | `nodriver_ticketplus_accept_other_activity()` | 關閉推薦活動對話方塊 |

共用函式（不在 `ticketplus.py`）：

| 函式名稱 | 位置 | 說明 |
|---------|------|------|
| `wait_before_reload()` | `src/nodriver_common.py` | 重新整理前的等待，按下暫停或停止時會提早結束 |
| `sleep_with_pause_check()` | `src/nodriver_common.py` | 可被暫停中斷的等待 |
| `check_and_handle_pause()` | `src/nodriver_common.py` | 暫停檢查 |
| `parse_keyword_string_to_array()` | `src/util.py` | 把關鍵字設定解析成清單 |
| `reset_row_text_if_match_keyword_exclude()` | `src/util.py` | 排除關鍵字比對 |
| `nodriver_goto_homepage()` | `src/nodriver_tixcraft.py` | 啟動時前往首頁；有設定帳號時先到 TicketPlus 首頁登入 |

---

## URL 路由表

路由全部寫在 `nodriver_ticketplus_main()`。計算路徑段數前會先去掉網址結尾的斜線（網站會把活動網址重新導向到結尾帶斜線的形式，#308）。

| URL 模式 | 頁面型別 | 處理方式 |
|---------|---------|---------|
| `https://ticketplus.com.tw/`（完全相同）| 首頁 | `nodriver_ticketplus_account_auto_fill()`；已登入且設定的「網址」不是首頁時，轉往「網址」|
| `/activity/{id}` | 活動頁面 | `nodriver_ticketplus_accept_realname_card()`、`nodriver_ticketplus_accept_other_activity()`、`nodriver_ticketplus_date_auto_select()` |
| `/order/{id}/{session}` | 訂購頁面 | `nodriver_ticketplus_wait_for_vue_ready()`、`nodriver_ticketplus_accept_realname_card()`、`nodriver_ticketplus_accept_order_fail()`，再進 `nodriver_ticketplus_order()` |
| `/confirm/{id}/{session}`、`/confirmseat/{id}/{session}` | 確認頁面 | 播放音效、送出 Discord／Telegram 通知、`nodriver_ticketplus_confirm()`（每次進入只執行一次）|

注意事項：

- **進入確認頁後主迴圈就不再呼叫 TicketPlus 流程。** `nodriver_ticketplus_main()` 回傳的狀態標示購票完成後，`src/nodriver_tixcraft.py` 的主迴圈會停止呼叫它。
- **訂購頁先處理失敗對話方塊才選票。** `nodriver_ticketplus_accept_order_fail()` 回傳「有失敗對話方塊」時重新整理頁面；回傳「無法判斷」時這一輪不送單。

---

## 特殊設計 1: 送出後等待與排隊監控

### 挑戰

按下「下一步」之後，網站會出現三種情況之一：跳到確認頁、彈出訂單失敗對話方塊、進入頁內排隊。排隊時需要等待而不是重複操作。

### 流程

由 `nodriver_ticketplus_order()` 在按下一步成功後呼叫：

1. **`_ticketplus_wait_after_submit()`**：在等待上限內反覆檢查三件事，回傳狀態字串
   - 網址已是確認頁 → `confirmed`
   - `nodriver_ticketplus_accept_order_fail()` 偵測到失敗對話方塊 → `order_fail`
   - `nodriver_ticketplus_check_queue_status()` 偵測到排隊 → `queue`
   - 等待上限內都沒發生 → `timeout`
2. **結果是 `order_fail`**：重新整理頁面，下一輪重新選票
3. **結果是 `queue`**：進入 `_ticketplus_monitor_queue()`
   - 每隔隨機 5 到 10 秒重新檢查一次排隊狀態
   - 等待期間以較短的間隔檢查網址是否變動、失敗對話方塊是否出現
   - 回傳 `confirmed`、`order_fail`、`queue_end`（排隊用字消失）或 `timeout`
   - 監控總時間上限為 600 秒（`CONST_TICKETPLUS_QUEUE_MONITOR_MAX`），到時回傳 `timeout`、回到主迴圈
4. **排隊監控的結果是 `order_fail`**：同樣重新整理頁面

排隊判定（`nodriver_ticketplus_check_queue_status()`）：

1. 頁面可見文字含 `CONST_TICKETPLUS_QUEUE_KEYWORDS` 的任一用字，或可見的對話方塊含排隊用字 → 視為排隊
2. 可見的對話方塊含 `CONST_TICKETPLUS_FAILURE_KEYWORDS` 的任一用字 → 一律判為**非排隊**

### 注意事項

- **只有遮罩層不算排隊**（#389）。Vuetify 的每個對話方塊與載入遮罩都會畫 `.v-overlay__scrim`，舊寫法把它當成排隊訊號，訂單失敗對話方塊因此被誤判成排隊，監控迴圈永遠出不來。現在只由排隊用字決定，遮罩只出現在除錯資訊中。
- **讀文字要用 `innerText`，並且只看可見的對話方塊。** Vuetify 會把已關閉的對話方塊留在頁面上，用 `textContent` 會讀到隱藏節點的文字，一個早就關掉的排隊對話方塊就能讓判定永遠成立。
- **失敗用字與排隊判定共用同一份清單。** 兩邊各自維護清單時，同一個對話方塊曾經同時被當成失敗與排隊。
- **排隊監控必須有上限。** 排隊用字包含「請稍候」「處理中」這類很常見的字，未來任何帶有這些字的對話方塊都可能讓迴圈卡住；卡住期間主迴圈不會執行，停止按鈕也無效（迴圈內只檢查暫停）。
- **失敗對話方塊不能跟著 5 到 10 秒的節奏檢查。** 它擋住整個頁面的點擊，所以在等待期間以短間隔另外檢查。
- **這些函式回傳的是狀態字串，不是布林值**；只有 `nodriver_ticketplus_check_queue_status()` 回傳布林值。

---

## 特殊設計 2: 訂單失敗對話方塊

### 流程

負責函式：`nodriver_ticketplus_accept_order_fail()`

1. 掃描頁面上**可見**的對話方塊
2. 文字含 `CONST_TICKETPLUS_FAILURE_KEYWORDS` 任一用字時視為訂單失敗
3. 在該對話方塊內找文字含 `CONST_TICKETPLUS_DISMISS_BUTTON_TEXTS` 任一用字的按鈕並按下
4. 回傳三種結果：有失敗對話方塊、沒有、無法判斷（執行頁面腳本失敗）

### 注意事項

- **用字清單以常數為準**，本文件不列出，新增用字請改常數。
- **失敗用字刻意不含單純的「系統忙碌」這類說法。** 排隊頁也會出現同樣的字，誤判會重新整理頁面、丟掉排隊位置。
- **找不到關閉按鈕時仍回報「有失敗對話方塊」**，呼叫端會重新整理頁面。
- **「無法判斷」要和「沒有」分開處理。** 無法判斷時 `nodriver_ticketplus_main()` 這一輪不送單，避免在狀態不明時送出。

---

## 特殊設計 3: 區域與票數選擇

### 流程

1. **`nodriver_ticketplus_order()` 拆關鍵字**：以 `parse_keyword_string_to_array()`（`src/util.py`）把「區域關鍵字」解析成清單，一次只把一個關鍵字傳給 `nodriver_ticketplus_unified_select()`，選到就停止；沒有關鍵字時以空字串呼叫一次
2. **`nodriver_ticketplus_unified_select()` 處理單一關鍵字**：
   1. 等票區元素出現（期間持續檢查暫停）
   2. 依頁面結構走兩條路之一：有展開面板時處理最內層的票區面板；否則處理帶加號按鈕的票種列
   3. 濾掉符合「排除關鍵字」與已售完的項目
   4. 收集**所有**比對到關鍵字的項目，依「區域排序方式」挑一個
   5. 沒比對到時：「區域自動遞補」關閉就回報失敗；開啟就從所有可用項目中依排序方式挑選
   6. 面板尚未展開時先點選展開，再連按加號按鈕，次數等於「張數」
   7. 展開後還找不到加號按鈕時重試數次；展開的面板顯示已售完就停止重試（#430）
3. **沒選到時**：等待「自動刷新頁面間隔(秒)」後，優先按頁面上的更新按鈕，沒有才整頁重新整理；間隔為 0 時不重新整理（#396）

### 注意事項

- **版面偵測的結果不影響選擇。** `nodriver_ticketplus_detect_layout_style()` 回傳的是含 `style`、`found`、`button_enabled` 等欄位的 dict，`nodriver_ticketplus_order()` 目前只把它寫進除錯記錄。
- **票數是用加號按鈕點出來的**，不是填數字到輸入框。
- **比對到多個項目時不再固定取最上面那個**（#416），改為全部收集後依「區域排序方式」挑選。
- **一個關鍵字最多只看前兩個以空白分隔的字詞**（AND 比對），第三個之後的字詞不會被比對。
- **「區域自動遞補」在所有關鍵字都沒比對到後才啟用。** `nodriver_ticketplus_order()` 依序嘗試每個關鍵字，只有最後一個允許 `nodriver_ticketplus_unified_select()` 遞補（`allow_fallback` 參數）。
- **設定檔裡的關鍵字必須是加引號、以逗號分隔的格式。** 解析失敗時清單是空的，等同沒有設定關鍵字。在設定介面輸入時以分號分隔即可。
- **`nodriver_ticketplus_order()` 有防重入。** `_state` 記錄票已選定後就直接返回，避免主迴圈重複加票。

---

## 特殊設計 4: 日期選擇

### 流程

負責函式：`nodriver_ticketplus_date_auto_select()`

1. 等場次清單出現，濾掉符合「排除關鍵字」、沒有購買按鈕或已售完的場次
2. **主要做法**：從頁面的 Vue 資料讀出已載入完成的場次，比對「日期關鍵字」後直接前往該場次的訂購頁網址
3. **備援做法**：主要做法沒有結果時，改為在場次列中比對關鍵字並點選購買按鈕，沒有關鍵字或遞補時依「日期排序方式」挑選
4. 沒有可購買的場次時，等待「自動刷新頁面間隔(秒)」後按更新按鈕或重新整理

### 注意事項

- **場次清單在頁面載入後才出現。** 太早判定清單是空的會在內容出現前就重新整理，形成空白頁重新整理的迴圈，所以先輪詢等待。
- **排除在比對之前做。** 先把排除的場次拿掉，關鍵字比對與遞補共用同一份乾淨的清單，被排除的場次才不會被遞補選到。
- **主要做法不套用「日期排序方式」。** 它取第一個比對到的場次；「日期自動遞補」開啟且都沒比對到時取第一個已載入的場次。
- **函式內有一個已知的假場次 ID 清單。** 讀到時不會前往訂購頁，只在記錄中警告。

---

## 特殊設計 5: 代碼框（優惠代碼與信用卡卡號前綴）

### 挑戰

訂購頁的代碼框在票數選定後才由 Vue 掛載。同一個容器可能是加購序號欄，也可能是卡友專區的信用卡驗證欄，只能靠標籤文字與 placeholder 分辨。

### 流程

負責函式：`nodriver_ticketplus_order_exclusive_code()`

1. 「優惠代碼」（`advanced.discount_code`）與「信用卡卡號前綴(數字)」（`contact.credit_card_prefix`）都沒設定時直接略過
2. 輪詢等代碼框出現，讀出每個欄位的標籤、placeholder、現有值與長度上限
3. `_classify_exclusive_code_field()` 依欄位文字決定填什麼，判斷順序如下：

| 順序 | 欄位文字 | 填入 |
|------|---------|------|
| 1 | placeholder 含 `CONST_TICKETPLUS_ANSWER_PLACEHOLDER` | **不填**（問答題，要的是答案不是代碼）|
| 2 | 含 `CONST_TICKETPLUS_DISCOUNT_STRONG_KEYWORDS` | 優惠代碼 |
| 3 | 含 `CONST_TICKETPLUS_CARD_KEYWORDS` | 信用卡卡號前綴 |
| 4 | 含 `CONST_TICKETPLUS_DISCOUNT_KEYWORDS` | 優惠代碼 |
| 5 | 以上皆無 | 只設了優惠代碼時填入；兩者都設或只設卡號前綴時**不填** |

4. 欄位文字指明碼數時（`CONST_TICKETPLUS_CARD_PREFIX_LENGTHS`），`_get_ticketplus_card_prefix_length()` 取得碼數，設定值較長就截到該長度
5. 以 `CONST_NATIVE_INPUT_SETTER_JS`（`src/nodriver_common.py`）填值，並檢查實際填入的欄位數

### 注意事項

- **比對前先去掉欄位文字裡的空白**（`_normalize_ticketplus_field_text()`），標籤中間夾了空白或換行時才不會比對不到。
- **序號用字要先於卡片用字判斷。** 卡片驗證欄不會叫做序號，但「信用卡優惠序號」這種活動很常見，它是序號欄。
- **代碼框是必填，空著就無法送出**（#434）。所以用字不認得、而設定裡只有優惠代碼一個候選值時，直接填入。
- **「信用卡卡號前綴(數字)」是共用設定，同時被 ibon 讀取**（見 [iBon 參考](ibon-reference.md)），使用者常是順便帶著的，因此不往不認得的欄位填。更動這個欄位的長度、格式或語意之前，要先搜尋所有讀取它的平台。
- **欄位已有值就不覆寫**（平台可能預填）；設定值長度超過欄位長度上限時不填。
- **不填的時候除錯記錄會印出標籤與 placeholder**，回報後即可擴充對應的常數。

---

## 代碼框出現條件與場次掃描

> 本節是對遠大網站的觀察記錄（2026-10 實測），內容無法由本專案的程式碼驗證，網站改版後可能失效。

購票頁的代碼框由遠大前端依場次設定決定，不登入就能從公開 API 查到：

| 條件 | 來源 |
|------|------|
| 場次 `transactionValidType` 有值（實測為 `sk00000523` 這類 key，不是 `"serial"`） | `config/api/v1/get?eventId=…&sessionId=…` → `result.session[]` |
| 選到的票種帶 `serialKey` | 購票頁商品資料（需登入，未實測） |
| 標題：`SNDescription[serialKey].tw.title`；為空時顯示預設「請輸入專屬代碼」 | 同場次資料 |

掃描流程（Chrome DevTools MCP 在 ticketplus.com.tw 頁面內執行即可，同源 CORS）：

1. `apis.ticketplus.com.tw/config/api/v1/getS3?path=main/mainEvents.json` → `allEventId`（32 碼 hex）
2. 每個活動 `getS3?path=event/<hex>/sessions.json` → 場次 hex ID
3. hex ID 需解密成 `e000001555`／`s000002310` 格式才能查 `config/api/v1/get`：
   AES-128-CBC，key 與 iv 寫在前端 `app.*.js` 的 webpack 模組 `9263`（版本更新可能變動，以前端為準）
4. `config/api/v1/get?eventId=<e…>&sessionId=<s…,s…>` → 篩 `transactionValidType` 非空的場次

2026-10-15 實測：85 個活動、136 場，帶序號的 6 場標題都含「序號」（加購序號、限定特別活動序號），
沒有 `SNDescription` 為空、會顯示「專屬代碼」預設標題的場次。

---

## 設定範例

帳號密碼在設定介面的「遠大」欄位填寫，存放於 `accounts.ticketplus_account` 與 `accounts.ticketplus_password`；帳號是手機號碼。

```json
{
  "homepage": "https://ticketplus.com.tw/activity/xxx",
  "ticket_number": 2,
  "date_auto_select": {
    "enable": true,
    "date_keyword": "\"12/25\"",
    "mode": "random"
  },
  "area_auto_select": {
    "enable": true,
    "area_keyword": "\"VIP區\",\"搖滾區\",\"一般區\"",
    "mode": "random"
  },
  "contact": {
    "credit_card_prefix": "your_card_prefix"
  },
  "accounts": {
    "ticketplus_account": "your_phone_number",
    "ticketplus_password": "your_password"
  },
  "advanced": {
    "discount_code": "your_code",
    "auto_reload_page_interval": 3,
    "verbose": true
  }
}
```

| 設定鍵 | 設定介面上的名稱 |
|--------|----------------|
| `accounts.ticketplus_account`、`accounts.ticketplus_password` | 遠大（帳號、密碼）|
| `advanced.discount_code` | 優惠代碼 |
| `contact.credit_card_prefix` | 信用卡卡號前綴(數字) |
| `advanced.auto_reload_page_interval` | 自動刷新頁面間隔(秒) |
| `advanced.verbose` | 輸出除錯訊息 |

---

## 功能與負責函式對照

選擇器會隨網站改版變動，這裡只列出「哪個功能由哪個函式負責」，選擇器請直接看函式內容。

| 功能 | 負責函式 | 備註 |
|------|---------|------|
| 登入 | `nodriver_ticketplus_account_auto_fill()` | 填表由 `nodriver_ticketplus_account_sign_in()` 負責；區碼是 +886 時才自動送出 |
| 日期／場次 | `nodriver_ticketplus_date_auto_select()` | 優先由 Vue 資料直接前往訂購頁 |
| 票區與票數 | `nodriver_ticketplus_unified_select()` | 展開面板與票種列共用 |
| 代碼框 | `nodriver_ticketplus_order_exclusive_code()` | 分類由 `_classify_exclusive_code_field()` 負責 |
| 同意條款 | `nodriver_ticketplus_ticket_agree()` | 依核取方塊的標籤文字判斷，行銷、訂閱、加購類不勾；點選後確認已勾選 |
| 下一步按鈕 | `nodriver_ticketplus_click_next_button_unified()` | 按鈕存在但停用時短暫輪詢；頁面腳本在 `CONST_TICKETPLUS_NEXT_BUTTON_JS` |
| 送出後等待 | `_ticketplus_wait_after_submit()` | |
| 排隊判定 | `nodriver_ticketplus_check_queue_status()` | 遮罩層不參與判定（#389）|
| 排隊監控 | `_ticketplus_monitor_queue()` | |
| 訂單失敗對話方塊 | `nodriver_ticketplus_accept_order_fail()` | 用字在 `CONST_TICKETPLUS_FAILURE_KEYWORDS`、`CONST_TICKETPLUS_DISMISS_BUTTON_TEXTS` |
| 實名驗證對話方塊 | `nodriver_ticketplus_accept_realname_card()` | |
| 推薦活動對話方塊 | `nodriver_ticketplus_accept_other_activity()` | |
| 確認頁 | `nodriver_ticketplus_confirm()` | |

---

## 故障排除

### 一直卡在排隊

**症狀**：按下一步之後畫面停在排隊，程式沒有其他動作
**原因**：排隊期間程式只監控、不操作，這是正常現象（`_ticketplus_monitor_queue()`）
**解法**：
1. 檢視記錄是否出現 `[TICKETPLUS SUBMIT WAIT] Platform queue detected`；排隊結束時會出現 `[TICKETPLUS QUEUE END]` 開頭的記錄
2. 確認網路連線穩定
3. 排隊監控最長 600 秒（`CONST_TICKETPLUS_QUEUE_MONITOR_MAX`），逾時後回到主迴圈重新判斷頁面，不需要手動操作

### 展開面板沒有被選到

**症狀**：訂購頁的票區面板沒有被展開，也沒有加票
**原因**：目標區域已售完，或沒有符合「區域關鍵字」的區域（`nodriver_ticketplus_unified_select()`）
**解法**：
1. 啟用「輸出除錯訊息」，檢視 `[TICKETPLUS AREA]` 與 `[TICKETPLUS STRICT]` 開頭的記錄
2. 記錄顯示目標區域已售完或沒有符合的區域時，程式會等待後更新票數再試；需要改選其他區域請開啟「區域自動遞補」
3. 確認「區域關鍵字」的寫法（見特殊設計 3 的注意事項）

### 優惠序號或信用卡卡號前綴沒有被填入

**症狀**：訂購頁的代碼框是空的，程式沒有填入任何值
**原因**：兩種欄位讀不同的設定，值填在另一個設定裡（`nodriver_ticketplus_order_exclusive_code()`）
**解法**：
1. 確認填的是對的設定：加購序號、優惠序號填在「優惠代碼」；卡友驗證填在「信用卡卡號前綴(數字)」
2. 仍然沒填時，啟用「輸出除錯訊息」並檢視 `[TICKETPLUS EXCLUSIVE CODE]` 開頭的記錄，裡面會寫出不填的原因與欄位文字；判斷規則見特殊設計 5

---

## 相關文件

- [機制 11：排隊與付款 (Stage 11)](../../03-mechanisms/11-queue-payment.md) — 排隊偵測詳解
- [機制 05：區域選擇 (Stage 5)](../../03-mechanisms/05-area-selection.md) — 展開面板處理
- [函式結構分析與平台索引](../../02-development/structure.md) — TicketPlus 函式索引
- [搶票自動化標準功能定義](../../02-development/ticket_automation_standard.md) — 完整流程規範
