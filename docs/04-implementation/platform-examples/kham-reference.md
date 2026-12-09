# 平台實作參考：KHAM

**文件說明**：KHAM (寬宏售票) 平台的實作參考，涵蓋 ASP.NET 傳統架構、OCR 驗證碼、座位圖選擇、實名驗證、會員優先購、更新票數、電腦配位、原生提示框，以及中職售票 UTK RWD 版的差異等技術重點。
**最後更新**：2026-12-10

> **閱讀方式**：本文件只說明流程、設計原因與容易踩到的陷阱，並指出負責的函式。
> 實際的選擇器、等待時間與判斷條件以 `src/platforms/kham.py` 內對應函式為準，本文件不複製程式碼，避免兩邊不一致。

---

## 平台概述

**平台名稱**：KHAM (寬宏售票)
**關聯網站**：
- `kham.com.tw` - 主站
- `ticket.com.tw` - 年代售票（共用同一套系統，部分函式有 `nodriver_ticket_*` 專用版本）
- `tickets.udnfunlife.com` - UDN 售票網（部分函式有 `nodriver_udn_*` 專用版本）
- `tix.ctbcsports.com`、`tix.wdragons.com`、`guardians.fami.life` - 中職售票；同系統籃球隊中信特攻（`tix.ctbcsports.com/DEA`）、富邦勇士（`tix.fubonbraves.com`）也適用（UTK RWD 版，尚未真站實測），見[UTK RWD 版差異](#utk-rwd-版差異中職售票)

**市場地位**：台灣主要票務平台之一
**主要業務**：演唱會、藝文活動、運動賽事
**實作狀態**：見 [平台實作狀態](../../02-development/structure.md#平台實作狀態)
**難度級別**：高

---

## 平台特性

### 核心特點
✅ **優勢**：
- ASP.NET 傳統架構，頁面結構穩定
- 完整的座位圖選擇支援
- OCR 驗證碼辨識成功率高
- 支援多種購票流程（一般/座位圖）

⚠️ **挑戰**：
- 多種頁面型別（UTK0201/UTK0202/UTK0203/UTK0204/UTK0205）
- 實名驗證對話方塊處理
- 座位圖互動
- 舊版 ASP.NET 表單提交機制
- 三個網站共用模組，但登入頁、選位按鈕、彈窗的寫法各有差異

### 特殊機制

1. **多頁面型別**
   - `UTK0201_.aspx` - 產品頁面（直接購買）
   - `UTK0201_00.aspx` - 日期選擇頁面
   - `UTK0202_.aspx` - 票種／票數設定頁面
   - `UTK0203_.aspx` - 場次選擇頁面（UDN 專用）
   - `UTK0204_.aspx` - 區域選擇與座位圖同頁（UDN 專用）
   - `UTK0205_.aspx` - 座位圖選擇頁面

2. **實名驗證對話方塊**
   - 偵測到實名制提示時自動按下確定

3. **座位圖選擇**（UTK0205）
   - 票種選擇、座位選擇、驗證碼、送出

4. **OCR 驗證碼**
   - 圖形驗證碼辨識
   - 辨識結果長度不對時換一張圖

5. **會員優先購彈窗**（UTK0201_00）：見[特殊設計 4](#特殊設計-4-會員優先購彈窗456)
6. **票區頁更新票數、電腦配位**：見[特殊設計 5](#特殊設計-5-票區頁更新票數457)、[特殊設計 6](#特殊設計-6-電腦配位458)
7. **原生售完提示框**：見[特殊設計 7](#特殊設計-7-原生售完提示框452)

---

## 核心函式索引

所有函式都在 `src/platforms/kham.py`；找函式請直接搜尋名稱。

| 階段 | 函式名稱 | 說明 |
|------|---------|------|
| Main | `nodriver_kham_main()` | 主控制流程（URL 路由），三個網站與中職售票共用 |
| Stage 2 | `nodriver_kham_login()` | 寬宏、UDN 帳號登入（含 OCR）|
| Stage 2 | `_kham_login_captcha_value()`、`_kham_login_fresh_captcha_value()` | 讀登入頁驗證碼欄 `#CHK` 目前的值；圖已換過就清掉被拒的答案 |
| Stage 2 | `nodriver_ticket_login()` | 年代售票帳號登入 |
| Stage 2 | `nodriver_utk_rwd_ensure_login()` | 中職售票登入：先試 Cookie（`nodriver_utk_rwd_cookie_login()`），再走登入彈窗（`nodriver_utk_rwd_login()`）|
| Stage 3 | `nodriver_kham_product()` | 日期選擇頁的進入點，呼叫日期自動選擇 |
| Stage 3 | `_kham_refresh_area_counts()` | 票區頁按「更新票數」，取代整頁重新整理（#457）|
| Stage 4 | `nodriver_kham_date_auto_select()` | 日期自動選擇（含群組項目頁、中職售票場次列表）|
| Stage 4 | `nodriver_kham_vip_auto_fill()` | 會員優先購彈窗填寫與送出（#456）|
| Stage 4 | `kham_vip_field_kind()`、`kham_vip_answer()` | 依彈窗欄位標籤決定填什麼（純函式）|
| Stage 5 | `nodriver_kham_area_auto_select()` | 區域自動選擇 |
| Stage 5 | `nodriver_kham_seat_type_auto_select()` | 座位圖頁的票種選擇 |
| Stage 5 | `nodriver_kham_seat_auto_select()` | 座位圖頁的座位選擇（`rwd=True` 為中職售票的空位規則）|
| Stage 5 | `nodriver_kham_seat_main()` | 座位圖頁主流程（寬宏、UDN、中職售票的 UTK0205）|
| Stage 5 | `nodriver_ticket_seat_main()` | 年代售票的座位圖頁主流程 |
| Stage 5 | `nodriver_udn_seat_main()` | UDN UTK0204 同頁座位圖主流程 |
| Stage 5 | `nodriver_kham_handle_seat_unavailable()` | 座位圖沒有可選座位時的處理 |
| Stage 6 | `nodriver_kham_performance()` | 區域選擇加票數設定 |
| Stage 6 | `nodriver_utk_rwd_assign_ticket_number()`、`_pick_utk_rwd_amount_row()` | 中職售票 UTK0202 選列與設定張數 |
| Stage 7 | `nodriver_kham_captcha()` | 驗證碼主流程（含重試迴圈）|
| Stage 7 | `nodriver_kham_auto_ocr()` | 取圖、辨識、填入的單次流程 |
| Stage 7 | `nodriver_kham_keyin_captcha_code()` | 驗證碼輸入 |
| Stage 7 | `nodriver_kham_refresh_captcha()` | 換一張驗證碼圖片 |
| Stage 7 | `nodriver_kham_check_captcha_text_error()` | 驗證碼錯誤偵測 |
| Stage 9 | `nodriver_kham_check_realname_dialog()` | 實名驗證對話方塊 |
| Stage 10 | `nodriver_kham_go_buy_redirect()` | 點選購買按鈕 |
| Stage 12 | `_kham_register_alert_handler()`、`kham_should_dismiss_alert()` | 關閉原生售完 alert（#452）|
| Util | `nodriver_kham_allow_not_adjacent_seat()` | 允許非相鄰座位（年代版為 `nodriver_ticket_allow_not_adjacent_seat()`）|
| Util | `nodriver_kham_switch_to_auto_seat()` | 確認區域點選後走電腦配位（#458；年代版為 `nodriver_ticket_switch_to_auto_seat()`）|
| Util | `nodriver_ticket_close_dialog_with_retry()` | 年代售票關閉彈窗（含重試）|
| Util | `is_utk_rwd_url()`、`normalize_utk_rwd_url()` | 判斷中職售票網域、把 RWD 網址改寫成寬宏版面（純函式）|
| Util | `parse_cookie_string()`、`filter_utk_rwd_cookies()` | 解析「中職售票 Cookie」並只留目前站台的 Cookie（純函式）|

共用函式與常數（不在 `kham.py`）：

| 名稱 | 位置 | 說明 |
|------|------|------|
| `nodriver_get_captcha_image_from_dom_snapshot()` | `src/nodriver_common.py` | 用 DOM 快照取得驗證碼圖片，與 ibon 共用 |
| `check_and_handle_pause()` | `src/nodriver_common.py` | 暫停檢查 |
| `wait_before_reload()` | `src/nodriver_common.py` | 重新整理前的等待；按暫停或停止時提早結束 |
| `get_card_prefix()` | `src/nodriver_common.py` | 依要求長度截取信用卡卡號前綴，與 ibon、TicketPlus 共用 |
| `CONST_UTK_RWD_TENANTS` | `src/nodriver_common.py` | 中職售票站台清單 |
| `util.get_reload_interval()` | `src/util.py` | 取得自動刷新頁面間隔（含區間刷新）|

---

## URL 路由表

路由全部寫在 `nodriver_kham_main()`，依網址內容由上往下判斷。

| URL 模式 | 頁面型別 | 處理方式 |
|---------|---------|---------|
| 首頁（`utk0101_.aspx` 等） | 首頁 | 轉往設定的「網址」|
| `/utk13/utk1306_.aspx` | 登入頁 | `nodriver_kham_login()`（寬宏、UDN）或 `nodriver_ticket_login()`（年代）|
| `utk0201_.aspx?product_id=` | 產品頁面 | `nodriver_kham_go_buy_redirect()`，必要時 `nodriver_kham_captcha()` |
| `utk0201_00.aspx?product_id=` | 日期選擇 | `nodriver_kham_product()` |
| `utk0201_040.aspx?agid=` | 活動群組 | `nodriver_kham_go_buy_redirect()` |
| `utk0201_041.aspx?agid=` | 群組項目 | `nodriver_kham_date_auto_select()`（#357：套用排除關鍵字與選擇順序）|
| 非 UTK0202 的 `*.aspx?performance_id=&product_id=` | 區域頁（含實體票 `UTK0201_000`）| 確認電腦配位（#458）、`nodriver_kham_performance()`、售完節流（#357）|
| `utk0202_.aspx?performance_id=&activity_group_id=` | 群組福利券票種頁 | 票種選擇加 `nodriver_kham_captcha()`（以檔名 `utk0202` 區分，#357）|
| `*.aspx?performance_id=&performance_price_area_id=` | 票數設定 | 票數、`nodriver_kham_captcha()`、送單 |
| `utk0203_.aspx?product_id=` | UDN 場次選擇 | UDN 專用流程 |
| UDN 的 `*.aspx?performance_id=&product_id=`（無 `performance_price_area_id`）| UDN 區域選擇（UTK0204）| `nodriver_kham_performance()` 加 `nodriver_udn_seat_main()` |
| `utk0222_02.aspx` | UDN 快速購買 | UDN 專用流程 |
| `utk0205`（寬宏、UDN、中職售票）| 座位圖 | `nodriver_kham_seat_main()` |
| `utk0205`（年代）| 座位圖 | `nodriver_ticket_seat_main()` |
| `/utk02/utk0206_.aspx` | 結帳頁 | 送單後確認、通知 |

中職售票（UTK RWD）的網址先經 `normalize_utk_rwd_url()` 改寫成上表的寬宏版面再判斷；RWD 商品頁、票數頁另有專用分支，見[UTK RWD 版差異](#utk-rwd-版差異中職售票)。

---

## 特殊設計 1: 座位圖選擇（UTK0205）

### 流程

負責函式：`nodriver_kham_seat_main()`

1. **重複選位檢查**：頁面上已選的座位數達到購買張數時跳過選位、直接送出，避免重複點選
2. **票種選擇**：`nodriver_kham_seat_type_auto_select()`
3. **座位選擇**：`nodriver_kham_seat_auto_select()`
4. **驗證碼**：有開啟「OCR 驗證碼」時呼叫 `nodriver_kham_captcha()`
5. **送出**：呼叫頁面本身的 `addShoppingCart()`，再處理送出後的對話方塊

### 注意事項

- **切換電腦配位不在這個函式裡。** `nodriver_kham_switch_to_auto_seat()` 是在 `nodriver_kham_main()` 的區域頁分支呼叫（點票區之前，見[特殊設計 6](#特殊設計-6-電腦配位458)），年代售票則改呼叫 `nodriver_ticket_switch_to_auto_seat()`。
- **沒有可選座位時不會直接重新整理。** 票種已選到、座位圖也載入完成卻選不到座位時，交給 `nodriver_kham_handle_seat_unavailable()` 處理。
- **年代售票走另一個主函式** `nodriver_ticket_seat_main()`；UDN 的 UTK0204 是區域選擇與座位圖同頁，走 `nodriver_udn_seat_main()`。修改選位邏輯前先確認改的是哪一個網站的版本。

### 舞台方向與排序

`nodriver_kham_seat_auto_select()` 讀 `.stageDirection` 判斷舞台（球場）方向：

- **舞台在上／下**：依排在座位圖上的位置（`#TBL` 的列順序）排序，越靠近舞台的排越先選，不看排號。中信特攻的座位圖把 I 排畫在 E 排上方、球場在下，排號往遠離球場的方向遞增；舊規則「排號越大越前」會選到最遠的排。
- **舞台在左／右**：仍依座位號排序（未變）。

---

## 特殊設計 2: OCR 驗證碼處理

### 流程

`nodriver_kham_captcha()`（重試迴圈）→ `nodriver_kham_auto_ocr()`（單次流程）：

1. **取圖**：`nodriver_get_captcha_image_from_dom_snapshot()`（`nodriver_common.py`，與 ibon 共用）用 DOM 快照取得驗證碼圖片
2. **辨識**：`ocr.classification()`
3. **填入**：答案長度是 4 個字元時，由 `nodriver_kham_keyin_captcha_code()` 填入
4. **換圖**：長度不是 4 時呼叫 `nodriver_kham_refresh_captcha()` 換一張圖
5. **錯誤偵測**：頁面跳出「驗證碼輸入錯誤」對話方塊時，`nodriver_kham_check_captcha_text_error()` 按下確定並清空輸入框，主流程再重新辨識

### 注意事項

- **不是從 `<img>` 的 `src` 讀圖。** 舊寫法以 `query_selector` 取圖片 `src` 再解 base64，現行程式已改用 DOM 快照。
- **長度不對一定要換圖。** 不換圖的話下一輪會讀到同一張圖、得到同一個錯誤答案，永遠卡住（曾在 UTK0201_001 發生：4 碼驗證碼被辨識成 5 碼）。
- **換圖要保留頁面原本的驗證碼網址。** `nodriver_kham_refresh_captcha()` 優先使用頁面自帶的驗證碼元件重新整理，否則以原網址加時間戳重新載入；網址中的 `TYPE` 參數不能改。
- **目前不會自動送出。** `nodriver_kham_captcha()` 內把「不在鍵盤前」固定為關閉，所以迴圈只跑一次，填完答案後由後續流程送單。

### 登入頁驗證碼重試（UTK1306）

登入頁有兩段程式會碰驗證碼欄 `#CHK`：`nodriver_kham_captcha()`（通用 OCR）與 `nodriver_kham_login()`。驗證碼答錯時，頁面只換一張新圖（`#chk_pic` 的 `ts=` 改變）並清空 `#CHK`，**密碼欄保留原值**。

`nodriver_kham_login()` 的規則：

1. 密碼欄已有值時視為已填好，不是只有「這一輪剛填」才算——否則答錯一次後永遠不會再按登入（2026-12-05 真站重現：第二張圖辨識正確、已填入，卻停在登入頁）。
2. `#CHK` 已經有值（通用 OCR 先填了）就不再自己辨識，避免把答案接在後面。
3. `#CHK` 滿 4 碼（`CONST_KHAM_LOGIN_CAPTCHA_LENGTH`）才按登入；同一張圖配同一個答案只送一次（`_state["kham_login_submitted"]`），不會每秒拿錯的答案重送。

---

## 特殊設計 3: 實名驗證對話方塊

### 挑戰

寬宏在某些活動會彈出實名制提示，需要按下確定才能繼續操作。

### 解決方案

負責函式：`nodriver_kham_check_realname_dialog()`

1. 讀取 jQuery UI 對話方塊的訊息文字
2. 文字含「實名制」時按下對話方塊的確定按鈕
3. 等待並確認對話方塊已經關閉

### 注意事項

- **對話方塊是 jQuery UI 的 `ui-dialog`**，不是 Bootstrap 的 modal，選擇器不同。
- **按下後要確認真的關閉。** 主迴圈會反覆呼叫，如果沒有確認關閉就返回，會對同一個對話方塊重複點選。
- **只處理實名制文字。** 其他內容的對話方塊不在這個函式處理（送出後的對話方塊由 `_handle_post_submit_dialog()` 負責，年代售票另有 `nodriver_ticket_close_dialog_with_retry()`）。

---

## 特殊設計 4: 會員優先購彈窗（#456）

### 網站行為（2026-12-05 讀 `UTK0201_00.min.js` 確認）

場次頁 `UTK0201_00` 的優先購列，「立即訂購」呼叫 `VipSellCheck(PERFORMANCE_ID)`：

1. AJAX `GET_FIRST_INFO` 取得 `MEMBER_TYPE_NAME`、`ID_NAME`、`AUTHENTICATION_TYPE`、`PASSWORD_NAME`。
2. 設定標題 `#L_NAME_TITLE`（「請輸入【會員類型】」）與欄位標籤 `#L_ID1`：`ID_NAME` 空白時為「帳號：」；`AUTHENTICATION_TYPE` 為 2 且 `ID_NAME` 空白時為「驗証碼」。
3. `AUTHENTICATION_TYPE` 為 0／2／3 隱藏第二欄 `#TR2`；為 1 時顯示 `#TR2`（帳號＋密碼兩欄式）。
4. **每次呼叫都清空 `#ID1`、`#ID2`**，再顯示 `.popoutBG`。
5. 送出鈕呼叫 `DoVIPLogin()`：POST `DO_FIRST_Click`（`post={"ID1":...,"ID2":...}`），回應以 `jQuery.globalEval` 執行。

### 程式處理

- `nodriver_kham_main()` 在場次頁先呼叫 `nodriver_kham_vip_auto_fill()`；彈窗開著時**本輪不點日期**，否則每點一次「立即訂購」，網站就清空一次欄位。
- 偵測（`CONST_KHAM_VIP_POPUP_JS`）：可見的 `.popoutBG` 內同時有 `#ID1`、`#L_ID1` 與 `DoVIPLogin` 送出鈕。首頁也有 `.popoutBG`（廣告），不算。
- 依標籤決定填什麼（`kham_vip_field_kind()` → `kham_vip_answer()`）：

| 標籤含 | 類別 | 取用設定 |
|--------|------|---------|
| 會員、序號、代碼、優惠、驗證碼、驗証碼（`CONST_KHAM_VIP_CODE_KEYWORDS`）| 序號類 | 優惠代碼（`advanced.discount_code`）|
| 信用卡、卡號（`CONST_KHAM_VIP_CARD_KEYWORDS`）| 卡號類 | 信用卡卡號前綴（`contact.credit_card_prefix`），長度依標籤「前6碼／前六碼／前８碼」取，標籤沒寫長度就用整串 |
| 認證、通關、代號（`CONST_KHAM_VIP_WEAK_CODE_KEYWORDS`）| 序號類 | 優惠代碼 |

  比對順序：序號類 → 卡號類 → 泛用字（認證／通關／代號）。所以「會員卡號」算序號類，「信用卡認證」仍算卡號類。卡號前綴不是純數字或比要求短時視為空白（`get_card_prefix()`）。

- **交給使用者**（彈窗保持開啟、不送出）：兩欄式、對應設定空白、欄位已有人輸入、標籤認不出（例如「帳號：」）。log 印一次「left for manual input」。
- 同一組（標籤, 值）只送一次（`_state["vip_sent"]`），離開場次頁才重設；網站拒絕時不重送。log 只記字數，不記內容。
- PR #426 提出的信用卡前 6／8 碼做法已併入卡號類。

### 不處理：優先登記抽籤認證

節目頁 `UTK0201_` 另有一種彈窗「優先登記抽籤認證」（`DrawVipSellCheck()`／`DoDrawVIPLogin()`，POST `GODRAWVIP`），含 `#DIV_MEMBER` 下拉選單。它是抽籤**登記**，不是購票，偵測刻意不比對 `DoDrawVIPLogin`。

### 驗證狀態

- 2026-12-05 在真實場次頁把 `$.ajax` 換成本機回應（不送出到寬宏），由網站自己的 `VipSellCheck()`／`DoVIPLogin()` 跑 6 種情境：序號、會員碼、卡號前六碼、前 8 碼正確送出且只送一次；設定空白、兩欄式交給使用者。
- 尚未遇到真實優先購場次（當日掃描 28 個節目都沒有 `VipSellCheck` 列）。

---

## 特殊設計 5: 票區頁「更新票數」（#457）

票區頁（`UTK0201_000` 等，含 `#salesTable`）有「更新票數」鈕 `div.btn-update`，`onclick` 為 `refreshArea()`：POST `DO_REFRESH_AREA` 後由 `SetArea` 重建 `#salesTable`，頁面不重新載入。請求進行中頁面變數 `isClick` 為 true；請求失敗時 `isClick` 會一直停在 true。

使用者回報整頁重新整理太頻繁會被鎖半小時以上，所以重試改走 `_kham_refresh_area_counts()`：

0. 呼叫端 `nodriver_kham_performance()` 先用 `util.get_reload_interval()` 取一次間隔，同一個值用於記錄與等待。間隔為 0 表示關閉自動刷新（#396）：不按「更新票數」也不重新整理，直接返回。
1. 確認按鈕、`refreshArea` 函式、`#salesTable` 都在，且 `isClick` 為 false（`CONST_KHAM_REFRESH_AREA_READY_JS`）。
2. 用 `wait_before_reload()` 等待 `max(自動刷新頁面間隔, CONST_KHAM_RELOAD_SETTLE)`（Simple Wait，見機制 13）；按暫停或停止時提早結束，本輪不按也不重新整理。
3. 點按鈕，輪詢到 `isClick` 回到 false，最多 `CONST_KHAM_REFRESH_AREA_TIMEOUT`（3 秒）。
4. 沒有按鈕或逾時就回傳 False，呼叫端退回 `tab.reload()`，重新整理後再等同一個間隔，避免讀到還沒載入的空頁。

log：成功為 `[KHAM AREA] Area counts refreshed via 更新票數`，退回整頁為 `更新票數 did not finish, falling back to reload`。2026-12-05 真站實測每 5 秒一次、全數成功。

---

## 特殊設計 6: 電腦配位（#458）

### 網站行為

票區頁的 `Send()` 在 `$('#BUY_TYPE_1').length > 0 && buyC == 1` 時導向 `UTK0205`（自行選位座位圖），否則走電腦配位。`buyC` 是隱含全域變數，只由兩顆按鈕的 `onclick` 設定；未定義時走電腦配位。

頁面的 jQuery ready handler 一律先點 `#BUY_TYPE_1`（`buyC=1`）。有些場次接著用 `setTimeout(...,100)` 再點 `#BUY_TYPE_2`（`buyC=2`），有些不點：

| 場次 | 伺服器輸出的預設 | 載入後 |
|------|----------------|-------|
| P1EMCIC6 | `BUY_TYPE_2` 紅色 | ready 設 1 → 100 ms 後設 2（電腦配位）|
| P1ILLIF0 | `BUY_TYPE_1` 紅色 | 維持 1（自行選位）|

舊程式看按鈕 class 判斷，ready handler 跑之前 class 不可信，所以開賣時會落到自行選位。

### 程式處理

`nodriver_kham_switch_to_auto_seat()` 讀 `CONST_KHAM_SEAT_MODE_JS`：

| 回傳 | 意義 | 動作 |
|------|------|------|
| `none` | 頁面沒有 `#BUY_TYPE_2` | 直接通過 |
| `loading` | `buyC` 未定義，且 DOMContentLoaded 不到 300 ms | 等待（現在點會被 ready handler 蓋掉）|
| `auto` | `buyC == 2`，或載入超過 300 ms 仍未定義 | 通過 |
| `manual` | `buyC == 1` | 點 `#BUY_TYPE_2` 後再讀 |

最多等 `CONST_KHAM_SEAT_MODE_TIMEOUT`（1.5 秒），仍未確認就**本輪不點票區**（主迴圈 `return tab`）。實際切換時記一行 `[KHAM SEAT MODE] Switched 自行選位 -> 電腦配位`；本來就是電腦配位則不記（更新票數不重新載入頁面，每輪都會讀到 `auto`）。`ticket.com.tw` 走 `nodriver_ticket_switch_to_auto_seat()`，未變更。

2026-12-05 在 P1ILLIF0 真站實測：第一次進票區頁切換 1 次，之後每輪維持電腦配位。

---

## 特殊設計 7: 原生售完提示框（#452）

使用者回報出現原生 alert「該票區已售完！」，程式停住直到手動按確定（原生對話框會卡住頁面 JavaScript）。靜態 JS 找不到這個字串，推論來自選位頁 `ADD_SHOPPING_CAR` 回應經 `jQuery.globalEval` 執行的 `alert()`。

- `_kham_register_alert_handler()`：每個分頁只註冊一次 `cdp.page.JavascriptDialogOpening` handler（`_state["alert_handler_tab"]`）。**不呼叫 `tab.remove_handlers()`**：zendriver 會移除同類型的全部 handler。
- `kham_should_dismiss_alert()`：只關閉 type 為 alert、內容含 `CONST_KHAM_SOLD_OUT_ALERT_KEYWORDS`（已售完、售完、已無可配座位、無可配座位、已被購買、別人搶先一步）的對話框；confirm 與其他內容留給使用者並記 log。
- 暫停中不處理；`handle_java_script_dialog` 回「No dialog is showing」（-32602）時忽略。註冊失敗記 `[KHAM ALERT] [DEGRADED]`。
- 票區頁的「該票區已售完，請選擇其它票區！」是 jQuery `alert1`，不是原生框，不經此處理。

尚未在真站遇到這個原生框；行為由單元測試覆蓋。

---

## UTK RWD 版差異（中職售票）

中信兄弟、味全龍、富邦悍將的售票網是寬宏 UTK 系統的 RWD 新版（ASP.NET Core 改寫），同系統的籃球隊新北中信特攻（TPBL）、臺北富邦勇士（PLG）也適用。各站併入 `src/platforms/kham.py`，與寬宏共用 `nodriver_kham_main()`，不是獨立的平台檔。

> ⚠️ **尚未真站實測**：開發時正值季後、沒有賽事，只用未登入的真實頁面快照驗證過選擇器，沒有實際送單。2026-10-30 以未登入狀態唯讀比對中信特攻的場次（UTK0201）、票區（UTK0204）、場邊特區票數（UTK0202）、選位（UTK0205）頁，選擇器相符；登入與加入購物車仍未實測。富邦勇士只確認過首頁（`FUBONBRAVES|*`、`_ul`、登入彈窗）。不支援會員優先購與季票。

### 站台與路由

| 站台 | 網域 | Cookie 名稱開頭 |
|------|------|----------------|
| 中信兄弟 | `tix.ctbcsports.com`（含 `/BROTHERS/`、`/DEA/` 虛擬目錄；`/DEA/` 為籃球隊中信特攻） | `CTBC_` |
| 味全龍 | `tix.wdragons.com` | `WDRAGONS\|` |
| 富邦悍將 | `guardians.fami.life` | `FBGUARDIANS\|` |
| 臺北富邦勇士（PLG） | `tix.fubonbraves.com` | `FUBONBRAVES\|` |

- 站台清單集中在 `CONST_UTK_RWD_TENANTS`。`src/nodriver_tixcraft.py` 的 `main()` 用 `is_utk_rwd_url()` 判斷網域，把各站歸入寬宏家族。
- RWD 網址拿掉了 `/application/utkNN/` 與 `.aspx`（例如 `/BROTHERS/UTK0201_?PRODUCT_ID=`）。`nodriver_kham_main()` 進場先用 `normalize_utk_rwd_url()` 改寫成寬宏版面（`/application/utk02/utk0201_.aspx?PRODUCT_ID=`），既有的頁型判斷就能直接套用。改寫結果**只供判斷、不可導航**（RWD 站沒有這些路徑）；無圖形界面模式結帳時開啟的仍是原始網址。
- 頁面元素 id 沿用寬宏（`#CHK`、`table#TBL`、`addShoppingCart`、`#dialog-message`）。

### 頁面差異

| 頁面 | RWD 差異 | 處理方式 |
|------|---------|---------|
| 首頁 `UTK0101_`、站台根目錄、虛擬目錄 | 三者都是首頁 | 依「售票網站」設定轉跳 |
| 商品頁 `UTK0201_?PRODUCT_ID=` | 場次列表以 XHR 載入；完整列表在隱藏彈窗 `#PerformanceListTable_popup`，頁內表格最多四場 | 等列表出現後走 `nodriver_kham_date_auto_select()`，先讀彈窗再讀頁內表格；只點以 `location.href` 轉頁的購買鈕，`VipSellCheck()`（會員優先購）列略過 |
| 票區頁 `UTK0204_` | 票區表為 `table.f1 > tbody > tr.saleTr`，售完列顯示「售完」；按下票區只會把點選動作轉給 XHR 載入的座位圖 `<area>` | 等 `#mapdata area` 出現才選區；本頁沒有訂單驗證碼，不跑 OCR |
| 票數頁 `UTK0202_` | 中信的場次列表會直接連到 UTK0202，整場票區列在同一頁（網址沒有 `PERFORMANCE_PRICE_AREA_ID`），每區各有一個 `#AMOUNT` | `nodriver_utk_rwd_assign_ticket_number()` 先選列再加到指定張數，規則見下 |
| 選位頁 `UTK0205_` | 空位沒有 `empty` class，而是帶 `title`、背景圖為 `seat-empty_N.png` 的 `#TBL` 格 | `nodriver_kham_seat_auto_select(rwd=True)` 改用此規則認空位，其餘選位邏輯共用（舞台方向排序見[舞台方向與排序](#舞台方向與排序)） |
| 結帳頁 | 味全為 `UTK0206_02`，其他站為 `UTK0206_` | 改寫後都視為結帳頁 |

**UTK0202 選列規則**（`_pick_utk_rwd_amount_row()`）：
1. 剔除命中排除關鍵字、或剩餘張數少於門票張數的列；售完的票區沒有 `#AMOUNT`，本來就不會列入。
2. 全場票區頁用「票區名稱 + 票種」比對區域關鍵字（空格為 AND，多組依序嘗試）；都對不上時，只有開啟區域自動遞補才依區域排序方式挑一列。
3. 從票區點進來的 UTK0202 票區已固定，只套用排除關鍵字，剩下的列依區域排序方式挑選。
4. 沒有可買的列時不送單：等待自動刷新頁面間隔（`wait_before_reload()`，按暫停或停止時提早結束且不重新整理）後重新整理，再等 `CONST_KHAM_RELOAD_SETTLE` 讓新頁面載入。間隔為 0 時不重新整理（記錄標籤 `[CPBL AMOUNT]`）。

**驗證碼抓圖**：`src/nodriver_common.py` 的 `nodriver_get_captcha_image_from_dom_snapshot()` 除了 `/pic.aspx?TYPE=`，也接受 RWD 的 `/Home/pic?TYPE=`（含虛擬目錄下的 `/DEA/Home/pic`），並略過登入彈窗的 `#master_chk_pic`——它與訂單驗證碼同頁，且在 DOM 中排在前面。

### 登入（#437）

每次進入 `nodriver_kham_main()` 先呼叫 `nodriver_utk_rwd_ensure_login()`，用頁面變數 `_ul` 判斷登入狀態（`'0'` 為訪客，與站方腳本的判斷相同）：

1. **Cookie 優先**：「中職售票 Cookie」有填時，每個站台先試一次 `nodriver_utk_rwd_cookie_login()`。`parse_cookie_string()` 解析整串 Cookie，`filter_utk_rwd_cookies()` 只留名稱開頭屬於目前站台的 Cookie；刪除同名舊 Cookie 後寫入目前網域（host-only），重新載入再看 `_ul`。一串 Cookie 不會跨站混用；log 只記數量，不記值。
2. **帳密彈窗**：Cookie 沒填或無效時，用「中職售票 帳號／密碼」走頁內登入彈窗（`nodriver_utk_rwd_login()`）：開啟 `#popupuser`、OCR 辨識 `#master_chk_pic`、呼叫站方的 `doMasterLogin()`。每站最多送出 5 次、間隔 3 秒（`CONST_UTK_RWD_LOGIN_MAX_TRIES`、`CONST_UTK_RWD_LOGIN_RETRY_SEC`），避免密碼錯誤時鎖帳號；OCR 讀到的不是 4 碼就換一張圖重試，不計入送出次數。
3. **沒開 OCR**：只填帳號密碼，驗證碼與登入留給使用者，之後不再覆寫彈窗內容。
4. **自動登入停止後**：訪客仍可瀏覽，但進到下單頁（UTK0205、UTK0202、UTK0201_001）會停住，等使用者手動登入。帳號是身分證或護照號碼，log 不記任何片段。

---

## 設定範例

帳號密碼在設定介面的帳號區塊填寫，存放於 `accounts.*`。各網站各用各的帳號：

```json
{
  "homepage": "https://kham.com.tw/application/UTK02/UTK0201_00.aspx?PRODUCT_ID=xxx",
  "ticket_number": 2,
  "date_auto_select": {
    "enable": true,
    "date_keyword": "\"12/25\"",
    "mode": "random"
  },
  "area_auto_select": {
    "enable": true,
    "area_keyword": "\"全票\",\"優惠票\"",
    "mode": "random"
  },
  "ocr_captcha": {
    "enable": true
  },
  "accounts": {
    "kham_account": "your_account",
    "kham_password": "your_password"
  },
  "contact": {
    "credit_card_prefix": "41234567"
  },
  "advanced": {
    "verbose": true,
    "auto_reload_page_interval": 5,
    "discount_code": "YOUR-PRESALE-SERIAL"
  }
}
```

| 網站 | 帳號 | 密碼 |
|------|------|------|
| 寬宏 | `accounts.kham_account` | `accounts.kham_password` |
| 年代售票 | `accounts.ticket_account` | `accounts.ticket_password` |
| UDN 售票網 | `accounts.udn_account` | `accounts.udn_password` |
| 中職售票 | `accounts.cpbl_account`（或 `accounts.cpbl_cookie`）| `accounts.cpbl_password` |

其他與 KHAM 有關的設定：

- `advanced.auto_reload_page_interval`（自動刷新頁面間隔）：日期頁、票區頁（「更新票數」或整頁重新整理）、中職售票票數頁的重試間隔；設為 0 時不自動刷新，連「更新票數」也不按。開啟「區間刷新」時，每次在「自動刷新頁面間隔」與上限秒數（`advanced.auto_reload_page_interval_max`）之間隨機取值（`util.get_reload_interval()`）。
- `advanced.discount_code`（優惠代碼）：優先購彈窗的會員碼／優先購序號。
- `contact.credit_card_prefix`（信用卡卡號前綴）：優先購彈窗要求信用卡前 6／8 碼時使用；ibon、TicketPlus 也讀這個設定。

---

## 功能與負責函式對照

選擇器會隨網站改版變動，這裡只列出「哪個功能由哪個函式負責」，選擇器請直接看函式內容。

| 功能 | 負責函式 | 備註 |
|------|---------|------|
| 日期／場次列 | `nodriver_kham_date_auto_select()` | 先以關鍵字與排除關鍵字過濾每一列，再點列內按鈕。舊做法直接找購買按鈕，是 #357 的根因，已移除 |
| 區域列 | `nodriver_kham_area_auto_select()` | |
| 座位圖票種 | `nodriver_kham_seat_type_auto_select()` | 年代版為 `nodriver_ticket_seat_type_auto_select()` |
| 座位圖座位 | `nodriver_kham_seat_auto_select()` | 年代版為 `nodriver_ticket_seat_auto_select()`，UDN 版為 `nodriver_udn_seat_auto_select()` |
| 驗證碼圖片 | `nodriver_get_captcha_image_from_dom_snapshot()` | 在 `nodriver_common.py` |
| 驗證碼換圖 | `nodriver_kham_refresh_captcha()` | |
| 驗證碼輸入 | `nodriver_kham_keyin_captcha_code()` | 依序嘗試多個輸入框選擇器 |
| 票數設定 | `nodriver_kham_performance()` | |
| 電腦配位切換 | `nodriver_kham_switch_to_auto_seat()` | 看頁面變數 `buyC`，不看按鈕 class（#458）|
| 加入購物車 | `nodriver_kham_seat_main()` | 優先直接呼叫頁面的 `addShoppingCart()` |
| 實名對話方塊 | `nodriver_kham_check_realname_dialog()` | jQuery UI 對話方塊 |

---

## 故障排除

### 驗證碼一直失敗

**症狀**：驗證碼一直沒有通過，流程停在驗證碼這一步
**原因**：可能是 OCR 辨識率問題
**解法**：
1. 確認 ddddocr 已正確安裝
2. 檢查驗證碼圖片是否正常載入
3. 啟用 `verbose` 檢視 OCR 結果（記錄標籤 `[KHAM CAPTCHA]`）

### 座位圖無法選擇

**症狀**：停在座位圖頁，程式沒有選到座位
**原因**：可能是票種未正確選擇
**解法**：
1. 確認 `area_keyword` 包含正確的票種名稱
2. 檢查是否已切換到電腦配位（記錄標籤 `[KHAM SEAT MODE]`）
3. 檢視記錄中的選擇結果

### 實名驗證對話方塊無法關閉

**症狀**：實名制提示的對話方塊一直留在畫面上，流程無法繼續
**原因**：對話方塊的結構可能已變更
**解法**：
1. 啟用 `verbose` 模式檢視對話方塊內容
2. 手動確認對話方塊的 HTML 結構
3. 對照 `nodriver_kham_check_realname_dialog()` 內的選擇器並回報

---

## 相關文件

- [Stage 7: 驗證碼處理](../../03-mechanisms/07-captcha-handling.md) — OCR 驗證碼詳解
- [機制 05：區域選擇 (Stage 5)](../../03-mechanisms/05-area-selection.md) — 座位圖處理
- [機制 19：購票資格](../../03-mechanisms/19-purchase-qualification.md) — 會員優先購（KKTIX 與 KHAM）
- [機制 13：主動輪詢](../../03-mechanisms/13-active-polling-pattern.md) — Simple Wait 順序
- [函式結構分析與平台索引](../../02-development/structure.md) — KHAM 函式索引
- [搶票自動化標準功能定義](../../02-development/ticket_automation_standard.md) — 完整流程規範
