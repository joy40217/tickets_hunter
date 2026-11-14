# 平台實作參考：iBon

**文件說明**：iBon 平台的實作參考，涵蓋 closed Shadow DOM 的讀取與點選、新舊兩種頁面架構、live.map 快速路徑、驗證碼、驗證問題與卡友驗證等技術重點。
**最後更新**：2026-11-13

> **閱讀方式**：本文件只說明流程、設計原因與容易踩到的陷阱，並指出負責的函式。
> 實際的選擇器、等待時間與判斷條件以 `src/platforms/ibon.py` 內對應函式為準，本文件不複製程式碼，避免兩邊不一致。

---

## 平台概述

**平台名稱**：iBon（票券通路）
**關聯網站**：
- `ticket.ibon.com.tw` - 售票主站（活動頁、新版 Event／EventBuy 頁）
- `orders.ibon.com.tw` - 舊版 .aspx 訂購頁（UTK02 系列）
- `tour.ibon.com.tw` - 旅遊／會展，另有 `nodriver_tour_ibon_*` 專用函式

**主要特色**：
- **closed Shadow DOM**：一般的 DOM 查詢讀不到內容，需要改用 CDP
- **DOMSnapshot 平坦化**：把整頁攤平後再找元素，是讀取 Shadow DOM 內容的主要做法
- **兩種頁面架構**：Event 頁面（新版，Angular SPA）+ .aspx 頁面（舊版）

**完成度**：100% ✅
**推薦作為**：Shadow DOM 處理、DOMSnapshot API 的參考實作

---

## 平台特性

### 核心特點
✅ **優勢**：
- 以 Cookie 登入，不需要處理帳號密碼表單
- 舊版訂購頁可由 CDN 上的 live.map 取得區域資料，直接跳過區域頁
- 驗證碼是 4 位數字，OCR 結果可以用長度與字元類型先過濾

⚠️ **挑戰**：
- closed Shadow DOM，讀取與點選都要走 CDP
- 新版（Event／EventBuy）與舊版（.aspx）兩套頁面並存，區域選擇各有一個函式
- 頁面會跳出原生 `alert`（首頁公告、驗證碼錯誤、售完），沒有處理會卡住後續操作
- 可能出現驗證問題頁、卡友優先驗證頁、Queue-IT 排隊頁

---

## 核心函式索引

除非另外註明，函式都在 `src/platforms/ibon.py`；找函式請直接搜尋名稱。

| 階段 | 函式名稱 | 說明 |
|------|---------|------|
| Main | `nodriver_ibon_main()` | 主控制流程（URL 路由）|
| Stage 2 | `nodriver_ibon_login()` | 以 CDP 寫入 `ibonqware` Cookie，並確認 Cookie 確實存在 |
| Stage 4 | `nodriver_ibon_date_auto_select()` | 日期選擇進入點：先試 pierce 版，失敗再試 DOMSnapshot 版 |
| Stage 4 | `nodriver_ibon_date_auto_select_pierce()` | 日期選擇（CDP DOM 搜尋）|
| Stage 4 | `nodriver_ibon_date_auto_select_domsnapshot()` | 日期選擇（DOMSnapshot）|
| Stage 5 | `nodriver_ibon_event_area_auto_select()` | 區域選擇（新版 Event 頁面）|
| Stage 5 | `nodriver_ibon_area_auto_select()` | 區域選擇（舊版 .aspx 頁面）|
| Stage 6 | `nodriver_ibon_wait_for_select_elements()` | 等待票數下拉選單出現 |
| Stage 6 | `nodriver_ibon_ticket_number_auto_select()` | 票種比對與票數設定 |
| Stage 7 | `nodriver_ibon_captcha()` | 驗證碼主流程（含重試迴圈）|
| Stage 7 | `nodriver_ibon_auto_ocr()` | 取圖、辨識、填入的單次流程 |
| Stage 7 | `nodriver_ibon_keyin_captcha_code()` | 驗證碼輸入與送出 |
| Stage 7 | `nodriver_ibon_refresh_captcha()` | 換一張驗證碼圖片（目前沒有任何呼叫點，見特殊設計 5）|
| Stage 8 | `nodriver_ibon_verification_question()` | 驗證問題主流程 |
| Stage 8 | `nodriver_ibon_fill_verify_form()` | 驗證表單填寫（單欄位／雙欄位）|
| Stage 8 | `nodriver_ibon_card_vaildate()` | 卡友優先驗證頁填入信用卡卡號前綴 |
| Stage 9 | `nodriver_ibon_ticket_agree()` | 同意條款勾選 |
| Stage 10 | `nodriver_ibon_purchase_button_press()` | 按下購票／下一步按鈕 |
| Util | `nodriver_ibon_check_sold_out()` | 售完偵測（活動層級）|
| Util | `nodriver_ibon_check_sold_out_on_ticket_page()` | 售完偵測（票數頁）|
| Util | `nodriver_ibon_navigate_on_sold_out()` | 售完後回到區域選擇頁 |
| Util | `nodriver_ibon_allow_not_adjacent_seat()` | 勾選允許不連續座位 |
| Util | `register_ibon_alert_handler()` | 註冊原生 `alert` 的全域處理器 |
| Util | `dismiss_pending_ibon_dialog()` | 關閉註冊處理器之前就已經跳出的 `alert` |
| Util | `_ibon_cap_wait_by_reload_interval()` | 依重新整理間隔縮短等待時間（見特殊設計 8）|
| Tour | `nodriver_tour_ibon_event_detail()` | tour.ibon 活動頁：按下購票按鈕 |
| Tour | `nodriver_tour_ibon_options()` | tour.ibon 選項頁：票數、加入訂購、確認付款方式 |
| Tour | `nodriver_tour_ibon_checkout()` | tour.ibon 結帳頁：填姓名與手機、勾選條款、下一步 |

共用函式（不在 `ibon.py`）：

| 函式名稱 | 位置 | 說明 |
|---------|------|------|
| `nodriver_get_captcha_image_from_dom_snapshot()` | `src/nodriver_common.py` | 用 DOM 快照找到驗證碼圖片並截圖，與 KHAM 共用 |
| `wait_before_reload()` | `src/nodriver_common.py` | 重新整理前的等待，按下暫停或停止時會提早結束 |
| `check_and_handle_pause()` | `src/nodriver_common.py` | 暫停檢查 |
| `nodriver_check_checkbox()` | `src/nodriver_common.py` | 勾選核取方塊 |
| `extract_answer_by_question_pattern()` | `src/util.py` | 依問題文字取出答案的前／末 N 碼 |
| `get_answer_list_from_user_guess_string()` | `src/util.py` | 讀取「使用者自定字典」的答案清單 |
| `get_answer_list_from_question_string()` | `src/util.py` | 從問題文字推測答案 |
| `ibon_fetch_and_parse_livemap()` | `src/util.py` | 下載並解析 live.map |
| `ibon_livemap_select_area()` | `src/util.py` | 從 live.map 資料挑選區域 |
| `ibon_build_skip_url()` | `src/util.py` | 組出直接前往票數頁的網址 |
| `reset_row_text_if_match_keyword_exclude()` | `src/util.py` | 排除關鍵字比對 |
| `get_target_item_from_matched_list()` | `src/util.py` | 依排序方式從候選清單取一個 |
| `nodriver_goto_homepage()` | `src/nodriver_tixcraft.py` | 啟動時前往首頁，ibon 的 Cookie 登入在這裡觸發 |

---

## URL 路由表

路由全部寫在 `nodriver_ibon_main()`，依網址內容由上往下判斷。判斷活動頁與 .aspx 訂購頁時，會先去掉網址結尾的斜線再計算路徑段數，結尾多一個斜線不影響頁面型別的判斷。

| URL 模式 | 頁面型別 | 處理方式 |
|---------|---------|---------|
| 網址含 `queue-it.net` | Queue-IT 排隊頁 | 只記錄進入與離開的時間，不做任何操作 |
| `huiwan.ibon.com.tw` 且含 `loginhuiwan` | 被導回登入頁 | `nodriver_ibon_login()` 重新寫入 Cookie，再回到 `ticket.ibon.com.tw` 首頁 |
| `ticket.ibon.com.tw` 首頁、`/index/entertainment` | 被踢回首頁 | 設定的「網址」不是首頁時，轉回「網址」|
| `tour.ibon.com.tw/event/{id}` | 旅遊活動頁 | `nodriver_tour_ibon_event_detail()` |
| `tour.ibon.com.tw/event/{id}/options` | 旅遊選項頁 | `nodriver_tour_ibon_options()` |
| `tour.ibon.com.tw/event/{id}/checkout` | 旅遊結帳頁 | `nodriver_tour_ibon_checkout()` |
| `/ActivityInfo/Details/{id}` | 活動頁（日期選擇）| `nodriver_ibon_date_auto_select()`，沒選到時等待後重新整理 |
| `ibon.com.tw/error.html?` | 錯誤頁 | 回上一頁 |
| `/UTK02/UTK0201_0.aspx?rn=…&PERFORMANCE_ID=…&PRODUCT_ID=…` | 驗證問題頁 | `nodriver_ibon_verification_question()` |
| `ticket.ibon.com.tw/Vaildate/…` | 卡友優先驗證頁 | `nodriver_ibon_card_vaildate()` |
| `/UTK02/UTK0201_*.aspx`、`/UTK02/UTK0202_*.aspx`，含 `PERFORMANCE_ID=`、不含 `PERFORMANCE_PRICE_AREA_ID=` | 舊版區域選擇 | live.map 快速路徑，失敗再走 `nodriver_ibon_area_auto_select()` |
| 同上，含 `PERFORMANCE_PRICE_AREA_ID=` | 舊版票數頁 | 售完檢查、票數、驗證碼、送出（見特殊設計 4、5）|
| `ticket.ibon.com.tw/Event/{eventId}/{sessionId}` | 新版區域選擇 | `nodriver_ibon_event_area_auto_select()` |
| `ticket.ibon.com.tw/EventBuy/{eventId}/{sessionId}/{areaId}` | 新版票數頁 | `nodriver_ibon_ticket_number_auto_select()`、`nodriver_ibon_captcha()`、`nodriver_ibon_purchase_button_press()` |
| 其餘 `/UTK02/UTK020*.aspx`（`UTK0207_` 付款步驟除外）| 條款頁 | `nodriver_ibon_ticket_agree()`；勾選成功且頁面沒有「實名制」字樣時按下繼續按鈕 |
| `/UTK02/UTK0206_.aspx` | 結帳頁 | 播放音效、送出 Discord／Telegram 通知；「無圖形界面模式」時另外開啟瀏覽器顯示該頁 |

注意事項：

- **「Vaildate」是 ibon 網址本身的拼字**，不是筆誤，函式名稱 `nodriver_ibon_card_vaildate()` 沿用同樣的拼法，搜尋時不要自動更正。
- **被踢回首頁時的轉址有節流**：兩次轉址之間至少間隔「自動刷新頁面間隔(秒)」，該值不大於 0 時改用 3 秒，避免每一輪主迴圈都重新導向。
- **結帳頁不會自動付款**，偵測到之後只發通知。

---

## 特殊設計 1: closed Shadow DOM 的讀取與點選

### 挑戰

ibon 的購票按鈕、區域表格、驗證碼圖片位在 closed Shadow DOM 內。`document.querySelector` 與 `tab.query_selector()` 都讀不到，元素的 `shadowRoot` 也是 `null`。

### 流程

讀取與點選是兩件事，分別用不同的 CDP 指令：

1. **讀**：`DOMSnapshot.captureSnapshot` 把整頁（包含 Shadow DOM 內容）攤平成陣列，再用 Python 走訪節點名稱、屬性與文字，找出需要的列或按鈕，並記下它的 `backend_node_id`
2. **換 ID**：先取得文件樹（`pierce=True`），再把快照裡的 `backend_node_id` 換成可操作的 `node_id`
3. **點**：把元素捲進畫面，取得即時座標後送出滑鼠點擊；日期按鈕則是把節點轉成遠端物件後直接呼叫元素的 click 方法

以下幾行節錄自 `nodriver_ibon_area_auto_select()`，中間省略了取出 `node_id` 與計算中心點座標的程式：

```python
documents, strings = await tab.send(cdp.dom_snapshot.capture_snapshot(
    computed_styles=[],
    include_paint_order=True,
    include_dom_rects=True
))
document = await tab.send(cdp.dom.get_document(depth=-1, pierce=True))
result = await tab.send(cdp.dom.push_nodes_by_backend_ids_to_frontend(backend_node_ids=[backend_node_id]))
box_model = await tab.send(cdp.dom.get_box_model(node_id=node_id))
await tab.mouse_click(x, y)
```

### 注意事項

- **快照不是即時 DOM。** 頁面變動後快照不會跟著更新，所以每次進入選擇函式都重新擷取一次，點選前也重新取座標，不使用快照裡的版面位置。
- **換 ID 之前一定要先取文件樹。** 沒有先呼叫 `DOM.getDocument`，`pushNodesByBackendIdsToFrontend` 換不到 `node_id`，函式會直接返回、不點選。
- **DOMSnapshot 不是 ibon 專用。** KHAM 的驗證碼取圖也用同一個共用函式 `nodriver_get_captcha_image_from_dom_snapshot()`。
- **不是所有地方都需要 CDP。** 票數下拉選單、驗證碼輸入框、驗證問題表單在一般 DOM 內，這些函式直接用 `tab.evaluate()` 與 `tab.query_selector()`。修改前先確認目標元素在不在 Shadow DOM 內。

---

## 特殊設計 2: 日期選擇（兩種做法依序嘗試）

### 流程

進入點：`nodriver_ibon_date_auto_select()`

1. 先呼叫 `nodriver_ibon_date_auto_select_pierce()`
2. 回傳失敗或發生例外時，改呼叫 `nodriver_ibon_date_auto_select_domsnapshot()`
3. 兩者都沒選到時，由 `nodriver_ibon_main()` 以 `wait_before_reload()` 等待「自動刷新頁面間隔(秒)」後重新整理

兩個函式的判斷步驟相同：

1. 輪詢等待購買按鈕出現（等待上限見特殊設計 8）
2. 取得每個按鈕所在列的完整文字，包含日期與場次名稱
3. 濾掉停用的按鈕，以及符合「排除關鍵字」的列
4. 依「日期關鍵字」的順序逐一比對，第一個比對到的場次立即選定，不再看後面的關鍵字
5. 都沒比對到時：「日期自動遞補」開啟就從所有可用場次中依「日期排序方式」挑一個；關閉就回傳失敗
6. 點選按鈕

### 注意事項

- **函式名稱裡的 pierce 容易誤會。** `nodriver_ibon_date_auto_select_pierce()` 實際上是用 CDP 的 DOM 搜尋（`performSearch`）找按鈕，取文件樹時並沒有帶 `pierce=True`。
- **比對用的是整列文字，不只是日期。** 同一天有多個場次（例如單日票、雙日票）時，可以用場次名稱當關鍵字區分。
- **「日期排序方式」只在沒有關鍵字、或遞補時才生效。** 關鍵字比對到時固定取第一個比對到的場次。
- **間隔設為 0 就不會自動重新整理**（#396）。沒選到日期時只會在下一輪主迴圈重新嘗試。

---

## 特殊設計 3: 區域選擇（兩種頁面、關鍵字迴圈在主流程）

### 挑戰

新版 Event 頁面與舊版 .aspx 頁面的區域表格結構不同，各有一個選擇函式；兩者的參數與回傳值相同。

| 項目 | Event 頁面（新版）| .aspx 頁面（舊版）|
|------|------------------|------------------|
| 負責函式 | `nodriver_ibon_event_area_auto_select()` | `nodriver_ibon_area_auto_select()` |
| 進入前的檢查 | 等區域表格的列出現 | 排除驗證問題頁、等 Cloudflare 驗證結束、等表格列數穩定 |
| 特殊結構 | 所有區域可能擠在同一列，每 4 格為一組 | 一列一個區域 |

### 流程

1. **`nodriver_ibon_main()` 拆關鍵字**：把「區域關鍵字」解析成清單，一次只把**一個**關鍵字傳給選擇函式
2. **選擇函式處理單一關鍵字**：
   1. DOMSnapshot 讀出每一列的區域名稱、票價、剩餘座位
   2. 濾掉停用、已售完、符合「排除關鍵字」、以及剩餘座位少於「張數」的區域
   3. 以空白分隔的字詞做 AND 比對（比對對象是區域名稱加票價），收集**所有**比對到的區域
   4. 依「區域排序方式」從比對到的區域中挑一個
   5. 以 CDP 點選該列（做法見特殊設計 1）
3. **回傳兩個值**：是否需要重新整理、是否已選到區域
4. **主流程決定下一步**：不需要重新整理就停止迴圈；所有關鍵字都失敗且「區域自動遞補」開啟時，再以空關鍵字呼叫一次；仍需要重新整理時，等待「自動刷新頁面間隔(秒)」後重新整理

### 注意事項

- **選擇函式裡不能再用逗號拆關鍵字。** 傳進來的已經是單一關鍵字，票價這類本身含逗號的關鍵字（例如 `5,600`）再拆一次就會變成兩個不相干的字。
- **比對到多個區域時不再固定取最上面那個**（#416）。舊寫法比對到第一個就停，「區域排序方式」設成由下而上、中間或隨機都沒有作用；現在是全部收集後再依排序方式挑選。
- **「區域自動遞補」開啟時，排在後面的關鍵字可能不會被嘗試。** 選擇函式內部在關鍵字沒比對到、但還有可用區域時，就會直接從所有可用區域中挑選並點選，主流程收到「已選到」後便停止迴圈。需要嚴格依關鍵字順序時請關閉遞補。
- **設定檔裡的關鍵字必須是加引號、以逗號分隔的格式。** 主流程以 JSON 陣列的方式解析，格式不對時清單會是空的，結果是完全不選區域。在設定介面輸入時以分號分隔即可，介面會自動轉成這個格式。
- **舊版函式偵測到驗證問題頁或 Cloudflare 驗證時，回傳「不需重新整理、未選到」**，讓主迴圈重新判斷網址，而不是把驗證頁重新整理掉。

---

## 特殊設計 4: live.map 快速路徑與售完處理

### 流程

舊版 .aspx 區域頁在走 DOM 流程之前，`nodriver_ibon_main()` 會先嘗試快速路徑：

1. `ibon_fetch_and_parse_livemap()`（`src/util.py`）從 CDN 下載該場次的 live.map，解析出每個區域的名稱、票價、剩餘數量
2. `ibon_livemap_select_area()`（`src/util.py`）套用剩餘數量、「排除關鍵字」、「區域關鍵字」與「區域排序方式」，挑出一個區域
3. `ibon_build_skip_url()`（`src/util.py`）組出票數頁網址，直接前往，略過區域頁的 DOM 解析
4. 沒有資料或沒有符合的區域時，退回一般的 DOM 流程（特殊設計 3）

到了票數頁之後：

1. `nodriver_ibon_wait_for_select_elements()` 等票數下拉選單出現
2. `nodriver_ibon_check_sold_out_on_ticket_page()` 判斷是否售完
3. 售完時 `nodriver_ibon_navigate_on_sold_out()` 回到區域選擇頁，再等待「自動刷新頁面間隔(秒)」
4. 有票時依序處理：允許不連續座位、`nodriver_ibon_ticket_number_auto_select()`、`nodriver_ibon_captcha()`、`nodriver_ibon_purchase_button_press()`

### 注意事項

- **CDN 上的剩餘數量可能是舊的。** 快速路徑跳到票數頁後如果發現售完、又回到區域頁，該區域會被記入 `_state` 的失敗清單，下一輪不再選它，避免在同一個假有票的區域無限來回。
- **售完後不是重新整理同一頁。** 重新整理售完的票數頁只會一直看到售完，所以改為回到區域選擇頁，讓其他區域有機會被選到。
- **要先等下拉選單出現才判斷售完。** 頁面還沒載入完成時沒有任何下拉選單，直接判斷會誤判；「下拉選單存在但沒有可選數量」才算售完。
- **票種比對沿用「區域關鍵字」。** 票數頁有多個票種時，`nodriver_ibon_ticket_number_auto_select()` 用「區域關鍵字」比對票種名稱；只有一個可用票種時直接選它。設定的張數不在選項內時，改選可選的最大數量。
- **所有票種都被「排除關鍵字」排除時，排除會被忽略。** 函式會退回未排除前的可用票種清單，而不是放棄選擇。

---

## 特殊設計 5: 驗證碼

### 流程

`nodriver_ibon_captcha()`（重試迴圈）→ `nodriver_ibon_auto_ocr()`（單次流程）：

1. **確認票數已選**：票數沒選時先呼叫 `nodriver_ibon_ticket_number_auto_select()`，因為驗證碼錯誤後 ibon 會清空票數
2. **取圖**：`nodriver_get_captcha_image_from_dom_snapshot()`（`src/nodriver_common.py`，與 KHAM 共用）
3. **辨識**：`ocr.classification()`，結果只保留數字
4. **填入**：答案是 4 個字元時，由 `nodriver_ibon_keyin_captcha_code()` 填入；「自動送出」開啟時同一個函式會接著按下送出按鈕
5. **判斷對錯**：送出前後網址相同就視為驗證碼錯誤，等 ibon 自己換圖後重新辨識
6. **重試上限**：迴圈最多 5 輪，辨識失敗累計 5 次時改為手動輸入

取圖函式內部的做法：

1. DOMSnapshot 找出網址含 `/pic.aspx?TYPE=` 的圖片；找不到時改找畫布元素（新版 EventBuy 頁）
2. 把元素捲進畫面，取得它的位置與大小
3. 擷取**整頁**截圖，再依元素位置與裝置像素比裁切出驗證碼

### 注意事項

- **不是區域截圖。** 程式內註明區域截圖對 closed Shadow DOM 無效，所以是整頁截圖後再裁切。裁切座標要乘上裝置像素比，高解析度螢幕上才不會裁錯位置。
- **取圖函式不在 `ibon.py`。** 舊文件提到的 nodriver_ibon_get_captcha_image_from_shadow_dom 已搬到 `src/nodriver_common.py` 並改名為 `nodriver_get_captcha_image_from_dom_snapshot()`；`ibon.py` 只留一個同名的別名指向它，`nodriver_ibon_auto_ocr()` 目前是透過這個別名呼叫。
- **驗證碼錯誤後不要手動換圖。** ibon 關閉錯誤 `alert` 後會自己換圖，再手動換一次會和它衝突，下一輪可能讀到舊圖。因此 `nodriver_ibon_refresh_captcha()` 雖然存在，目前沒有任何呼叫點。
- **長度不是 4 時只會重試，不會換圖。** 「自動送出」開啟時直接進入下一輪辨識，靠迴圈上限避免卡死。
- **送出前要有票數。** `nodriver_ibon_keyin_captcha_code()` 只有在任一票數下拉選單已選數量時才會按送出，並在按之前先呼叫頁面自己的驗證函式。
- **OCR 關閉時**只把游標放進驗證碼輸入框，等使用者手動輸入。

---

## 特殊設計 6: 驗證問題自動填寫

### 概述

購票流程中有時會出現驗證問題頁，要求輸入手機號碼末幾碼、信用卡前 6 碼、訂單號碼等資訊。

### 流程

負責函式：`nodriver_ibon_verification_question()`

1. 讀取頁面上每個輸入欄位對應的問題文字
2. `get_answer_list_from_user_guess_string()`（`src/util.py`）取得「使用者自定字典」的答案清單
3. `extract_answer_by_question_pattern()`（`src/util.py`）依問題文字取出前／末 N 碼
4. 答案清單是空的、且「自動猜測驗證問題」開啟時，改用 `get_answer_list_from_question_string()`（`src/util.py`）從問題文字推測
5. 有答案時交給 `nodriver_ibon_fill_verify_form()` 填入並送出；沒有答案時只把游標放進輸入框，等使用者手動輸入

### 答案來源與優先順序

1. **使用者自定字典**：設定介面的「使用者自定字典」欄位（`advanced.user_guess_string`）
2. **自動猜測**：「自動猜測驗證問題」（`advanced.auto_guess_options`），只有在字典沒有答案時才使用

### 前／末 X 碼提取

`extract_answer_by_question_pattern()` 回傳提取後的字串；問題文字不含下列寫法、或沒有夠長的答案時回傳 `None`，呼叫端就使用原本的答案。

| 問題寫法 | 取法 |
|---------|------|
| `末X碼`、`後X碼`、`最後X碼`、`末X位` | 取答案的最後 X 個字元 |
| `前X碼`、`首X碼`、`前X位` | 取答案的最前面 X 個字元 |

X 可以是阿拉伯數字，也可以是中文數字一到十。

| 測試案例 | 字典輸入 | 問題文字 | 填入的答案 |
|----------|----------|----------|----------|
| 手機末三碼 | `0912345678` | 請輸入手機末三碼 | `678` |
| 手機後四碼 | `0912345678` | 請輸入手機後4碼 | `5678` |
| 信用卡前6碼 | `123456` | 請輸入信用卡號前6碼 | `123456` |
| 訂單前4碼 | `D12345678` | 請輸入訂單號碼前4碼 | `D123` |
| 完整訂單號碼 | `D12345678` | 請輸入訂單號碼 | `D12345678` |

### 多欄位支援

頁面有 2 個輸入欄位、字典也有至少 2 個答案時，`nodriver_ibon_fill_verify_form()` 依順序把第 1 個答案填進第 1 個欄位、第 2 個答案填進第 2 個欄位。有多個問題時，每個問題只會從**同一個位置**的答案提取前／末 N 碼。

在設定介面輸入時以分號 `;` 分隔多個答案，例如 `123456;A123456789`。介面儲存到設定檔時會轉成加引號、以逗號分隔的格式。

### 注意事項

- **嘗試過的答案會記入失敗清單**（`_state` 的 `fail_list`）。單欄位時每次送出清單中第一個還沒試過的答案，避免每一輪主迴圈都送出同一個錯誤答案。
- **失敗清單在離開驗證頁後清空。** 目前網址既不是驗證問題頁也不是卡友驗證頁時，`nodriver_ibon_main()` 就會重設它。
- **這個函式不屬於 Shadow DOM 流程。** 問題與輸入框在一般 DOM 內，直接用 `tab.evaluate()` 讀寫。

---

## 特殊設計 7: 卡友優先驗證頁

### 流程

負責函式：`nodriver_ibon_card_vaildate()`

1. 同一個網址已經送出過就直接返回（防重入狀態存在 `_state`）
2. 取得要填的值：優先使用「信用卡卡號前綴(數字)」（`contact.credit_card_prefix`），沒有設定時改用「使用者自定字典」的第一個答案
3. 兩者都沒有時不動作，等使用者手動輸入
4. 輸入框還沒出現、或已經有值時不動作
5. 以 `CONST_NATIVE_INPUT_SETTER_JS`（`src/nodriver_common.py`）填值，填值失敗就不送出
6. 按下送出按鈕，並記下已送出的網址

### 注意事項

- **「信用卡卡號前綴(數字)」是共用設定。** 同一個設定值也被 TicketPlus 讀取（見 [TicketPlus 參考](ticketplus-reference.md)）。更動這個欄位的長度、格式或語意之前，要先搜尋所有讀取它的平台。
- **必須有防重入。** 主迴圈每秒會跑很多輪，送出後頁面還沒跳轉的期間，如果沒有記下已送出的網址，同一個值會被反覆送出。離開這個頁面後狀態會被清掉。
- **要用共用的 native setter 填值。** 程式內註明這樣頁面的資料繫結才會收到變更；填值函式回傳失敗時就不送出。

---

## 特殊設計 8: 等待時間與重新整理間隔

### 流程

ibon 各選擇函式裡的等待（等購買按鈕、等區域表格、等票數下拉選單、點選後等頁面跳轉）都經過 `_ibon_cap_wait_by_reload_interval()`：

1. 讀取「自動刷新頁面間隔(秒)」（`advanced.auto_reload_page_interval`）
2. 間隔大於 0、且比該處原本的等待時間短時，等待上限改為「間隔 + 0.2 秒」，但不低於各處自訂的下限
3. 其他情況（間隔為 0、或間隔比原本的等待時間長）維持原本的等待時間

實際的重新整理則統一由 `wait_before_reload()`（`src/nodriver_common.py`）等待間隔後執行。

### 注意事項

- **為什麼要縮短等待。** 使用者把間隔設得很短（例如 0.5 秒）時，如果頁面內還固定等 3 到 5 秒才判定「沒有可選項目」，實際的重新整理頻率會遠低於設定值。
- **間隔為 0 代表不自動重新整理**（#396），這時等待時間也不會被縮短。
- **`wait_before_reload()` 等待期間會持續檢查暫停與停止。** 等待被中斷時呼叫端會直接返回、不重新整理，由主迴圈處理暫停或停止。

---

## 原生 alert 的處理

- `register_ibon_alert_handler()` 註冊全域的對話方塊處理器，自動按下確定。它以 `_state` 記錄是否已註冊，重複呼叫不會重複註冊。
- **ibon 首頁一載入就會跳出公告 `alert`**，這時處理器還沒註冊。所以 `nodriver_goto_homepage()`（`src/nodriver_tixcraft.py`）在前往首頁後會再呼叫 `dismiss_pending_ibon_dialog()`，把已經跳出的那一個關掉。
- **結帳頁只自動關閉售完、被搶先這類訊息。** 其他對話方塊（例如付款確認）留給使用者處理。
- **暫停時不處理 `alert`**，交給使用者手動操作。

---

## 設定範例

Cookie 在設定介面的「ibon cookie ibonqware」欄位填寫，存放於 `accounts.ibonqware`。

```json
{
  "homepage": "https://ticket.ibon.com.tw/ActivityInfo/Details/xxxxx",
  "ticket_number": 2,
  "date_auto_select": {
    "enable": true,
    "date_keyword": "\"12/25\"",
    "mode": "from top to bottom"
  },
  "area_auto_select": {
    "enable": true,
    "area_keyword": "\"搖滾區\",\"3200\"",
    "mode": "from top to bottom"
  },
  "keyword_exclude": "\"輪椅\",\"身障\"",
  "date_auto_fallback": false,
  "area_auto_fallback": false,
  "ocr_captcha": {
    "enable": true,
    "force_submit": true
  },
  "contact": {
    "credit_card_prefix": "your_card_prefix"
  },
  "accounts": {
    "ibonqware": "your_ibonqware_cookie"
  },
  "advanced": {
    "auto_reload_page_interval": 5,
    "user_guess_string": "\"your_answer_1\",\"your_answer_2\"",
    "auto_guess_options": false,
    "disable_adjacent_seat": false,
    "verbose": true
  }
}
```

| 設定鍵 | 設定介面上的名稱 |
|--------|----------------|
| `accounts.ibonqware` | ibon cookie ibonqware |
| `date_auto_select.mode`、`area_auto_select.mode` | 日期排序方式、區域排序方式 |
| `date_auto_fallback`、`area_auto_fallback` | 日期自動遞補、區域自動遞補 |
| `ocr_captcha.enable`、`ocr_captcha.force_submit` | OCR、自動送出 |
| `contact.credit_card_prefix` | 信用卡卡號前綴(數字) |
| `advanced.auto_reload_page_interval` | 自動刷新頁面間隔(秒) |
| `advanced.user_guess_string` | 使用者自定字典 |
| `advanced.auto_guess_options` | 自動猜測驗證問題 |
| `advanced.disable_adjacent_seat` | 允許不連續座位 |
| `advanced.verbose` | 輸出除錯訊息 |

---

## 常見問題與解決方案

### Q1: DOMSnapshot 和標準 DOM API 有什麼差別？

**A**: DOMSnapshot 是**快照**，不是即時 DOM。

- **標準 DOM API**：每次查詢都是當下的頁面，但讀不到 closed Shadow DOM 的內容
- **DOMSnapshot**：一次擷取整頁（含 Shadow DOM），之後頁面再變動，手上的快照不會更新，需要重新擷取

**使用時機**：
- 元素在一般 DOM 內：直接用標準 DOM API
- 元素在 closed Shadow DOM 內：用 DOMSnapshot 讀取，再用 CDP 點選

### Q2: backend_node_id 和 node_id 有什麼差別？

**A**: 快照裡每個節點帶的是 `backend_node_id`；捲動、取座標、轉成遠端物件這些 CDP 指令在程式中用的是 `node_id`。

所以點選前要多一步轉換：先取文件樹，再把 `backend_node_id` 換成 `node_id`。完整順序見特殊設計 1。

### Q3: 驗證碼一直失敗，或沒有自動送出？

**檢查項目**：
1. 設定介面的「OCR」與「自動送出」是否都已啟用；「自動送出」關閉時只填入、不送出
2. 啟用「輸出除錯訊息」，檢視 `[IBON CAPTCHA]` 與 `[CAPTCHA OCR]` 開頭的記錄
3. 記錄顯示票數未選而略過送出時，先確認票數頁的票種有沒有被關鍵字或排除關鍵字濾掉

### Q4: 區域關鍵字沒有作用？

**檢查項目**：
1. 手動編輯設定檔時，關鍵字要加引號並以逗號分隔；在設定介面輸入則以分號分隔
2. 檢視 `[IBON AREA KEYWORD]`（舊版頁面）或 `[IBON EVENT AREA KEYWORD]`（新版頁面）開頭的記錄，確認每個關鍵字比對到哪些區域
3. 「區域自動遞補」開啟時，第一個關鍵字沒比對到就可能直接選其他區域（見特殊設計 3）

### Q5: 沒有票的時候頁面不會自動重新整理？

**A**: 「自動刷新頁面間隔(秒)」設為 0 時不會自動重新整理。需要持續重新整理請設成大於 0 的數字。

---

## 功能與負責函式對照

選擇器會隨網站改版變動，這裡只列出「哪個功能由哪個函式負責」，選擇器請直接看函式內容。

| 功能 | 負責函式 | 備註 |
|------|---------|------|
| Cookie 登入 | `nodriver_ibon_login()` | 啟動時由 `nodriver_goto_homepage()`（`src/nodriver_tixcraft.py`）呼叫；被導回登入頁時由 `nodriver_ibon_main()` 再呼叫一次 |
| 日期／場次列 | `nodriver_ibon_date_auto_select()` | 內部依序嘗試兩種做法 |
| 區域列（新版）| `nodriver_ibon_event_area_auto_select()` | |
| 區域列（舊版）| `nodriver_ibon_area_auto_select()` | 之前先試 live.map 快速路徑 |
| live.map 快速路徑 | `nodriver_ibon_main()` | 資料處理在 `src/util.py` 的三個 `ibon_` 開頭函式 |
| 票種與票數 | `nodriver_ibon_ticket_number_auto_select()` | 票種以「區域關鍵字」比對 |
| 允許不連續座位 | `nodriver_ibon_allow_not_adjacent_seat()` | 新版 EventBuy 頁由 `nodriver_ibon_main()` 直接呼叫 `nodriver_check_checkbox()` |
| 驗證碼圖片 | `nodriver_get_captcha_image_from_dom_snapshot()` | 在 `src/nodriver_common.py` |
| 驗證碼輸入與送出 | `nodriver_ibon_keyin_captcha_code()` | 依序嘗試多個輸入框選擇器 |
| 購票／下一步按鈕 | `nodriver_ibon_purchase_button_press()` | 依序嘗試多個按鈕選擇器 |
| 售完偵測 | `nodriver_ibon_check_sold_out_on_ticket_page()` | 活動層級為 `nodriver_ibon_check_sold_out()` |
| 售完後返回 | `nodriver_ibon_navigate_on_sold_out()` | |
| 驗證問題 | `nodriver_ibon_verification_question()` | 填寫由 `nodriver_ibon_fill_verify_form()` 負責 |
| 卡友優先驗證 | `nodriver_ibon_card_vaildate()` | |
| 同意條款 | `nodriver_ibon_ticket_agree()` | |
| 原生 alert | `register_ibon_alert_handler()` | 已跳出的由 `dismiss_pending_ibon_dialog()` 關閉 |

---

## 相關文件

- 📋 [Stage 4: 日期選擇機制](../../03-mechanisms/04-date-selection.md) - DOMSnapshot 應用
- 📋 [Stage 7: 驗證碼處理機制](../../03-mechanisms/07-captcha-handling.md) - Shadow DOM 驗證碼
- 📋 [CDP 協定參考](../../06-api-reference/cdp_protocol_reference.md) - DOMSnapshot 完整 API
- 🔍 [Shadow DOM 穿透指南](../../06-api-reference/shadow_dom_pierce_guide.md) - CDP pierce 用法
- 🏗️ [程式碼結構分析](../../02-development/structure.md) - iBon 函式索引

---

## 版本歷史

| 版本 | 日期 | 變更內容 |
|------|------|---------|
| v1.0 | 2024 | 初版：.aspx 頁面基本支援 |
| v1.1 | 2025-08 | DOMSnapshot 平坦化技術匯入 |
| v1.2 | 2025-10 | Event 頁面（Angular SPA）支援 |
| v1.3 | 2025-11 | Early Return Pattern + 效能最佳化 |
| v1.4 | 2025-12 | 驗證問題自動填寫（前／末 X 碼提取、多欄位、失敗清單）|
| **v1.5** | **2026-11** | **文件改為指向函式：移除程式碼片段、選擇器與行號；補上 URL 路由表、live.map 快速路徑、卡友驗證頁、等待時間與重新整理間隔的關係；驗證碼取圖、區域選擇的參數與回傳值、前／末 X 碼提取的回傳值對齊現行程式；設定範例改用 `accounts.*`** |
