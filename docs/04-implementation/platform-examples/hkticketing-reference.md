# 平台實作參考：HKTicketing

**文件說明**：HKTicketing (香港快達票) 平台的實作參考，涵蓋雙架構支援（ASP.NET + SPA）、排隊與錯誤頁重新導向、流量過載偵測、半自動登入等技術重點。
**最後更新**：2026-11-13

> **閱讀方式**：本文件只說明流程、設計原因與容易踩到的陷阱，並指出負責的函式。
> 實際的選擇器、等待時間與判斷條件以 `src/platforms/hkticketing.py` 內對應函式為準，本文件不複製程式碼，避免兩邊不一致。

---

## 平台概述

**平台名稱**：HKTicketing (香港快達票)
**網站**：
- `hkticketing.com` - Type 01 傳統架構（ASP.NET）
- `hkt.hkticketing.com` - Type 02 新架構（SPA）
- `galaxymacau.com` - 澳門銀河（與 Type 01 共用同一套流程）
- `ticketek.com` - Ticketek（與 Type 01 共用同一套流程）

**市場地位**：香港主要票務平台
**主要業務**：演唱會、音樂會、戲劇、體育賽事
**完成度**：90% ✅
**難度級別**：⭐⭐⭐⭐ (極高)

---

## 平台特性

### 核心特點
✅ **優勢**：
- 完整支援兩種架構（Type 01 + Type 02）
- 排隊頁面、錯誤頁面自動重新導向
- Type 02 流量過載頁自動按下刷新按鈕
- 詳細的購票流程控制

⚠️ **挑戰**：
- 雙架構維護複雜度高，日期、區域、票數、下一步各有兩套函式
- Type 02 是 SPA，元素要等畫面渲染後才存在
- 多種排隊／錯誤頁面處理
- Type 02 登入可能出現驗證碼，只能半自動

### 架構說明

#### Type 01: 傳統 ASP.NET 架構
- **URL 特徵**：`shows/show.aspx?`（日期頁）、`/events/…/performances/…`（選票頁）
- **頁面結構**：伺服器端渲染
- **登入方式**：表單登入，全自動

#### Type 02: 新版 SPA 架構
- **URL 特徵**：`hkt.hkticketing.com/hant/#/`
- **頁面結構**：SPA，路由寫在網址的 `#` 之後
- **登入方式**：自動填入帳號密碼並按下登入，驗證碼由使用者手動完成
- **特殊處理**：流量過載偵測

### 特殊機制

1. **排隊與錯誤頁面處理**
   - 網址符合排隊／偵測頁特徵時，直接轉往入口網址
   - 頁面內容出現錯誤或排隊文字時，轉回該網站的首頁

2. **流量過載偵測**（Type 02）
   - 以特定按鈕與「無資料」區塊判斷
   - 找到刷新按鈕時自動按下

3. **iframe 錯誤處理**
   - 檢查同源 iframe 內的錯誤文字
   - 有錯誤時轉回該網站的首頁

4. **Cookie 提示**
   - 每一輪都會嘗試關閉 Cookie 提示

---

## 核心函式索引

所有函式都在 `src/platforms/hkticketing.py`；找函式請直接搜尋名稱。

### Type 01 (傳統架構) 函式

| 階段 | 函式名稱 | 說明 |
|------|---------|------|
| Stage 2 | `nodriver_hkticketing_login()` | 帳號登入（依序嘗試多組選擇器）|
| Stage 3 | `nodriver_hkticketing_accept_cookie()` | 關閉 Cookie 提示 |
| Stage 4 | `nodriver_hkticketing_date_auto_select()` | 日期頁整合流程：選日期、填密碼、按購買 |
| Stage 4 | `nodriver_hkticketing_date_assign()` | 日期選擇核心邏輯 |
| Stage 4 | `nodriver_hkticketing_date_password_input()` | 受密碼保護場次的密碼輸入 |
| Stage 4 | `nodriver_hkticketing_date_buy_button_press()` | 按下購買按鈕並等待網址改變 |
| Stage 5 | `nodriver_hkticketing_area_auto_select()` | 區域自動選擇 |
| Stage 6 | `nodriver_hkticketing_ticket_number_auto_select()` | 票數設定 |
| Stage 9 | `nodriver_hkticketing_ticket_delivery_option()` | 取票方式選擇 |
| Stage 10 | `nodriver_hkticketing_next_button_press()` | 下一步按鈕，按下後等待網址改變 |
| Stage 10 | `nodriver_hkticketing_go_to_payment()` | 座位圖頁按下「前往付款」按鈕 |
| Stage 5-10 | `nodriver_hkticketing_performance()` | 選票頁整合流程 |

### Type 02 (SPA 架構) 函式

| 階段 | 函式名稱 | 說明 |
|------|---------|------|
| Stage 2 | `nodriver_hkticketing_type02_login()` | 半自動登入 |
| Stage 2 | `nodriver_hkticketing_type02_clear_session()` | 登入前清除 localStorage 與 Cookie |
| Stage 3 | `nodriver_hkticketing_type02_check_traffic_overload()` | 流量過載偵測 |
| Stage 3 | `nodriver_hkticketing_type02_event_page()` | 活動頁處理：關閉彈窗、按購票按鈕 |
| Stage 4 | `nodriver_hkticketing_type02_date_assign()` | 日期選擇 |
| Stage 5 | `nodriver_hkticketing_type02_area_auto_select()` | 區域自動選擇 |
| Stage 6 | `nodriver_hkticketing_type02_ticket_number_select()` | 票數設定（逐次點選加減按鈕）|
| Stage 10 | `nodriver_hkticketing_type02_next_button_press()` | 下一步按鈕 |
| Stage 4-10 | `nodriver_hkticketing_type02_performance()` | 選票頁整合流程 |
| Stage 9-10 | `nodriver_hkticketing_type02_confirm_order()` | 確認訂單頁：取票方式、同意條款、送出 |
| Util | `nodriver_hkticketing_type02_dismiss_modal()` | 關閉活動頁彈窗 |
| Util | `nodriver_hkticketing_type02_event_page_buy_button()` | 活動頁購票按鈕 |

### 共用函式

| 階段 | 函式名稱 | 說明 |
|------|---------|------|
| Main | `nodriver_hkticketing_main()` | 主控制流程（URL 路由），三個網站共用 |
| Util | `nodriver_hkticketing_url_redirect()` | 依網址處理排隊／偵測頁的重新導向 |
| Util | `nodriver_hkticketing_content_refresh()` | 依頁面內容處理錯誤頁的重新導向 |
| Util | `nodriver_hkticketing_travel_iframe()` | 同源 iframe 內的錯誤偵測 |
| Util | `nodriver_hkticketing_escape_robot_detection()` | 偵測機器人驗證用的 iframe，只輸出訊息 |
| Util | `nodriver_hkticketing_hide_tickets_blocks()` | 清空選票頁上用不到的區塊 |

不在 `hkticketing.py` 的相關函式：

| 函式名稱 | 位置 | 說明 |
|---------|------|------|
| `nodriver_goto_homepage()` | `src/nodriver_tixcraft.py` | 有填帳號時，啟動後先開登入頁 |
| `nodriver_check_modal_dialog_popup()` | `src/nodriver_common.py` | 偵測頁面上的彈窗，有彈窗時該輪不動作 |
| `wait_before_reload()` | `src/nodriver_common.py` | 重新導向後的等待，按暫停或停止時會提早結束 |

---

## URL 路由表

路由全部寫在 `nodriver_hkticketing_main()`。每一輪先依序執行
`nodriver_hkticketing_url_redirect()`、`nodriver_hkticketing_content_refresh()`、
`nodriver_hkticketing_travel_iframe()`，任何一個觸發重新導向就結束該輪；
接著關閉 Cookie 提示，再依網址判斷頁面型別。

### Type 02 (SPA 架構)

網址含 `hkt.hkticketing.com` 才會進入這一段，並且先做流量過載偵測。

| URL 模式 | 頁面型別 | 處理方式 |
|---------|---------|---------|
| `#/login` | 登入頁 | `nodriver_hkticketing_type02_login()`，成功後轉往設定的「網址」|
| `#/allEvents/detail/…`（不含 `selectTicket`）| 活動頁 | `nodriver_hkticketing_type02_event_page()` |
| `#/allEvents/detail/selectTicket?activityId=` | 選票頁 | 播放音效、`nodriver_hkticketing_type02_performance()` |
| `#/confirmOrder` | 確認訂單頁 | `nodriver_hkticketing_type02_confirm_order()` |
| `#/generateSeat` | 結帳頁 | 視為成功：播放音效、送出通知，之後不再動作 |

### Type 01 (傳統架構)

| URL 模式 | 頁面型別 | 處理方式 |
|---------|---------|---------|
| `hkticketing.com/Secure/ShowLogin.aspx` | 登入頁 | `nodriver_hkticketing_login()`；登入後停在首頁時，轉往設定的「網址」|
| `hkticketing.com/Membership/Login.aspx` | 登入頁 | 同上 |
| `shows/show.aspx?` | 日期選擇 | `date_auto_select.enable` 開啟時呼叫 `nodriver_hkticketing_date_auto_select()`；已送出後改為只呼叫 `nodriver_hkticketing_date_buy_button_press()` |
| `/events/…/performances/…/tickets` | 選票頁 | `area_auto_select.enable` 開啟時播放音效並呼叫 `nodriver_hkticketing_performance()` |
| `/events/…/performances/…/seatmap` | 座位圖頁 | `nodriver_hkticketing_go_to_payment()` |

---

## 特殊設計 1: 流量過載偵測（Type 02）

### 挑戰

Type 02 在高流量時會顯示過載頁面，頁面上只有一顆刷新按鈕，需要偵測後自動按下。

### 流程

負責函式：`nodriver_hkticketing_type02_check_traffic_overload()`，由 `nodriver_hkticketing_main()` 在所有 Type 02 頁面的最前面呼叫。

1. 找過載頁專用的刷新按鈕，按鈕文字含「刷新」、「重試」或「Refresh」時按下
2. 找不到時，改找大型或主要樣式的按鈕，文字含「刷新」、「重試」或「重新載入」時按下
3. 兩者都沒有時，檢查頁面上是否有「無資料」或錯誤頁的區塊
4. 以上任何一項成立就回傳 `True`，主流程等待 1 秒後結束該輪

### 注意事項

- **不是用整頁文字判斷。** 判斷依據是特定按鈕的文字與「無資料」區塊，不會掃描整個頁面的內容。
- **第 3 項只偵測、不按任何按鈕。** 這時仍回傳 `True`，主流程該輪直接結束，不會主動重新整理頁面；頁面沒有自行恢復的話會一直停在這裡。
- **回傳 `True` 時該輪不會執行其他 Type 02 流程。** 修改判斷條件時要避免誤判正常頁面，否則登入、選票、送出都會被跳過。

---

## 特殊設計 2: 排隊與錯誤頁面重新導向

### 挑戰

排隊頁、偵測頁、伺服器錯誤頁都不會自己離開，需要主動轉回可以繼續購票的網址。三個網站的入口網址不同。

### 流程

依網址判斷：`nodriver_hkticketing_url_redirect()`

1. 網址符合 `HKTICKETING_REDIRECT_URL_LIST` 任一項時觸發。清單內容是香港站的 hotshow 排隊頁、偵測頁、澳門銀河的忙碌頁，以及 Ticketek 的 hot0 到 hot19 排隊主機
2. 轉往的網址：香港站是入口頁 `https://entry-hotshow.hkticketing.com/`；澳門銀河與 Ticketek 是該網域的 `default.aspx`
3. 轉址後依「自動刷新頁面間隔(秒)」等待（`wait_before_reload()`）
4. 目前網址就是香港站的入口頁、而頁面內容含「Access denied (403)」或「Current session has been terminated」時，改轉往 `https://hotshow.hkticketing.com/`

依頁面內容判斷：`nodriver_hkticketing_content_refresh()`

1. 只檢查網址符合 `HKTICKETING_CHECK_URL_LIST`（部分符合）或 `HKTICKETING_CHECK_FULL_URL_LIST`（完全相同）的頁面
2. 頁面內容含 `HKTICKETING_CONTENT_RETRY_STRING_LIST` 任一段文字時，轉往該網域的 `default.aspx`
3. 轉址後同樣依「自動刷新頁面間隔(秒)」等待

iframe 內容判斷：`nodriver_hkticketing_travel_iframe()`

1. 逐一讀取頁面上同源 iframe 的內容
2. 含 `HKTICKETING_CONTENT_RETRY_STRING_LIST` 任一段文字時，轉往該網域的 `default.aspx`

### 注意事項

- **不是轉回設定的「網址」。** 三個函式的目的地都是入口頁或該網域的 `default.aspx`，之後要靠網站自己的流程回到活動頁。
- **排隊文字在內容清單，不在網址清單。** 「Hi fans, you're in the queue to」這類排隊訊息放在 `HKTICKETING_CONTENT_RETRY_STRING_LIST`，由內容判斷的函式處理；只有網址在檢查清單內的頁面才會被檢查到。
- **跨網域的 iframe 讀不到內容**，會被略過。
- **「自動刷新頁面間隔(秒)」設為 0 時，轉址後不等待**，主迴圈下一輪會立刻再判斷一次。

---

## 特殊設計 3: Type 02 登入流程

### 挑戰

Type 02 登入時可能跳出驗證碼，程式無法代為完成，所以採半自動：程式填表並按下登入，使用者處理驗證碼，程式等待登入完成。

### 流程

啟動時：`nodriver_goto_homepage()`（`src/nodriver_tixcraft.py`）發現設定的「網址」是 `hkt.hkticketing.com` 且有填帳號時，先開啟 Type 02 登入頁。

登入頁：`nodriver_hkticketing_type02_login()`

1. 讀取 `accounts.hkticketing_account` 與 `accounts.hkticketing_password`，任何一個是空的就輸出提示並返回，由使用者手動登入
2. `nodriver_hkticketing_type02_clear_session()` 清除 localStorage 內與登入相關的項目，並清除瀏覽器 Cookie
3. 填入帳號，再填入密碼（各自依序嘗試多組選擇器）
4. 找登入按鈕，按鈕文字含「登入」或「Login」才按下
5. 每 2 秒檢查一次網址，網址不再含 `#/login` 即視為登入成功，最長等待 180 秒
6. 成功後由 `nodriver_hkticketing_main()` 轉往設定的「網址」；「網址」不是 `hkt.hkticketing.com` 的頁面時轉往 Type 02 首頁

### 注意事項

- **不是寫入 localStorage 的登入權杖。** 現行做法是清除舊的登入狀態後重新填表登入；localStorage 只有「清除」這個動作。
- **清除的是整個瀏覽器的 Cookie**，不只 HKTicketing 的。同一個瀏覽器內其他網站的登入狀態也會消失。
- **等待的 180 秒內不檢查暫停。** 這段期間按暫停不會中斷等待，要等登入完成或逾時才會回到主迴圈。
- **登入按鈕沒按到不算失敗。** 程式會提示使用者手動按下，然後照常進入等待。
- **逾時後主迴圈會再進來一次**，重新清除狀態、重新填表。

---

## 特殊設計 4: Type 02 確認訂單頁

### 流程

負責函式：`nodriver_hkticketing_type02_confirm_order()`

1. **等待頁面載入**：固定等待 2.5 秒
2. **取票方式**：在取票方式選項中找文字含「二維碼」、「QR」或「電子」的項目，尚未選取時點選
3. **同意條款**：依序嘗試條款區塊內的圖示、條款專用的圖示、一般的核取圖示，最後才是一般的核取方塊
4. **彈窗的同意按鈕**：勾選後若跳出條款彈窗，按下文字剛好是「同意」（或含「我同意」「確認同意」）的按鈕
5. **送出**：依序嘗試確認按鈕區塊內的按鈕、文字含「分配座位」「確認訂單」「提交訂單」「確認購買」的按鈕、底部列的主要按鈕，最後才是排除搜尋／關閉／取消後的第一顆主要按鈕
6. **確認結果**：等待 1.5 秒後檢查網址是否已到 `#/generateSeat`

### 注意事項

- **同意條款不是 `<input type="checkbox">`，是 SVG 圖示。** 是否已勾選要看圖示引用的是 `#icon-weixuanzhong`（未選）還是 `#icon-xuanzhong`（已選），所以一般的核取方塊寫法在這一頁無效。
- **彈窗按鈕要比對完整文字。** Cookie 提示的按鈕是「同意並關閉」，只比對「含有同意」會按錯。
- **沒有防重入狀態。** 停在確認訂單頁時，主迴圈每一輪都會重跑整個流程（含開頭的 2.5 秒等待）；送出按鈕按下後頁面沒有前進，下一輪就會再按一次。修改這個函式時要留意重複送出。
- **取票方式或同意條款沒處理成功也會繼續往下**，只記錄訊息；送出按鈕被停用時不會按下。

---

## 特殊設計 5: Type 02 票數設定

### 流程

負責函式：`nodriver_hkticketing_type02_ticket_number_select()`

1. 讀取目前顯示的票數，算出與「張數」的差
2. 差是正數按加號、負數按減號，**每按一下是一次獨立的腳本呼叫**，中間有短暫的隨機延遲
3. 按完後再讀一次票數，與「張數」相同才回傳成功

### 注意事項

- **不能在同一段腳本內連按多下。** 函式說明指出 React 18 會把同一次腳本執行內的多次同步狀態更新合併，連按 N 下只會算 1 下。
- **一定要回讀驗證。** 點選不會拋出例外，票數沒變也看不出來；回讀不符就回傳失敗，`nodriver_hkticketing_type02_performance()` 該輪不會按下一步。
- **票數控制項在選好區域後才出現**，所以順序固定是日期、區域、票數、下一步。

---

## 特殊設計 6: Type 01 登入與日期密碼

### 流程

登入：`nodriver_hkticketing_login()`

1. 啟動時 `nodriver_goto_homepage()` 發現「網址」是 `hkticketing.com` 且有填帳號，先開啟 Type 01 登入頁
2. 帳號欄是空的才輸入；已有內容且與設定的帳號不同時不覆寫，直接返回
3. 密碼欄是空的才輸入
4. 點選登入按鈕；點選失敗或找不到按鈕時，改對密碼欄送出 Enter 鍵（`send_keys(SpecialKeys.ENTER)`）
5. 成功後由 `nodriver_hkticketing_main()` 判斷是否需要轉回設定的「網址」

日期密碼：`nodriver_hkticketing_date_password_input()`

1. 日期頁出現密碼欄時，從「使用者自定字典」取得候選答案（`util.get_answer_list_from_user_guess_string()`）
2. 取第一個不在失敗清單內的答案，填入後送出 Enter 鍵（`send_keys(SpecialKeys.ENTER)`）
3. 把這個答案加進失敗清單；同一頁再次執行到這個函式時，會跳過清單內的答案改試下一個

### 注意事項

- **帳號長度要大於 4 個字元**，主流程才會呼叫 Type 01 登入。
- **Type 01 的登入頁判斷只認 `hkticketing.com` 的兩個登入網址。** 澳門銀河與 Ticketek 沒有自動登入，也沒有對應的帳號設定。
- **失敗清單放在模組的 `_state`，離開日期頁就清空。** 同一個密碼不會在同一頁重複嘗試；候選答案用完後不再輸入，交還使用者手動處理。
- **日期頁有防重入狀態。** 購買按鈕按下後 `_state` 會記錄「已送出」，之後每一輪只補按購買按鈕，不再重選日期，也不會再回到密碼輸入；離開日期頁時重設。

---

## 設定範例

帳號密碼在設定介面的帳號區塊「HKTICKETING」欄位填寫，存放於 `accounts.*`。Type 01 與 Type 02 共用同一組帳號：

```json
{
  "homepage": "https://hkt.hkticketing.com/hant/#/allEvents/detail/xxx",
  "ticket_number": 2,
  "date_auto_select": {
    "enable": true,
    "date_keyword": "\"12/25\"",
    "mode": "random"
  },
  "area_auto_select": {
    "enable": true,
    "area_keyword": "\"A區\",\"B區\"",
    "mode": "random"
  },
  "date_auto_fallback": false,
  "area_auto_fallback": false,
  "accounts": {
    "hkticketing_account": "your_email@example.com",
    "hkticketing_password": "your_password"
  },
  "advanced": {
    "verbose": true,
    "auto_reload_page_interval": 5,
    "play_sound": {
      "ticket": true,
      "order": true
    }
  }
}
```

| 設定介面名稱 | 設定鍵 | 在本平台的作用 |
|-------------|--------|---------------|
| 網址 | `homepage` | 決定走 Type 01 或 Type 02，也是登入後轉往的頁面 |
| 張數 | `ticket_number` | 票數 |
| 日期關鍵字／日期排序方式 | `date_auto_select.date_keyword`／`date_auto_select.mode` | 日期選擇 |
| 區域關鍵字／區域排序方式 | `area_auto_select.area_keyword`／`area_auto_select.mode` | 區域選擇 |
| 日期自動遞補／區域自動遞補 | `date_auto_fallback`／`area_auto_fallback` | 關鍵字都沒有符合時，是否改從所有可選項目中挑選 |
| 自動刷新頁面間隔(秒) | `advanced.auto_reload_page_interval` | 排隊／錯誤頁重新導向後的等待秒數 |
| 使用者自定字典 | `advanced.user_guess_string` | Type 01 日期頁密碼的候選答案 |
| HKTICKETING | `accounts.hkticketing_account`／`accounts.hkticketing_password` | 登入帳號與密碼 |

---

## 常見問題與解決方案

### Q1: Type 02 一直顯示流量過載？

**A**: 這是網站的高流量保護機制。

**處理方式**：
- 頁面上有刷新按鈕時，程式會自動按下
- 頁面只顯示「無資料」而沒有按鈕時，程式只會等待，需要時請手動重新整理

### Q2: Type 02 登入卡住？

**A**: 多半是驗證碼沒有完成。

**解決方案**：
1. 確認設定介面「HKTICKETING」欄位的帳號密碼正確
2. 程式填完帳號密碼後，在瀏覽器手動完成驗證碼
3. 180 秒內沒有完成會逾時，程式會重新填表再等一次

### Q3: 如何判斷使用哪種架構？

**A**: 根據網址自動判斷：
- 網址含 `hkt.hkticketing.com` → Type 02
- 其他 `hkticketing.com`、`galaxymacau.com`、`ticketek.com` 的網址 → Type 01

### Q4: 找不到符合的區域時會重新整理嗎？

**A**: 不會。兩種架構的選票頁整合函式在選不到區域時都只是返回，下一輪主迴圈再試一次，不會主動重新整理頁面。

**檢查項目**：
1. 啟用「輸出除錯訊息」，檢視記錄中列出的可選區域
2. 確認「區域關鍵字」與頁面上的文字相符
3. 需要在沒有符合項目時改選其他區域，請開啟「區域自動遞補」

---

## 功能與負責函式對照

選擇器會隨網站改版變動，這裡只列出「哪個功能由哪個函式負責」，選擇器請直接看函式內容。
Type 02 的日期、區域、票數使用帶雜湊字尾的 class 名稱，網站重新建置後可能失效，失效時先檢查這幾個函式。

### Type 01

| 功能 | 負責函式 | 備註 |
|------|---------|------|
| 登入表單 | `nodriver_hkticketing_login()` | 帳號、密碼、登入按鈕各有多組選擇器 |
| 日期下拉選單 | `nodriver_hkticketing_date_assign()` | 只有單一場次的頁面沒有下拉選單，直接視為已選；售完與停售的場次會被濾掉 |
| 日期頁密碼 | `nodriver_hkticketing_date_password_input()` | |
| 購買按鈕 | `nodriver_hkticketing_date_buy_button_press()` | 按鈕被停用時改用腳本解除停用後點選；按下後最長等待 10 秒讓網址改變 |
| 區域清單 | `nodriver_hkticketing_area_auto_select()` | 會套用「排除關鍵字」；有其他選項或有設定關鍵字時略過「Best available」 |
| 票數下拉選單 | `nodriver_hkticketing_ticket_number_auto_select()` | 選取後另外觸發事件，讓頁面的資料繫結更新 |
| 取票方式 | `nodriver_hkticketing_ticket_delivery_option()` | 澳門銀河不呼叫 |
| 下一步按鈕 | `nodriver_hkticketing_next_button_press()` | 找不到時重試一次；按下後最長等待 10 秒讓網址改變 |
| 前往付款按鈕 | `nodriver_hkticketing_go_to_payment()` | 按下後最長等待 15 秒讓網址改變 |

### Type 02

| 功能 | 負責函式 | 備註 |
|------|---------|------|
| 登入表單 | `nodriver_hkticketing_type02_login()` | |
| 過載頁刷新按鈕 | `nodriver_hkticketing_type02_check_traffic_overload()` | |
| 活動頁彈窗 | `nodriver_hkticketing_type02_dismiss_modal()` | 點選前先把按鈕捲到畫面內 |
| 活動頁購票按鈕 | `nodriver_hkticketing_type02_event_page_buy_button()` | 專用選擇器找不到時，改找文字含「購票」「Buy」「立即」「選購」的按鈕 |
| 場次清單 | `nodriver_hkticketing_type02_date_assign()` | 最多等待約 3 秒讓場次出現；已選場次符合關鍵字時保留 |
| 區域清單 | `nodriver_hkticketing_type02_area_auto_select()` | 略過停用的區域；不套用「排除關鍵字」 |
| 票數加減按鈕 | `nodriver_hkticketing_type02_ticket_number_select()` | 見特殊設計 5 |
| 下一步按鈕 | `nodriver_hkticketing_type02_next_button_press()` | 以按鈕文字「下一步」或「Next」尋找 |
| 取票方式、同意條款、送出 | `nodriver_hkticketing_type02_confirm_order()` | 見特殊設計 4 |

---

## 相關文件

- 📋 [Stage 11: 排隊與付款機制](../../03-mechanisms/11-queue-payment.md) - 排隊偵測詳解
- 📋 [Stage 4: 日期選擇機制](../../03-mechanisms/04-date-selection.md) - 日期選擇邏輯
- 🏗️ [程式碼結構分析](../../02-development/structure.md) - HKTicketing 函式索引
- 📖 [12-Stage 標準](../../02-development/ticket_automation_standard.md) - 完整流程規範

---

## 版本歷史

| 版本 | 日期 | 變更內容 |
|------|------|---------|
| v1.0 | 2024 | 初版：Type 01 基本支援 |
| v1.1 | 2025-08 | Type 02 SPA 支援 |
| v1.2 | 2025-10 | 排隊頁面處理最佳化 |
| v1.3 | 2025-12 | 流量過載偵測 + 完整文件 |
| **v1.4** | **2026-11** | **文件改為指向函式：移除程式碼片段、選擇器表與行號；設定範例改用 `accounts.*`；排隊重新導向、流量過載偵測、Type 02 登入、確認訂單頁的說明對齊現行程式；補上澳門銀河與 Ticketek** |
