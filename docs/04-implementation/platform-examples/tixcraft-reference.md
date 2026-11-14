# 平台實作參考：TixCraft

**文件說明**：TixCraft (拓元) 平台的實作參考，涵蓋 Cookie 登入、日期與區域選擇、票數與驗證碼、排隊與暫時鎖定等技術重點。新增平台時以本文件作為範本。
**最後更新**：2026-11-13

> **閱讀方式**：本文件只說明流程、設計原因與容易踩到的陷阱，並指出負責的函式。
> 實際的選擇器、等待時間與判斷條件以 `src/platforms/tixcraft.py` 內對應函式為準，本文件不複製程式碼，避免兩邊不一致。

---

## 平台概述

**平台名稱**：TixCraft (拓元)
**關聯網站**（共用同一個模組）：
- `https://tixcraft.com` - 拓元主站
- `teamear.tixcraft.com` - 添翼 Teamear
- `www.indievox.com` - 獨立音樂 Indievox
- `ticketmaster.sg`、`ticketmaster.com` - Ticketmaster（日期、區域、票數、驗證碼另有 `nodriver_ticketmaster_*` 專用函式）

**市場地位**：台灣最大票務平台
**主要業務**：演唱會、戲劇、運動賽事、展覽
**完成度**：84.4% (54/64 FR)
**難度級別**：⭐⭐ (中等)

---

## 平台特性

### 核心特點
✅ **優勢**：
- 以網址路徑區分頁面，流程固定（活動頁 → 場次 → 區域 → 票數與驗證碼 → 結帳）
- 相對穩定的 HTML 結構
- 以 Cookie 登入，不需要處理登入表單

⚠️ **挑戰**：
- 高流量活動會先進入 Queue-it 排隊
- 重新整理過於頻繁會被暫時鎖定
- 票數頁有圖形驗證碼（部分活動沒有）
- 部分活動在進入票數頁前有驗證問題
- 網站會用瀏覽器原生對話方塊（alert）回報售完與驗證碼錯誤

### 特殊機制

1. **Cookie 登入**
   - 拓元沒有帳號密碼的自動登入函式，只靠 Cookie
   - 三個網站的 Cookie 名稱不同，共用同一個設定欄位（見特殊設計 1）

2. **排隊機制**（部分活動）
   - 網址轉到 queue-it.net 時視為排隊中，離開後才繼續（見特殊設計 5）

3. **暫時鎖定**
   - 偵測到封鎖頁面時等待一段時間，再回到原本的網址（見特殊設計 5）

4. **原生對話方塊**
   - 全域處理器自動關閉；結帳頁的對話方塊例外，留給使用者（見特殊設計 6）

---

## 核心函式索引

除另外註明者，函式都在 `src/platforms/tixcraft.py`；找函式請直接搜尋名稱。

| 階段 | 函式名稱 | 說明 |
|------|---------|------|
| Stage 1-2 | `nodriver_goto_homepage()` | 開啟「網址」並寫入登入 Cookie（在 `src/nodriver_tixcraft.py`）|
| Main | `nodriver_tixcraft_main()` | 主控制流程（URL 路由），拓元家族與 Ticketmaster 共用 |
| Stage 3 | `nodriver_tixcraft_home_close_window()` | 關閉 Cookie 同意橫幅（只做一次）|
| Stage 3 | `nodriver_tixcraft_redirect()` | 活動介紹頁出現購票連結後，轉往場次頁 |
| Stage 4 | `nodriver_tixcraft_date_auto_select()` | 日期自動選擇 |
| Stage 5 | `nodriver_tixcraft_area_auto_select()` | 區域自動選擇 |
| Stage 5 | `nodriver_get_tixcraft_target_area()` | 掃描區域清單，回傳符合單一關鍵字的可用區域 |
| Stage 6 | `nodriver_tixcraft_ticket_main()` | 票數頁主流程（同意條款、票數、驗證碼）|
| Stage 6 | `nodriver_tixcraft_assign_ticket_number()` | 選出要用的票種下拉選單 |
| Stage 6 | `nodriver_ticket_number_select_fill()` | 設定張數 |
| Stage 7 | `nodriver_tixcraft_ticket_main_ocr()` | 驗證碼主流程（含重試迴圈）|
| Stage 7 | `nodriver_tixcraft_auto_ocr()` | 取圖、辨識、填入的單次流程 |
| Stage 7 | `nodriver_tixcraft_get_ocr_answer()` | 取得驗證碼圖片並辨識 |
| Stage 7 | `nodriver_tixcraft_keyin_captcha_code()` | 填入驗證碼，必要時送出 |
| Stage 7 | `nodriver_tixcraft_reload_captcha()` | 換一張驗證碼圖片 |
| Stage 7 | `nodriver_get_yii_captcha_hash()` | 讀取頁面上的驗證碼雜湊值，供送出前預先驗證 |
| Stage 7 | `nodriver_tixcraft_has_captcha()` | 判斷這一頁是否真的有圖形驗證碼 |
| Stage 8 | `nodriver_tixcraft_verify()` | 驗證問題頁的進入點 |
| Stage 8 | `nodriver_tixcraft_input_check_code()` | 決定驗證問題的答案 |
| Stage 8 | `nodriver_fill_verify_form()` | 填入答案並送出 |
| Stage 9 | `nodriver_tixcraft_ticket_main_agree()` | 勾選同意條款（含重試）|
| Stage 10 | `nodriver_tixcraft_submit_without_captcha()` | 沒有圖形驗證碼的票數頁：確認後送出 |
| Stage 11 | `_process_queue_it_state()` | Queue-it 排隊狀態判斷 |
| Stage 12 | `nodriver_ticketmaster_check_ip_block()` | 暫時鎖定偵測與等待（拓元家族也使用）|
| Stage 12 | `handle_global_alert()` | 全域對話方塊處理器（定義在 `nodriver_tixcraft_main()` 內）|
| Util | `nodriver_tixcraft_toast()` | 在頁面上顯示提示文字 |
| Util | `_is_page_reload_enabled()` | 判斷是否允許輪詢式的重新載入 |

Ticketmaster 專用函式：`nodriver_ticketmaster_date_auto_select()`、`nodriver_ticketmaster_parse_zone_info()`、`nodriver_ticketmaster_area_auto_select()`、`nodriver_ticketmaster_assign_ticket_number()`、`nodriver_ticketmaster_promo()`、`nodriver_ticketmaster_captcha()`。

共用函式（不在 `src/platforms/tixcraft.py`）：

| 函式名稱 | 位置 | 說明 |
|---------|------|------|
| `nodriver_check_checkbox_enhanced()` | `src/nodriver_common.py` | 勾選核取方塊並確認狀態 |
| `wait_before_reload()` | `src/nodriver_common.py` | 重新載入前的等待，按暫停或停止會提前結束 |
| `check_and_handle_pause()` | `src/nodriver_common.py` | 暫停檢查 |
| `reset_row_text_if_match_keyword_exclude()` | `src/util.py` | 「排除關鍵字」比對 |
| `get_target_item_from_matched_list()` | `src/util.py` | 依排序方式從候選清單選出一個 |
| `yii_captcha_verify()`、`yii_captcha_edit1()` | `src/util.py` | 驗證碼雜湊驗證與單一字元修正 |

---

## URL 路由表

主迴圈（`src/nodriver_tixcraft.py`）在網址含 tixcraft.com、indievox.com 或 `ticketmaster.` 時呼叫 `nodriver_tixcraft_main()`。函式內先做排隊、Cookie 橫幅、暫時鎖定三項檢查，再依下表由上往下判斷。

| URL 模式 | 頁面型別 | 處理方式 |
|---------|---------|---------|
| 含 `queue-it.net` | 排隊 | 直接返回，不做任何操作 |
| 拓元首頁或 `/activity` | 首頁 | 轉往設定的「網址」（有間隔限制）|
| `/activity/detail/`（非 Ticketmaster）| 活動介紹 | `nodriver_tixcraft_redirect()` |
| `/activity/game/`（非 Ticketmaster）| 場次清單 | `nodriver_tixcraft_date_auto_select()` |
| Ticketmaster 的 `/artist/`、`/activity/game/`、`/activity/detail/` | 場次清單 | `nodriver_ticketmaster_date_auto_select()` |
| `/ticket/area/`（非 Ticketmaster）| 區域 | `nodriver_tixcraft_area_auto_select()` |
| `/ticket/area/`（Ticketmaster）| 區域與票數同頁 | 依序 `nodriver_ticketmaster_parse_zone_info()`、`nodriver_ticketmaster_area_auto_select()`、`nodriver_ticketmaster_assign_ticket_number()`、`nodriver_ticketmaster_promo()` |
| `/ticket/check-captcha/`（Ticketmaster）| 驗證碼 | `nodriver_ticketmaster_captcha()`，同一個網址只處理一次 |
| `/ticket/verify/` | 驗證問題 | `nodriver_tixcraft_verify()` |
| `/ticket/ticket/` | 票數與驗證碼 | `nodriver_tixcraft_ticket_main()`，並播放有票音效 |
| `/ticket/order` | 訂單處理中 | 只記錄完成時間 |
| `/ticket/checkout` | 結帳 | 音效、Discord 與 Telegram 通知；付款由使用者手動完成 |

---

## 特殊設計 1: Cookie 登入

### 流程

負責函式：`nodriver_goto_homepage()`（`src/nodriver_tixcraft.py`），啟動時執行一次。

1. 開啟設定的「網址」
2. 「網址」屬於拓元家族時，依網站決定 Cookie 名稱與網域
3. 讀取 `accounts.tixcraft_sid`，有填寫才繼續
4. 先刪除既有的同名 Cookie 與舊版的 `SID`
5. 以 CDP 寫入新的 Cookie，再讀回確認
6. CDP 寫入發生例外時，改用整批覆寫 Cookie 的舊方法

| 「網址」所屬網站 | Cookie 名稱 |
|-----------------|-------------|
| 拓元（含添翼）| `TIXUISID` |
| Indievox | `IVUISID` |
| Ticketmaster SG | `TIXPUISID` |
| Ticketmaster（.com）| `TIXUISID` |

### 注意事項

- **Cookie 不是由平台模組寫入。** `src/platforms/tixcraft.py` 裡沒有任何登入或寫入 Cookie 的函式。
- **三個網站共用一個欄位。** 設定介面「自動填表單」分頁的「拓元家族 cookie (TIXUISID / IVUISID / TIXPUISID)」只有一格，填的必須是「網址」所屬網站的那一個 Cookie 值。
- **Cookie 名稱看的是「網址」設定，不是目前頁面。** 啟動後自己切到家族內另一個網站，不會補寫那個網站的 Cookie。
- **各網站的 Cookie 名稱不同是實際踩過的問題（#207）。** 用錯名稱等於沒有登入。
- **寫入發生在開啟「網址」之後，而且函式不會重新載入頁面。** 第一次載入的頁面是未登入狀態，之後的頁面才帶有 Cookie。
- **不要貼錯值。** 設定介面會對 `g.` 開頭的值顯示警告，那不是正確的 `TIXUISID`。
- **不得在記錄中輸出 Cookie 內容。** 現行程式只記錄長度。

---

## 特殊設計 2: 日期選擇

### 流程

負責函式：`nodriver_tixcraft_date_auto_select()`

1. 售完冷卻時間還沒過就先等完（見特殊設計 6）
2. 等場次清單出現，一次讀取所有列的內容
3. 逐列過濾：空白或符合「排除關鍵字」的列略過；開賣倒數的列另外處理；要有購買按鈕文字才算可選；開啟 `tixcraft.pass_date_is_sold_out` 時再排除售完的列
4. 依「日期關鍵字」的順序逐一比對，第一個比對到的關鍵字就決定結果，不再看後面的關鍵字
5. 都沒有比對到：「日期自動遞補」開啟則從所有可選的列中依「日期排序方式」選一個，關閉則不選
6. 進入選到的場次：列內按鈕帶有目標網址時直接前往該網址，否則點選列內的連結或按鈕
7. 沒有進入任何場次時，等待「自動刷新頁面間隔(秒)」後重新載入頁面

### 注意事項

- **關鍵字有先後順序。** 排在前面的關鍵字優先；同一個關鍵字內以空白分開的字詞必須全部出現。
- **`settings.json` 內的關鍵字要帶引號。** 格式是每個關鍵字各自加引號、以逗號分隔；格式不對會解析失敗，等同沒有比對到。從設定介面輸入時以分號分隔即可，儲存時會自動轉換。
- **開賣倒數依頁面語言判斷**，語言只在第一次讀取後記住。偵測到倒數列時，`tixcraft.auto_reload_coming_soon_page` 開啟會停止掃描後面的列，關閉則略過該列繼續掃描；不論哪一種，最後沒有進入場次就會走第 7 步。
- **「自動刷新頁面間隔(秒)」設為 0 代表不重新載入（#396）。** 過去設為 0 只是跳過等待，結果變成主迴圈每一輪都重新載入。判斷集中在 `_is_page_reload_enabled()`。
- **等待用 `wait_before_reload()`。** 等待期間按暫停或停止會提前結束，並且取消這次重新載入。
- **`tixcraft.pass_date_is_sold_out`、`tixcraft.auto_reload_coming_soon_page`、`date_auto_select.enable` 在設定介面沒有對應欄位**，只能在 `settings.json` 修改，預設都是開啟。
- **活動介紹頁不會盲目轉往場次頁。** `nodriver_tixcraft_redirect()` 要等頁面上真的出現購票連結才轉；尚未開賣就轉過去只會看到空白的場次頁（#278）。

---

## 特殊設計 3: 區域選擇

### 流程

負責函式：`nodriver_tixcraft_area_auto_select()`

1. 找到區域清單，一次讀取所有區域的文字與剩餘數量文字
2. 依「區域關鍵字」的順序逐一呼叫 `nodriver_get_tixcraft_target_area()`，第一個有結果的關鍵字就停止
3. 都沒有結果：「區域自動遞補」開啟則不帶關鍵字再掃描一次，關閉則不選
4. 以 `get_target_item_from_matched_list()` 依「區域排序方式」選出一個並點選；點選發生例外時改用頁面腳本點選
5. 沒有選到時，等待「自動刷新頁面間隔(秒)」後重新載入頁面

### 注意事項

- **文字是空的就直接略過。** 比對函式遇到空字串會回報為相符，不先檢查的話，取不到文字的區域會被當成已排除。
- **剩餘數量不足的區域會略過。** 「張數」大於 1、且未開啟「不足張數仍購買」時，會從剩餘數量文字中取出數字比較。數量是夾在文字裡的（例如「剩餘 1」），舊寫法拿純數字去比對永遠比不到，等於沒有檢查（#358）。只顯示狀態文字、沒有數字的區域會保留。
- **排序方式為由上而下時，找到第一個就停止掃描。**
- **點選失敗的後備要用 `Element.apply`。** zendriver 的元素沒有 `evaluate`，呼叫它會直接出錯。
- **重新載入的規則與日期選擇相同**（設為 0 不重新載入、等待可被暫停打斷）。
- **另有一層降溫。** `nodriver_tixcraft_main()` 會累計區域頁的處理次數，達到上限後額外等待幾秒再繼續。

---

## 特殊設計 4: 票數、同意條款與驗證碼

### 流程

`nodriver_tixcraft_ticket_main()`：

1. **送出保護**：剛送出表單的短時間內直接返回，等頁面跳轉
2. **同意條款**：`nodriver_tixcraft_ticket_main_agree()`
3. **選票種**：`nodriver_tixcraft_assign_ticket_number()` 以「區域關鍵字」比對票種名稱，回傳要用的下拉選單
4. **設定張數**：`nodriver_ticket_number_select_fill()`
5. **驗證碼**：`nodriver_tixcraft_ticket_main_ocr()`
6. 張數設定不了：等待「自動刷新頁面間隔(秒)」後重新載入頁面（#174）

`nodriver_tixcraft_ticket_main_ocr()`：

1. `nodriver_tixcraft_has_captcha()` 判斷沒有圖形驗證碼時，改走 `nodriver_tixcraft_submit_without_captcha()`
2. 「OCR」關閉：只把游標放進驗證碼輸入框，等使用者輸入
3. 「OCR」開啟：重複呼叫 `nodriver_tixcraft_auto_ocr()`，直到送出成功或達到重試上限；達到上限後改為手動輸入

`nodriver_tixcraft_auto_ocr()`：

1. `nodriver_tixcraft_get_ocr_answer()` 依「OCR圖片取得方式」取圖並辨識
2. 答案是 4 個字元才採用；「自動送出」開啟時，先用 `nodriver_get_yii_captcha_hash()` 取得的雜湊值驗證，不符就嘗試修正一個字元，修不了就換圖
3. `nodriver_tixcraft_keyin_captcha_code()` 填入答案；「自動送出」開啟時，再次確認張數、同意條款、驗證碼長度都正確，才以 CDP 送出 Enter
4. 答案長度不對：「自動送出」開啟時由 `nodriver_tixcraft_reload_captcha()` 換圖後重試，關閉時改為等使用者輸入

### 注意事項

- **張數設定完成會記在 `_state`，以網址、張數、是否允許較少張數為鍵。** 主迴圈反覆呼叫時不會重複設定；網站把張數清回 0 時，`nodriver_tixcraft_submit_without_captcha()` 會清掉記號讓下一輪重新設定。
- **排除關鍵字只比對票種名稱那一格。** 擴大到整列會把備註欄的文字也算進去，備註剛好符合排除關鍵字時所有票種都會被排除。票種名稱讀不到（空字串）時不套用排除。
- **只有一個可用票種時直接選它**，不需要關鍵字比對到。
- **「不足張數仍購買」關閉時只接受完全相同的張數**；開啟時退而選擇低於目標的最大張數，不會選比目標更多的張數。
- **張數設定不了的重新載入不受「設為 0 不重新載入」限制。** 這是恢復用的重新載入，與日期、區域的輪詢式重新載入不同。
- **沒有圖形驗證碼的活動要另外處理。** 驗證碼流程以輸入框存在、長度為 4 為前提，沒有輸入框就永遠送不出去。這條路是點選表單的送出按鈕，不是呼叫表單的 submit，後者會跳過頁面自己檢查同意條款與張數的處理。「自動送出」關閉時只把條款與張數設好，送出留給使用者。
- **偵測失敗時當成有驗證碼。** 在有驗證碼的頁面誤判成沒有，會送出空白答案。
- **`query_selector` 找不到元素回傳空值，不會拋例外。** `nodriver_tixcraft_auto_ocr()` 曾以例外判斷輸入框是否存在，沒有驗證碼的活動因此耗盡整個重試額度。
- **「自動送出」關閉時迴圈只跑一次**：填入答案、選取輸入框內容，並以 `nodriver_tixcraft_toast()` 提示使用者按 Enter。
- **雜湊值在第一次載入時還拿不到**，換過一次圖之後才有；拿不到時跳過預先驗證。原理見 [Yii2 Captcha Hash](../../03-mechanisms/16-yii2-captcha-hash.md)。
- **送出後要有保護時間。** 沒有的話，頁面跳轉前主迴圈會再次操作驗證碼輸入框。驗證碼錯誤的對話方塊出現時會提早解除保護，讓重試立刻開始。

---

## 特殊設計 5: 排隊與暫時鎖定

### 流程

兩項檢查都在 `nodriver_tixcraft_main()` 的開頭，先於所有頁面處理。

**排隊**（`_process_queue_it_state()`）：

1. 網址含 `queue-it.net`：記下進入時間，本輪直接返回
2. 網址離開排隊頁：算出等待時間並記錄，然後繼續正常流程

**暫時鎖定**（`nodriver_ticketmaster_check_ip_block()`）：

1. 讀取頁面變數判斷是否為封鎖頁面，並取得原本的網址
2. 決定等待秒數：拓元、添翼、Indievox 有填「暫時鎖定等待秒數」就用它，否則在預設範圍內隨機取值
3. 分段等待，期間持續檢查暫停與停止
4. 等待結束後回到原本的網址

### 注意事項

- **排隊只認 `queue-it.net`。** 沒有以 `/queue` 路徑判斷，也沒有排隊逾時的設定；排隊期間程式不做任何操作，由 Queue-it 自己把頁面轉回去。
- **排隊偵測寫在平台模組裡。** 主迴圈只在網址含拓元家族網域時才會呼叫 `nodriver_tixcraft_main()`，排隊頁的網址不含這些字串時，這段偵測不會被執行。
- **「暫時鎖定等待秒數」上限 600 秒，而且不套用在 Ticketmaster**，Ticketmaster 一律使用預設範圍。
- **等待期間每一輪都會直接返回**，不會進入日期、區域等處理。
- **被鎖定通常是重新載入太頻繁。** 「自動刷新頁面間隔(秒)」不要設得太小。

---

## 特殊設計 6: 全域對話方塊處理

### 流程

負責函式：`handle_global_alert()`，在 `nodriver_tixcraft_main()` 第一次執行時註冊一次，之後整個工作階段有效。

1. 暫停中：不處理，留給使用者
2. 目前在結帳頁：不處理，留給使用者
3. 訊息像是驗證碼錯誤：記下旗標並解除送出保護，讓票數頁重新辨識
4. 關閉對話方塊（含少量重試；對話方塊已經不在也算成功）
5. 訊息像是售完：設定一段冷卻時間，長度等於「自動刷新頁面間隔(秒)」（#188）

### 注意事項

- **結帳頁的對話方塊絕對不能自動回答。** 自動回答等於按下「確定」，而結帳頁的確認訊息是「是否取消訂單」，按下去訂單就取消了（#378）。判斷集中在 `_should_leave_dialog_to_user()`。
- **處理器內不能用需要執行頁面腳本的方式取網址。** 對話方塊開著的時候頁面腳本被擋住，會卡死；這裡讀的是 CDP 已經快取的網址。
- **處理器只註冊一次。** 註冊狀態記在 `_state`，重複註冊會讓同一個對話方塊被處理多次。
- **`tab.remove_handlers` 會移除同類型的全部處理器。** `nodriver_ticketmaster_captcha()` 註冊的處理器因此沒有移除，會一直存在，所以它也要有同樣的「暫停」與「結帳頁」防護。
- **冷卻時間不是在處理器裡等。** 處理器只記下時間，由 `nodriver_tixcraft_date_auto_select()` 開頭等完，避免事件處理器卡住主迴圈。

---

## 特殊設計 7: 驗證問題

### 流程

`nodriver_tixcraft_verify()` → `nodriver_tixcraft_input_check_code()` → `nodriver_fill_verify_form()`

1. 讀取問題文字
2. 取得候選答案，依序為：「使用者自定字典」；沒有內容且開啟「自動猜測驗證問題」時由程式猜測；仍然沒有、而問題看起來是會員、序號或優惠碼類型時，使用「優惠代碼」
3. 從候選答案中挑出第一個還沒試過的
4. 填入並按下送出按鈕，把這個答案記進已試過的清單
5. 沒有可用答案時，只把游標放進輸入框，等使用者輸入

### 注意事項

- **已試過的清單就是重試上限。** 每個答案只送一次，候選答案用完就停止自動送出；離開驗證問題頁時清單清空。
- **「優惠代碼」只用在看起來相關的問題。** 用 `_is_serial_code_question()` 檢查關鍵字，避免把優惠代碼浪費在數學題或常識題上。
- **Ticketmaster 的優惠碼欄位走同一套流程**，進入點是 `nodriver_ticketmaster_promo()`。

---

## 設定範例

```json
{
  "homepage": "https://tixcraft.com/activity/detail/your_event",
  "ticket_number": 2,
  "date_auto_select": {
    "enable": true,
    "date_keyword": "\"10/15\"",
    "mode": "from top to bottom"
  },
  "area_auto_select": {
    "enable": true,
    "area_keyword": "\"一般席\",\"A區\"",
    "mode": "from top to bottom"
  },
  "keyword_exclude": "\"輪椅\",\"身障\"",
  "date_auto_fallback": false,
  "area_auto_fallback": false,
  "tixcraft": {
    "pass_date_is_sold_out": true,
    "auto_reload_coming_soon_page": true,
    "allow_less_tickets": false
  },
  "ocr_captcha": {
    "enable": true,
    "force_submit": true,
    "image_source": "canvas"
  },
  "accounts": {
    "tixcraft_sid": "your_cookie_value"
  },
  "advanced": {
    "verbose": true,
    "auto_reload_page_interval": 5,
    "tixcraft_soft_block_delay": ""
  }
}
```

| 設定介面欄位 | 設定鍵 | 在拓元的作用 |
|-------------|--------|-------------|
| 網址 | `homepage` | 活動頁面網址；同時決定 Cookie 名稱 |
| 張數 | `ticket_number` | 票數頁的張數，也用來過濾剩餘數量不足的區域 |
| 日期關鍵字／日期排序方式／日期自動遞補 | `date_auto_select.date_keyword`、`date_auto_select.mode`、`date_auto_fallback` | 場次清單 |
| 區域關鍵字／區域排序方式／區域自動遞補 | `area_auto_select.area_keyword`、`area_auto_select.mode`、`area_auto_fallback` | 區域頁；區域關鍵字也用來選票種 |
| 排除關鍵字 | `keyword_exclude` | 場次、區域、票種都會套用 |
| 不足張數仍購買 | `tixcraft.allow_less_tickets` | 區域過濾與張數設定 |
| OCR／自動送出／OCR圖片取得方式 | `ocr_captcha.enable`、`ocr_captcha.force_submit`、`ocr_captcha.image_source` | 驗證碼 |
| 拓元家族 cookie (TIXUISID / IVUISID / TIXPUISID) | `accounts.tixcraft_sid` | 登入 Cookie |
| 自動刷新頁面間隔(秒) | `advanced.auto_reload_page_interval` | 重新載入前的等待；0 代表不做輪詢式重新載入 |
| 暫時鎖定等待秒數 | `advanced.tixcraft_soft_block_delay` | 留空使用預設範圍 |
| 使用者自定字典／自動猜測驗證問題／優惠代碼 | `advanced.user_guess_string`、`advanced.auto_guess_options`、`advanced.discount_code` | 驗證問題 |
| （無欄位）| `tixcraft.pass_date_is_sold_out`、`tixcraft.auto_reload_coming_soon_page` | 只能在 `settings.json` 修改 |

---

## 常見問題與解決方案

### Q1: Cookie 如何取得？

**步驟**：
1. 在瀏覽器登入要搶票的網站（拓元、Indievox 或 Ticketmaster SG）
2. 按 F12 開啟開發人員工具 → Application → Cookies
3. 複製對應 Cookie 的值：拓元是 `TIXUISID`，Indievox 是 `IVUISID`，Ticketmaster SG 是 `TIXPUISID`
4. 貼到設定介面「自動填表單」分頁的「拓元家族 cookie (TIXUISID / IVUISID / TIXPUISID)」

Cookie 過期後重新登入，再取一次新的值。

### Q2: 為什麼沒有選到日期或區域？

**A**: 啟用「輸出除錯訊息」，記錄會用一行說明原因（標籤 `[DATE SELECT]`、`[AREA SELECT]`）。

**常見原因**：
- 關鍵字沒有比對到，而且自動遞補是關閉的
- 所有項目都被「排除關鍵字」排除，或都已售完
- 區域的剩餘數量少於「張數」
- 尚未開賣（頁面上是倒數）

### Q3: 進入排隊頁之後程式沒有動作？

**A**: 這是預期行為。排隊期間程式不做任何操作，等頁面自己離開排隊頁後才繼續，記錄中會有進入與通過排隊的訊息（標籤 `[TIXCRAFT]`）。沒有可以調整的排隊逾時設定。

### Q4: 出現「暫時鎖定」怎麼辦？

**A**: 程式會自動等待後回到原本的網址。

**解決方案**：
1. 調大「自動刷新頁面間隔(秒)」，降低重新載入的頻率
2. 需要自訂等待時間時填寫「暫時鎖定等待秒數」

### Q5: 驗證碼一直失敗？

**檢查項目**：
1. 啟用「輸出除錯訊息」檢視辨識結果（標籤 `[TIXCRAFT OCR]`）
2. 「OCR圖片取得方式」改用另一個選項試試
3. 連續失敗達到上限後程式會改為手動輸入，請直接在頁面上輸入

### Q6: 能否自動付款？

**不能，也不會實作。** 進入結帳頁後程式只播放音效並發送通知，付款由使用者手動完成。開啟「無圖形界面模式」時，另外會用系統預設的瀏覽器開啟結帳頁網址。結帳頁的對話方塊也不會自動回答（見特殊設計 6）。

---

## 功能與負責函式對照

選擇器會隨網站改版變動，這裡只列出「哪個功能由哪個函式負責」，選擇器請直接看函式內容。

| 功能 | 負責函式 | 備註 |
|------|---------|------|
| 登入 Cookie | `nodriver_goto_homepage()` | 在 `src/nodriver_tixcraft.py` |
| Cookie 同意橫幅 | `nodriver_tixcraft_home_close_window()` | |
| 活動介紹頁轉場次頁 | `nodriver_tixcraft_redirect()` | 購票連結出現才轉（#278）|
| 場次列 | `nodriver_tixcraft_date_auto_select()` | |
| 區域清單 | `nodriver_tixcraft_area_auto_select()`、`nodriver_get_tixcraft_target_area()` | |
| 票種下拉選單 | `nodriver_tixcraft_assign_ticket_number()` | 依序嘗試兩種選擇器 |
| 張數選項 | `nodriver_ticket_number_select_fill()` | |
| 同意條款核取方塊 | `nodriver_tixcraft_ticket_main_agree()` | 透過 `nodriver_check_checkbox_enhanced()` |
| 驗證碼圖片 | `nodriver_tixcraft_get_ocr_answer()` | |
| 驗證碼換圖 | `nodriver_tixcraft_reload_captcha()` | 使用頁面本身的重新整理功能 |
| 驗證碼輸入與送出 | `nodriver_tixcraft_keyin_captcha_code()` | 以 Enter 送出 |
| 無驗證碼時送出 | `nodriver_tixcraft_submit_without_captcha()` | 點選表單的送出按鈕 |
| 驗證問題 | `nodriver_tixcraft_input_check_code()`、`nodriver_fill_verify_form()` | |
| 排隊 | `_process_queue_it_state()` | 只看網址 |
| 暫時鎖定 | `nodriver_ticketmaster_check_ip_block()` | |
| 對話方塊 | `handle_global_alert()` | 結帳頁不處理 |

---

## 相關文件

- 📋 [Stage 4: 日期選擇機制](../../03-mechanisms/04-date-selection.md) - 日期選擇邏輯
- 📋 [Stage 5: 區域選擇機制](../../03-mechanisms/05-area-selection.md) - 區域選擇邏輯
- 📋 [Stage 7: 驗證碼處理機制](../../03-mechanisms/07-captcha-handling.md) - OCR 驗證碼詳解
- 📋 [Yii2 Captcha Hash](../../03-mechanisms/16-yii2-captcha-hash.md) - 驗證碼預先驗證
- 🏗️ [程式碼結構分析](../../02-development/structure.md) - 函式索引
- 📖 [12-Stage 標準](../../02-development/ticket_automation_standard.md) - 完整流程規範

---

## 版本歷史

| 版本 | 日期 | 變更內容 |
|------|------|---------|
| v1.0 | 2025-11 | 初版 |
| **v1.1** | **2026-11** | **文件改為指向函式：移除程式碼片段、選擇器表與測試檢查清單；Cookie 名稱、寫入位置與設定鍵改正為現行程式；排隊改為 Queue-it 網址偵測；補上暫時鎖定、全域對話方塊、無驗證碼送出、驗證問題的說明** |
