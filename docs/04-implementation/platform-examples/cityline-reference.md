# 平台實作參考：Cityline

**文件說明**：Cityline (城市電腦售票) 平台的實作參考，涵蓋多網域架構、驗證碼信登入、Cloudflare Turnstile、多分頁處理等技術重點。
**最後更新**：2026-11-25

> **閱讀方式**：本文件只說明流程、設計原因與容易踩到的陷阱，並指出負責的函式。
> 實際的選擇器、等待時間與判斷條件以 `src/platforms/cityline.py` 內對應函式為準，本文件不複製程式碼，避免兩邊不一致。

---

## 平台概述

**平台名稱**：Cityline (城市電腦售票)
**網站**：
- `www.cityline.com` - 主站入口與會員登入
- `shows.cityline.com` - 活動展示頁面
- `venue.cityline.com` - 購票流程頁面
- `www.cityline.com.hk` - 香港站的會員登入（與主站是不同的登入網域）

**市場地位**：香港最大票務平台
**主要業務**：演唱會、音樂會、戲劇、體育賽事
**實作狀態**：見 [平台實作狀態](../../02-development/structure.md#平台實作狀態)
**難度級別**：高

---

## 平台特性

### 核心特點
✅ **優勢**：
- 完整的購票流程支援
- 多分頁處理
- 首頁廣告清除
- Cookie 同意按鈕處理

⚠️ **挑戰**：
- 多網域架構（主站、shows、venue，另有 .com.hk 登入網域）
- Cloudflare Turnstile 驗證（登入頁與登入彈窗各一處）
- 登入採驗證碼信，驗證碼必須由使用者輸入
- 購票頁面在操作過程中會重新繪製，先前取得的元素會失效

### 特殊機制

1. **多網域架構**
   - `www.cityline.com/Events.html` - 首頁
   - `www.cityline.com/Login.html`，以及 `www.cityline.com.hk` 的 `Login.html` - 登入頁
   - `shows.cityline.com` - 活動頁面（購票按鈕）
   - `venue.cityline.com/.../eventDetail` - 只有登入彈窗與繼續按鈕，**不在這一頁選日期**
   - `venue.cityline.com/.../performance` - 日期、區域、票數都在這一頁
   - `venue.cityline.com/.../shoppingBasket` - 購物車（成功頁面）

2. **購票按鈕等待**
   - 活動頁面的購票按鈕由頁面腳本產生，需要等它出現
   - 等不到時印出可能原因，交還使用者手動點選

3. **登入彈窗**
   - eventDetail 頁可能彈出登入提示，內含 Turnstile
   - 按鈕可按之後自動點選

4. **多分頁處理**
   - 出現第二個分頁時，改用新分頁並關閉原本的分頁

---

## 核心函式索引

所有函式都在 `src/platforms/cityline.py`；找函式請直接搜尋名稱。

| 階段 | 函式名稱 | 說明 |
|------|---------|------|
| Main | `nodriver_cityline_main()` | 主控制流程（URL 路由），回傳接下來要使用的分頁 |
| Stage 2 | `is_cityline_login_page()` | 判斷是否為登入頁（主站與 .com.hk 都算）|
| Stage 2 | `nodriver_cityline_login()` | 登入頁：填入帳號、處理 Turnstile、按下登入按鈕 |
| Stage 2 | `nodriver_cityline_check_login_modal()` | eventDetail 頁的登入彈窗 |
| Stage 3 | `nodriver_cityline_cookie_accept()` | Cookie 同意按鈕 |
| Stage 3 | `nodriver_cityline_clean_ads()` | 首頁廣告清除 |
| Stage 3 | `nodriver_cityline_press_buy_button()` | 活動頁面的購票按鈕（等待後點選）|
| Stage 3 | `nodriver_cityline_purchase_button_press()` | eventDetail 頁的進入點，只負責呼叫繼續按鈕 |
| Stage 3 | `nodriver_cityline_continue_button_press()` | 點選繼續按鈕，前往 performance 頁 |
| Stage 4 | `nodriver_cityline_date_auto_select()` | 日期自動選擇（performance 頁）|
| Stage 5 | `nodriver_cityline_area_auto_select()` | 區域自動選擇 |
| Stage 5 | `_cityline_collect_available_areas()` | 收集可選區域，先濾掉售完與排除關鍵字 |
| Stage 5 | `_cityline_area_match_text()` | 取出用來比對關鍵字的文字（區域名稱加票價）|
| Stage 5 | `_cityline_click_area_radio()` | 點選區域的單選鈕 |
| Stage 6 | `nodriver_cityline_ticket_number_auto_select()` | 票數設定 |
| Stage 4-10 | `nodriver_cityline_performance()` | performance 頁整合流程（日期、區域、票數、下一步）|
| Stage 10 | `nodriver_cityline_next_button_press()` | 下一步按鈕 |
| Stage 11 | `nodriver_cityline_check_shopping_basket()` | 購物車頁面：音效與通知 |
| Util | `nodriver_cityline_close_second_tab()` | 多分頁處理 |
| Util | `nodriver_cityline_auto_retry_access()` | 目前沒有任何地方呼叫（`nodriver_cityline_main()` 內的呼叫已停用）|

共用函式（不在 `src/platforms/cityline.py`）：

| 函式名稱 | 位置 | 說明 |
|---------|------|------|
| `nodriver_goto_homepage()` | `src/nodriver_tixcraft.py` | 啟動時決定先開登入頁還是活動頁 |
| `handle_cloudflare_challenge()` | `src/nodriver_common.py` | Turnstile 處理，登入頁與登入彈窗共用 |
| `wait_before_reload()` | `src/nodriver_common.py` | 重新載入前的等待，按暫停或停止會提前結束 |
| `check_and_handle_pause()` | `src/nodriver_common.py` | 暫停檢查 |

---

## URL 路由表

主迴圈（`src/nodriver_tixcraft.py`）只要網址含 cityline.com 就呼叫 `nodriver_cityline_main()`，並把它回傳的分頁當成之後使用的分頁。函式內依下表由上往下判斷，同一輪可能符合多列。

| URL 模式 | 頁面型別 | 處理方式 |
|---------|---------|---------|
| 含 `msg.cityline.com` 或 `event.cityline.com` | - | 只讀取頁面內容，目前不做其他動作 |
| 含 `/Events.html` | 首頁 | `nodriver_cityline_cookie_accept()`、`nodriver_cityline_clean_ads()`，再轉往設定的「網址」|
| 登入頁（`is_cityline_login_page()`）| 登入 | `nodriver_cityline_cookie_accept()`、`nodriver_cityline_login()` |
| 所有 Cityline 頁面 | - | `nodriver_cityline_close_second_tab()` |
| 含 `shows.cityline.com` | 活動頁面 | `nodriver_cityline_press_buy_button()` |
| 含 `venue.cityline.com` 與 `/eventDetail?` | 登入彈窗、繼續按鈕 | `nodriver_cityline_check_login_modal()`、`nodriver_cityline_purchase_button_press()` |
| 含 `venue.cityline.com` 與 `/performance?` | 日期、區域、票數 | 有票音效、`nodriver_cityline_performance()` |
| 含 `venue.cityline.com` 與 `/shoppingBasket` | 購物車 | `nodriver_cityline_check_shopping_basket()` |

---

## 特殊設計 1: 登入（驗證碼信）

### 流程

1. **決定起始頁**：`nodriver_goto_homepage()` 發現「網址」屬於 Cityline、且「cityline」列的帳號有填寫時，先開登入頁而不是活動頁。「網址」屬於 cityline.com.hk 時改開 .com.hk 的登入頁，並把原本的「網址」帶在登入網址上，登入後直接回到活動頁
2. **判斷登入頁**：`nodriver_cityline_main()` 以 `is_cityline_login_page()` 判斷，帳號長度大於 4 個字元才呼叫 `nodriver_cityline_login()`
3. **填入帳號**：`nodriver_cityline_login()` 第一次被呼叫時填入帳號並記下已填寫
4. **處理 Turnstile**：之後的每一輪先看 Turnstile 是否已有結果；還沒有、而且這次登入尚未嘗試過，就呼叫一次 `handle_cloudflare_challenge()`
5. **按下登入按鈕**：登入按鈕變成可按之後自動點選，網站隨即把驗證碼寄到信箱
6. **等使用者輸入驗證碼**：之後函式不再做任何動作，只等網址離開登入頁
7. **重設旗標**：離開登入頁後，`nodriver_cityline_main()` 把登入相關旗標清掉，下一次登入從頭開始

### 注意事項

- **只填帳號，沒有密碼流程。** 預設設定裡雖然有 `accounts.cityline_password` 這個鍵，但 `src/platforms/cityline.py` 沒有讀取它，設定介面的「cityline」列也只有帳號欄位。
- **驗證碼一定要使用者自己輸入。** 程式不會讀信箱。
- **Turnstile 每次登入只主動處理一次。** 沒有成功的話不會再試，改為等待登入按鈕變成可按（使用者手動完成驗證也算）。
- **登入頁的 Turnstile 不歸主迴圈管。** 主迴圈在登入頁會跳過通用的 Cloudflare 偵測，因為通用處理與登入流程同時操作同一個表單會互相干擾。
- **登入網域有兩個。** `is_cityline_login_page()` 把網域與路徑分開檢查：直接比對 `cityline.com/Login.html` 這個字串，遇到 cityline.com.hk 的登入頁會因為中間多了 `.hk` 而比對失敗。
- **一定要重設旗標。** venue 頁面可能要求在 .com.hk 再登入一次；不重設的話，第二次登入會跳過填帳號，或一直停在「等待驗證碼」。
- **主站登入後會先回首頁。** 主站登入網址指定登入後回到首頁，再由 `nodriver_cityline_main()` 的首頁分支轉往「網址」。這次重新導向有間隔限制（沿用「自動刷新頁面間隔(秒)」，設為 0 時以 3 秒計），「網址」填的就是首頁時不會重新導向。

---

## 特殊設計 2: 活動頁面的購票按鈕

### 挑戰

購票按鈕由頁面腳本產生，頁面剛載入時還不存在。

### 流程

負責函式：`nodriver_cityline_press_buy_button()`

1. `nodriver_cityline_main()` 在活動頁面、且尚未按過購票按鈕時呼叫
2. 以固定間隔反覆檢查按鈕是否已經存在且看得見，有等待上限
3. 找到後以頁面腳本點選，記下已按過
4. 網址離開活動頁面後清除「已按過」的記號

### 注意事項

- **只判斷「存在且看得見」。** 不判斷按鈕是否停用，也不處理開賣倒數。
- **等不到不算失敗結束。** 逾時後印出三個可能原因（廣告封鎖程式擋掉頁面腳本、開發人員工具的請求封鎖規則、頁面尚未載入完成）並請使用者手動點選；因為沒有記下已按過，下一輪會再等一次。
- **不能封鎖 `others.min.js`。** 購票按鈕要靠這支腳本才會出現，`nodrver_block_urls()`（`src/nodriver_tixcraft.py`）的封鎖清單刻意把它排除在外。
- **廣告清除只在首頁執行。** 為了避免誤刪購票按鈕，`nodriver_cityline_clean_ads()` 已拿掉 `[id*="ad-"]`、`[class*="ad-"]` 這類寬鬆的選擇器，只用明確的廣告選擇器，並且跳過含有購票按鈕的區塊。
- **等待期間不檢查暫停。** 暫停只在函式開頭檢查一次。

---

## 特殊設計 3: eventDetail 頁（登入彈窗與繼續按鈕）

### 流程

1. **登入彈窗**：只要在 eventDetail 頁，每一輪都先呼叫 `nodriver_cityline_check_login_modal()`
   1. 彈窗存在且看得見、而且尚未處理過，才往下做
   2. 登入按鈕已經可按就直接點選
   3. 還不能按：先等一小段時間讓 Turnstile 自行通過；仍不行才呼叫一次 `handle_cloudflare_challenge()`，再等一小段時間
   4. 按鈕可按後以頁面腳本點選，並記下「彈窗已處理」
2. **繼續按鈕**：尚未按過時呼叫 `nodriver_cityline_purchase_button_press()`，它再呼叫 `nodriver_cityline_continue_button_press()` 點選繼續按鈕，前往 performance 頁

### 注意事項

- **這一頁不選日期。** 日期、區域、票數都在 performance 頁處理（見特殊設計 4）。
- **繼續按鈕受 `date_auto_select.enable` 控制。** 這個鍵關閉時不會自動按繼續。設定介面沒有對應欄位，只能在 `settings.json` 修改，預設為開啟。
- **「彈窗已處理」要在對的時機重設。** 完全離開 venue 網域、或成功進入 performance 頁時重設。在 .com.hk 再登入一次後回到 eventDetail，彈窗會帶著全新、尚未通過的 Turnstile 再出現一次；沒有重設的話會被當成已處理而略過，彈窗就擋住繼續按鈕（#366）。
- **彈窗內的按鈕是否可按，看的是樣式而不是 disabled 屬性。**
- **彈窗按鈕與繼續按鈕都用頁面腳本點選。** 彈窗按鈕可能位於可捲動的容器內，用 CDP 計算點選位置會失敗。
- **`nodriver_cityline_check_login_modal()` 每次呼叫開頭都有一段等待**，所以停留在 eventDetail 頁時主迴圈會明顯變慢，這是預期行為。

---

## 特殊設計 4: performance 頁（日期、區域、票數、下一步）

### 流程

負責函式：`nodriver_cityline_performance()`，前一步成功才做下一步：

1. **日期**：`nodriver_cityline_date_auto_select()`
2. **區域**：`nodriver_cityline_area_auto_select()`
   1. `_cityline_collect_available_areas()` 收集區域，先濾掉售完與符合「排除關鍵字」的項目
   2. 以「區域關鍵字」比對 `_cityline_area_match_text()` 取出的文字
   3. `_cityline_click_area_radio()` 點選單選鈕
3. **票數**：`nodriver_cityline_ticket_number_auto_select()`
4. **下一步**：`nodriver_cityline_next_button_press()`

只有下一步按鈕成功按下，`nodriver_cityline_performance()` 才回傳成功，`nodriver_cityline_main()` 才記下「已處理」。在那之前，主迴圈每一輪都會從日期重做一次。

### 注意事項

- **進入條件是 `area_auto_select.enable`。** 這個鍵關閉時整段流程都不執行。設定介面沒有對應欄位，預設為開啟。
- **沒有日期按鈕就不會往下做。** 日期這一步沒有成功，區域、票數、下一步都不執行。
- **日期沒有符合關鍵字時**：「日期自動遞補」開啟則從所有日期中依「日期排序方式」選一個；關閉則不選。關閉、而且頁面上完全沒有日期按鈕時，若 `tixcraft.auto_reload_coming_soon_page` 為開啟，會等待「自動刷新頁面間隔(秒)」後重新載入頁面；間隔設為 0 時不重新載入，等待期間按暫停也不會重新載入。
- **日期不套用「排除關鍵字」**，只有區域會套用。
- **區域只比對「區域名稱加票價」。** 過去比對整列文字，`GA` 這類短關鍵字或 `799` 這類數字會比對到狀態文字、剩餘座位數等雜訊而選錯區域，而且每個活動錯的方式不同（#367）。
- **排除與售完要在比對前濾掉。** 關鍵字比對與遞補共用同一份清單，被排除的區域才不會在遞補時被選到。
- **區域沒有符合、「區域自動遞補」又關閉時**，不選也不重新載入，等使用者手動處理，避免買到不想要的區域。
- **點選單選鈕前要重新定位。** 頁面在選擇過程中會重新繪製，比對時取得的元素隨之失效，從失效的元素找單選鈕只會得到空值，結果是區域一直沒被選到、流程無限重複（#367）。現行做法是用區域文字在目前的頁面上重新找到那一列，並在同一次腳本執行中點選；失敗才退回使用原本取得的元素。
- **票數必須有完全相同的選項。** 下拉選單裡沒有等於「張數」的選項時，票數設定失敗、下一步不會按。Cityline 沒有「不足張數仍購買」的處理。
- **「已處理」只在完全離開 venue 網域時重設。** 下一步按下之後頁面若仍停在 performance 頁，不會自動重做。
- **進入 performance 頁時播放一次音效**（「有票時播放音效」開啟時）。

---

## 特殊設計 5: 多分頁處理

### 流程

負責函式：`nodriver_cityline_close_second_tab()`，`nodriver_cityline_main()` 每一輪都會呼叫。

1. 瀏覽器只有一個分頁時直接回傳原分頁
2. 有多個分頁時，逐一檢查其他分頁，找到第一個網址以 https 開頭的
3. 先啟用找到的那個分頁，再關閉原本的分頁，回傳找到的那個分頁
4. `nodriver_cityline_main()` 把這個分頁回傳給主迴圈，之後的操作都在新分頁上

### 注意事項

- **方向是「跟著新分頁走」。** 留下的是新分頁，被關閉的是原本的分頁，不是反過來。
- **必須把分頁回傳出去。** 主迴圈以 `nodriver_cityline_main()` 的回傳值取代手上的分頁；修改時漏掉回傳，主迴圈會繼續操作已經關閉的分頁。
- **不區分分頁是誰開的。** 任何其他 https 分頁都會被當成新分頁，所以執行期間不要在同一個瀏覽器另開分頁。

---

## 特殊設計 6: Cloudflare Turnstile

### 流程

Turnstile 出現在兩個地方，處理方式都是呼叫共用的 `handle_cloudflare_challenge()`（`src/nodriver_common.py`）：

1. **登入頁**：`nodriver_cityline_login()`，先看 Turnstile 的結果欄位是否已有值
2. **eventDetail 的登入彈窗**：`nodriver_cityline_check_login_modal()`，先等它自行通過

### 注意事項

- **判斷是否通過，靠的是結果欄位或按鈕狀態。** Turnstile 本體位於 Shadow DOM 內，一般的頁面查詢找不到，詳見 [Cloudflare Turnstile 機制](../../03-mechanisms/15-cloudflare-turnstile.md)。
- **兩處的重試方式不同。** 登入頁每次登入只主動處理一次，之後等按鈕變成可按；登入彈窗則是主迴圈每一輪各嘗試一次，直到按鈕可按為止。兩處都接受使用者手動完成驗證。
- **登入頁由平台模組負責，主迴圈不介入**（見特殊設計 1）。其他頁面若出現整頁的 Cloudflare 檢查，仍由主迴圈的通用偵測處理。

---

## 設定範例

帳號在設定介面「自動填表單」分頁的「cityline」列填寫，存放於 `accounts.*`：

```json
{
  "homepage": "https://shows.cityline.com/tc/2026/your-event.html",
  "ticket_number": 2,
  "date_auto_select": {
    "enable": true,
    "date_keyword": "\"12/25\"",
    "mode": "random"
  },
  "area_auto_select": {
    "enable": true,
    "area_keyword": "\"A區\",\"B區\",\"C區\"",
    "mode": "random"
  },
  "date_auto_fallback": false,
  "area_auto_fallback": false,
  "accounts": {
    "cityline_account": "your_email@example.com"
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

關鍵字在 `settings.json` 內是「每個關鍵字各自加引號、以逗號分隔」的格式；在設定介面輸入時以分號分隔即可，儲存時會自動轉換。

| 設定介面欄位 | 設定鍵 | 在 Cityline 的作用 |
|-------------|--------|-------------------|
| 網址 | `homepage` | 活動頁面網址；不要填首頁，否則登入後不會轉往活動頁面 |
| 張數 | `ticket_number` | 票數下拉選單必須有相同的選項 |
| 日期關鍵字／日期排序方式 | `date_auto_select.date_keyword`、`date_auto_select.mode` | performance 頁的日期 |
| 日期自動遞補 | `date_auto_fallback` | 日期沒有符合時是否改選其他日期 |
| 區域關鍵字／區域排序方式 | `area_auto_select.area_keyword`、`area_auto_select.mode` | 比對區域名稱加票價 |
| 區域自動遞補 | `area_auto_fallback` | 區域沒有符合時是否改選其他區域 |
| 排除關鍵字 | `keyword_exclude` | 只套用在區域 |
| cityline → 帳號 | `accounts.cityline_account` | 長度需大於 4 個字元才會自動填入 |
| 自動刷新頁面間隔(秒) | `advanced.auto_reload_page_interval` | 首頁轉往「網址」的間隔、沒有日期時的重新載入等待 |
| 有票時播放音效／訂購時播放音效 | `advanced.play_sound` | 進入 performance 頁／進入購物車 |

---

## 功能與負責函式對照

選擇器會隨網站改版變動，這裡只列出「哪個功能由哪個函式負責」，選擇器請直接看函式內容。

| 功能 | 負責函式 | 備註 |
|------|---------|------|
| 啟動時開登入頁 | `nodriver_goto_homepage()` | 在 `src/nodriver_tixcraft.py` |
| 登入頁判斷 | `is_cityline_login_page()` | 主站與 .com.hk 共用 |
| 帳號輸入、登入按鈕 | `nodriver_cityline_login()` | 依序嘗試兩種輸入框 |
| Cookie 同意按鈕 | `nodriver_cityline_cookie_accept()` | 依序嘗試多個選擇器；首頁與登入頁呼叫 |
| 廣告清除 | `nodriver_cityline_clean_ads()` | 只在首頁；跳過含購票按鈕的區塊 |
| 購票按鈕（活動頁面）| `nodriver_cityline_press_buy_button()` | 只認單一按鈕 |
| 登入彈窗 | `nodriver_cityline_check_login_modal()` | 每輪檢查，處理過就略過 |
| 繼續按鈕（eventDetail）| `nodriver_cityline_continue_button_press()` | 由 `nodriver_cityline_purchase_button_press()` 呼叫 |
| 日期按鈕 | `nodriver_cityline_date_auto_select()` | 在 performance 頁 |
| 區域清單與過濾 | `_cityline_collect_available_areas()` | 售完、排除關鍵字 |
| 區域比對文字 | `_cityline_area_match_text()` | 區域名稱加票價；取不到時退回整列文字 |
| 區域單選鈕 | `_cityline_click_area_radio()` | 重新定位後點選 |
| 票數下拉選單 | `nodriver_cityline_ticket_number_auto_select()` | |
| 下一步按鈕 | `nodriver_cityline_next_button_press()` | 依序嘗試多個選擇器 |
| 購物車成功偵測 | `nodriver_cityline_check_shopping_basket()` | 音效、Discord 與 Telegram 通知各一次 |
| 多分頁 | `nodriver_cityline_close_second_tab()` | 改用新分頁、關閉原分頁 |
| Turnstile | `handle_cloudflare_challenge()` | 在 `src/nodriver_common.py` |

---

## 故障排除

### 購票按鈕一直無法點擊

**症狀**：停在活動頁面，購票按鈕一直沒有被點選，主控台印出可能原因
**原因**：`nodriver_cityline_press_buy_button()` 等的是按鈕「出現」，產生按鈕的頁面腳本被擋掉或尚未載入完成時就等不到
**解法**：
1. 檢查瀏覽器是否裝了廣告封鎖程式，把頁面腳本擋掉
2. 檢查開發人員工具是否設了請求封鎖規則
3. 確認頁面是否尚未載入完成
4. 啟用「輸出除錯訊息」檢視等待狀態（記錄標籤 `[CITYLINE]`）

### 登入後沒有轉跳到活動頁面

**症狀**：登入完成後沒有前往活動頁面
**原因**：「網址」設成 Cityline 首頁，登入後不會轉往活動頁面
**解法**：
1. 「網址」設為活動頁面，不要設成 Cityline 首頁
2. 確認驗證碼已輸入、頁面已離開登入頁
3. 從首頁轉往「網址」有間隔限制，稍待「自動刷新頁面間隔(秒)」的時間

### 區域一直沒有被選到

**症狀**：停在 performance 頁，區域沒有被選取
**原因**：關鍵字沒有比對到，或區域已售完、被排除
**解法**：
1. 啟用「輸出除錯訊息」，檢視 `[CITYLINE AREA]` 記錄的售完、排除、可選數量
2. 關鍵字要比對得到「區域名稱」或「票價」，其他文字不在比對範圍內
3. 需要在沒有符合時改選其他區域，請開啟「區域自動遞補」

### 卡在登入頁或登入彈窗

**症狀**：停在登入頁或 eventDetail 頁的登入彈窗，登入按鈕一直沒有被按下
**原因**：通常是 Turnstile 沒有自動通過
**解法**：
1. 手動完成 Turnstile，按鈕變成可按之後程式會接手
2. 登入頁還需要到信箱收驗證碼並手動輸入
3. 啟用「輸出除錯訊息」檢視 `[CITYLINE LOGIN]`、`[CITYLINE LOGIN MODAL]` 記錄

### 停在 performance 頁沒有往下走

**症狀**：停在 performance 頁，下一步按鈕沒有被按下
**原因**：`nodriver_cityline_performance()` 前一步成功才做下一步，日期、區域、票數有一步沒有成功
**解法**：
1. 檢查頁面上是否有日期按鈕、日期關鍵字是否比對得到（`[CITYLINE DATE]` 記錄）
2. 檢查票數下拉選單是否有等於「張數」的選項
3. 檢查區域是否有選到（見「區域一直沒有被選到」）

---

## 相關文件

- [機制 02：身份認證 (Stage 2)](../../03-mechanisms/02-authentication.md) — 各平台登入方式
- [機制 04：日期選擇 (Stage 4)](../../03-mechanisms/04-date-selection.md) — 日期選擇邏輯
- [機制 05：區域選擇 (Stage 5)](../../03-mechanisms/05-area-selection.md) — 區域選擇邏輯
- [機制 15：Cloudflare Turnstile 偵測與處理](../../03-mechanisms/15-cloudflare-turnstile.md) — Turnstile 處理
- [函式結構分析與平台索引](../../02-development/structure.md) — Cityline 函式索引
- [搶票自動化標準功能定義](../../02-development/ticket_automation_standard.md) — 完整流程規範
