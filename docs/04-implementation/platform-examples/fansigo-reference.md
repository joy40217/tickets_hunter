# 平台實作參考：FANSI GO

**文件說明**：FANSI GO 平台的實作參考，涵蓋 Next.js SPA 架構、兩種登入方式（Cookie 與帳號密碼）、以 `tab.evaluate()` 操作 DOM 等技術重點。
**最後更新**：2026-11-13

> **閱讀方式**：本文件只說明流程、設計原因與容易踩到的陷阱，並指出負責的函式。
> 實際的選擇器、等待時間與判斷條件以 `src/platforms/fansigo.py` 內對應函式為準，本文件不複製程式碼，避免兩邊不一致。

---

## 平台概述

**平台名稱**：FANSI GO
**網站**：`go.fansi.me`
**市場地位**：台灣新興票務平台
**主要業務**：演唱會、音樂活動
**完成度**：58% ✅ (7/12 Stages)
**難度級別**：⭐⭐ (中等)

---

## 平台特性

### 核心特點
✅ **優勢**：
- Next.js SPA 架構，結構相對現代化
- 購票流程簡潔（活動頁 → 場次頁 → 結帳）
- 流程中沒有驗證碼步驟（程式也沒有對應處理）
- 登入可用 Cookie（FansiAuthInfo）注入，也可用帳號密碼

⚠️ **挑戰**：
- 活動頁與場次頁是 Next.js SPA，清單資料改用 `tab.evaluate()`（直接執行 JavaScript）讀取
- 點選連結時 Next.js 可能開啟新分頁
- 帳號密碼登入會離開 `go.fansi.me`，轉到 AWS Cognito 的登入頁
- 表單填寫、條款同意、錯誤處理等階段尚未實作

### 特殊機制

1. **tab.evaluate() 為主要 DOM 操作方式**
   - 場次清單、票種清單、票數、結帳按鈕都用 `tab.evaluate()` 執行 JavaScript
   - 這是 FANSI GO 與其他平台最大的技術差異

2. **直接導航取代點選**
   - 使用 `tab.get()` 直接導航至場次頁網址
   - 避免 Next.js 路由攔截導致開啟新分頁的問題

3. **URL 正規表示式路由**
   - 使用 `FANSIGO_URL_PATTERNS` 字典定義 URL 模式
   - 透過 `get_fansigo_page_type()` 輔助函式判斷頁面型別

4. **兩種登入方式**
   - Cookie：以 CDP 寫入 `FansiAuthInfo`
   - 帳號密碼：經由 AWS Cognito 的登入頁，網域定義在 `FANSIGO_COGNITO_DOMAIN`

---

## 核心函式索引

所有函式都在 `src/platforms/fansigo.py`；找函式請直接搜尋名稱。

| 階段 | 函式名稱 | 說明 |
|------|---------|------|
| Main | `nodriver_fansigo_main()` | 主控制流程（頁面型別路由）|
| Stage 2 | `nodriver_fansigo_inject_cookie()` | Cookie 注入（FansiAuthInfo）|
| Stage 2 | `fansigo_normalize_cookie_value()` | 把使用者貼上的 Cookie 整理成網站使用的格式 |
| Stage 2 | `nodriver_fansigo_signin()` | 帳號密碼登入（FANSI GO 登入頁與 Cognito 登入頁共用）|
| Stage 4 | `nodriver_fansigo_date_auto_select()` | 場次/日期自動選擇 |
| Stage 4 | `nodriver_fansigo_get_shows()` | 取得活動頁上的所有場次 |
| Stage 4 | `nodriver_fansigo_click_show()` | 導航至場次頁面 |
| Stage 5 | `nodriver_fansigo_area_auto_select()` | 票種自動選擇 |
| Stage 5 | `nodriver_fansigo_get_sections()` | 取得場次頁上的所有票種與狀態 |
| Stage 6 | `nodriver_fansigo_assign_ticket_number()` | 票數設定 |
| Stage 10 | `nodriver_fansigo_click_checkout()` | 點選結帳按鈕 |
| Util | `fansigo_match_by_keyword()` | 場次與票種共用的關鍵字比對 |
| Util | `get_fansigo_page_type()` | URL 頁面型別判斷 |
| Util | `is_fansigo_url()` | 是否為 FANSI GO URL |

常數：`FANSIGO_URL_PATTERNS`（URL 正規表示式模式）、`FANSIGO_COGNITO_DOMAIN`（Cognito 登入頁網域）。

共用函式（不在 `fansigo.py`）：

| 函式名稱 | 位置 | 說明 |
|---------|------|------|
| `is_text_match_keyword()` | `src/util.py` | 關鍵字比對（分隔代表任一相符，空格代表全部相符）|
| `reset_row_text_if_match_keyword_exclude()` | `src/util.py` | 排除關鍵字比對 |
| `get_target_item_from_matched_list()` | `src/util.py` | 依排序方式從清單取出一項 |
| `check_and_handle_pause()` | `src/nodriver_common.py` | 暫停檢查 |
| `play_sound_while_ordering()` | `src/nodriver_common.py` | 播放音效 |

---

## 12 階段實作摘要

| 階段 | 名稱 | 狀態 | 說明 |
|------|------|------|------|
| 1 | 環境初始化 | ✅ 完成 | 由 `cli()` / 主程式進入點處理 |
| 2 | 身份驗證 | ✅ 完成 | FansiAuthInfo Cookie 注入，或帳號密碼登入（Cognito）|
| 3 | 頁面監控 | ✅ 完成 | URL 正規表示式路由 + 頁面型別偵測 |
| 4 | 日期選擇 | ✅ 完成 | 場次列表取得 + 關鍵字比對 + 直接導航 |
| 5 | 區域選擇 | ✅ 完成 | 票種列表取得 + 排除關鍵字 + 關鍵字比對 |
| 6 | 票數設定 | ✅ 完成 | 以 `tab.evaluate()` 逐次點選加號 |
| 7 | CAPTCHA | ⬜ 不適用 | 程式沒有驗證碼處理 |
| 8 | 表單填寫 | ❌ 未實作 | 待補充 |
| 9 | 條款同意 | ❌ 未實作 | 待補充 |
| 10 | 訂單送出 | ✅ 完成 | 點選結帳按鈕 |
| 11 | 排隊/付款 | ❌ 未實作 | 到達結帳頁後停止自動化，只播放一次音效 |
| 12 | 錯誤處理 | ❌ 未實作 | 待補充 |

**完成度**：7/12 階段

---

## URL 路由表

`get_fansigo_page_type()` 以 `FANSIGO_URL_PATTERNS` 比對網址，`nodriver_fansigo_main()` 再依頁面型別處理。

| 頁面型別 | URL 模式 | 處理方式 |
|---------|---------|---------|
| `login` | `go.fansi.me/login` | 有填帳號密碼時 `nodriver_fansigo_signin()`，否則 `nodriver_fansigo_inject_cookie()` 後重新整理 |
| `checkout` | `go.fansi.me/tickets/payment/checkout/` | 停止自動化，播放一次音效 |
| `order_result` | `go.fansi.me/tickets/payment/orderresult/` | 停止自動化，播放一次音效 |
| `event` | `go.fansi.me/events/{數字}` | `nodriver_fansigo_date_auto_select()` |
| `show` | `go.fansi.me/tickets/show/{數字}` | `nodriver_fansigo_area_auto_select()` → `nodriver_fansigo_assign_ticket_number()` → `nodriver_fansigo_click_checkout()` |
| `unknown` | 其他 `go.fansi.me` 網址 | 無動作（仍會嘗試注入 Cookie）|
| （不經過 `nodriver_fansigo_main()`）| Cognito 登入頁網域 | 主迴圈（`src/nodriver_tixcraft.py`）直接呼叫 `nodriver_fansigo_signin()` |

判斷順序為 `login`、`checkout`、`order_result`、`event`、`show`。

---

## 狀態字典（`_state`）

購票流程的狀態放在模組層級的 `_state` 字典（不是全域的 `fansigo_dict`，該名稱已不存在），第一次進入 `nodriver_fansigo_main()` 時初始化：

| 欄位 | 型別 | 說明 |
|------|------|------|
| `is_cookie_injected` | bool | Cookie 是否已注入 |
| `is_signin_submitted` | bool | 是否已在登入頁執行過帳號密碼登入 |
| `played_sound_ticket` | bool | 到達結帳頁的音效是否已播放 |
| `last_page_type` | str | 上次頁面型別（頁面型別變更時才輸出記錄）|
| `qty_set_url` | str | 已設定票數的場次頁網址（避免重複加票數）|

---

## 特殊設計 1: 登入（Cookie 與帳號密碼）

### 流程

**方式一：帳號密碼**（設定介面「FANSI GO」列的 Email 與密碼，兩個都有填才會啟用）

1. 進入 `go.fansi.me/login` 時，`nodriver_fansigo_main()` 呼叫 `nodriver_fansigo_signin()`，點選文字含「其他方式」的按鈕，頁面轉往 Cognito 登入頁
2. Cognito 登入頁不在 `go.fansi.me` 網域內，由主迴圈直接呼叫 `nodriver_fansigo_signin()`，填入 Email 與密碼後送出
3. 送出後由網站導回 `go.fansi.me`

**方式二：Cookie**（設定介面「FANSI GO cookie (FansiAuthInfo)」）

1. 在登入頁以外的 FANSI GO 頁面，`nodriver_fansigo_main()` 發現尚未注入時呼叫 `nodriver_fansigo_inject_cookie()`
2. `fansigo_normalize_cookie_value()` 先整理格式，再以 CDP 寫入 `FansiAuthInfo`
3. 注入成功後重新整理頁面一次，讓網站讀到登入狀態
4. 在登入頁且沒有填帳號密碼時，同樣注入後重新整理

### 注意事項

- **兩種都有填時，先生效的是 Cookie。** 登入頁以外的頁面一律先嘗試注入 Cookie；到了登入頁才是帳號密碼優先（有填帳號密碼就不走 Cookie）。
- **Cookie 可以貼四種寫法。** URL 編碼過的 JSON、未編碼的 JSON、單獨一段 JWT、或是前面帶著 `FansiAuthInfo=` 的整段字串，`fansigo_normalize_cookie_value()` 都會整理成網站使用的格式。以 `{` 開頭卻不是合法 JSON 時不會注入。
- **Cognito 登入頁以「兩個欄位都已有值」當作已處理。** 已有值時不再填寫也不再送出；除此之外沒有重試上限，帳號或密碼錯誤而被退回登入頁時，會再次填入並送出。
- **登入頁上的防重入旗標擋不住重複執行。** `nodriver_fansigo_main()` 每次進入登入頁分支都會先把 `is_cookie_injected` 與 `is_signin_submitted` 重設（用意是 Cookie 失效或被 Cognito 導回時可以重試），因此只要還停在登入頁，每一輪都會再點一次「其他方式」，或再注入一次 Cookie 並重新整理。Cookie 已失效時頁面會反覆重新整理，需要暫停後手動登入或更新 Cookie。修改這段時請補上重試上限。
- **沒有填任何憑證時不動作**，等待使用者手動登入。
- **記錄只輸出 Cookie 的格式種類**，不輸出 Cookie 內容與密碼，修改時請維持。

---

## 特殊設計 2: 以 tab.evaluate() 讀取清單、以 tab.get() 換頁

### 流程

以活動頁的場次清單為例（票種清單 `nodriver_fansigo_get_sections()` 做法相同）：

1. `nodriver_fansigo_get_shows()` 先以 `tab.find()` 等待頁面上出現場次區塊的提示文字（最多 5 秒），確認 SPA 的內容已經載入
2. 用一次 `tab.evaluate()` 取回所有場次連結的網址與文字
3. 在 Python 端用正規表示式從文字拆出場次名稱、日期時間與場地
4. 選定場次後，`nodriver_fansigo_click_show()` 以 `tab.get()` 直接前往該場次的網址

### 注意事項

- **不用 `tab.query_selector_all()`。** `nodriver_fansigo_get_shows()` 的說明寫明：在 Next.js SPA 頁面上它取不到元素，直接執行 JavaScript 才穩定。Cognito 登入頁不是 SPA，`nodriver_fansigo_signin()` 在那裡才使用 `tab.query_selector()`。
- **不模擬點選場次連結。** `nodriver_fansigo_click_show()` 的說明寫明：點選連結時 Next.js 可能開新分頁，所以改用直接導航。
- **等不到提示文字時回傳空清單。** 這一輪不做任何事，下一輪主迴圈再試；程式不會因此重新整理頁面。
- **回傳值包成物件再經 `parse_nodriver_result()` 是既有遺留。** zendriver 的 `tab.evaluate()` 已直接回傳實際值，新程式不需要仿效。

---

## 特殊設計 3: 場次選擇規則

### 流程

負責函式：`nodriver_fansigo_date_auto_select()`

1. 以 `nodriver_fansigo_get_shows()` 取得場次清單；清單是空的就返回，下一輪再試
2. **只有一個場次**：直接進入
3. **多個場次且有填「日期關鍵字」**：`fansigo_match_by_keyword()` 找出相符的場次並進入
4. **多個場次、沒填關鍵字**：依「日期排序方式」挑一個
5. **有填關鍵字但沒有相符**：「日期自動遞補」開啟時依排序方式挑一個，關閉時不動作

### 注意事項

- **只有一個場次時不看關鍵字。** 即使「日期關鍵字」與該場次不相符也會直接進入。
- **多組關鍵字沒有先後順序。** `fansigo_match_by_keyword()` 依頁面順序逐一檢查，回傳第一個符合任一組關鍵字的項目，而不是「優先第一組、其次第二組」。票種選擇用的是同一個函式，行為相同。
- **場次不檢查是否售完，也不套用「排除關鍵字」。** 排除關鍵字只用在票種。
- **設定檔的 `date_auto_select.enable` 關閉時**，活動頁不做任何動作，由使用者自己點進場次。

---

## 特殊設計 4: 票種、票數與結帳

### 流程

`nodriver_fansigo_main()` 的場次頁分支：

1. **選票種**：`nodriver_fansigo_area_auto_select()` 以 `nodriver_fansigo_get_sections()` 取得票種與狀態，只留下可購買的，套用「排除關鍵字」後依「區域關鍵字」比對，點選該票種並回傳它的位置（沒選到回傳 -1）
2. **設票數**：`nodriver_fansigo_assign_ticket_number()` 對該票種的加號按鈕點選「張數」次
3. **記下網址**：票數設定成功後把目前網址存入 `_state` 的 `qty_set_url`
4. **結帳**：`nodriver_fansigo_click_checkout()` 點選結帳按鈕
5. **之後每一輪**：網址與 `qty_set_url` 相同時只再點結帳按鈕，不重新選票種與設票數

### 注意事項

- **加號要一次點一下，中間要等待。** React 18 會把同一次執行內的多次狀態更新合併，在同一段 JavaScript 內連點 N 次只會算成一次，所以每次點選都是獨立的 `tab.evaluate()`，中間間隔一小段時間。
- **票數函式不讀目前的數量。** 它固定點「張數」次，重複呼叫就會越加越多；`qty_set_url` 就是為了擋住主迴圈的重複呼叫。回到活動頁時這個記錄會被清除。
- **結帳按鈕沒有點選次數上限。** 設好票數後，只要還停在同一個場次頁，每一輪都會再點一次。
- **沒有可購買的票種時不會重新整理頁面。** 所有票種都是尚未開賣、已售完或無法購買時，`nodriver_fansigo_area_auto_select()` 回傳 -1，這一輪結束，下一輪重新讀取。
- **票種的關鍵字規則與場次相同。** 有填「區域關鍵字」但沒有相符時，「區域自動遞補」開啟才依「區域排序方式」挑一個；沒填關鍵字則直接依排序方式挑。
- **排除關鍵字只比對票種名稱**，不比對價格等其他文字。
- **設定檔的 `area_auto_select.enable` 關閉時**不會點選票種，票數直接設在頁面上的第一個票種。
- **到達結帳頁或訂單結果頁就停手。** 「訂購時播放音效」開啟時播放一次音效，之後不做任何操作；這個平台目前不會送出 Discord 或 Telegram 通知，付款由使用者手動完成。

---

## 設定範例

帳號密碼與 Cookie 在設定介面的帳號區塊填寫，存放於 `accounts.*`。以下是使用帳號密碼的範例；改用 Cookie 時把 `fansigo_account`、`fansigo_password` 留空，將 Cookie 填入 `fansigo_cookie`。

```json
{
  "homepage": "https://go.fansi.me/events/12345",
  "ticket_number": 2,
  "date_auto_select": {
    "enable": true,
    "date_keyword": "",
    "mode": "from top to bottom"
  },
  "area_auto_select": {
    "enable": true,
    "area_keyword": "",
    "mode": "from top to bottom"
  },
  "date_auto_fallback": false,
  "area_auto_fallback": false,
  "accounts": {
    "fansigo_account": "your_email",
    "fansigo_password": "your_password",
    "fansigo_cookie": ""
  },
  "advanced": {
    "verbose": true
  }
}
```

| 設定介面名稱 | 設定鍵 |
|-------------|--------|
| 網址 | `homepage` |
| 張數 | `ticket_number` |
| 日期關鍵字／日期排序方式 | `date_auto_select.date_keyword`／`date_auto_select.mode` |
| 區域關鍵字／區域排序方式 | `area_auto_select.area_keyword`／`area_auto_select.mode` |
| 日期自動遞補／區域自動遞補 | `date_auto_fallback`／`area_auto_fallback` |
| 排除關鍵字 | `keyword_exclude` |
| FANSI GO（Email、密碼）| `accounts.fansigo_account`、`accounts.fansigo_password` |
| FANSI GO cookie (FansiAuthInfo) | `accounts.fansigo_cookie` |
| 訂購時播放音效 | `advanced.play_sound.order` |

---

## 常見問題與解決方案

### Q1: 活動頁或場次頁沒有反應？

**A**: 頁面內容可能還沒載入完成，或頁面上的提示文字已經改版。

**解決方案**：
1. 開啟「輸出除錯訊息」，檢視 `[FANSIGO]` 的記錄是否停在等待頁面內容載入
2. 對照 `nodriver_fansigo_get_shows()`、`nodriver_fansigo_get_sections()` 內等待的文字是否仍出現在頁面上

### Q2: 登入頁一直重新整理，或一直被導回登入頁？

**A**: Cookie 可能已失效，或帳號密碼不正確。

**解決方案**：
1. 先暫停程式
2. 重新取得 `FansiAuthInfo` 並更新「FANSI GO cookie (FansiAuthInfo)」，或確認「FANSI GO」列的 Email 與密碼
3. 也可以直接在瀏覽器手動登入後再繼續

### Q3: 選到的不是第一組關鍵字的場次或票種？

**A**: 這個平台的多組關鍵字沒有先後順序，選到的是頁面上第一個符合任一組的項目。需要指定某一項時只填一組關鍵字。

### Q4: 到結帳頁之後沒有繼續？

**A**: Stage 8（表單填寫）、Stage 9（條款同意）、Stage 11（排隊/付款）、Stage 12（錯誤處理）尚未實作。到達結帳頁後自動化就會停止，需手動完成後續步驟。

---

## 功能與負責函式對照

選擇器會隨網站改版變動，這裡只列出「哪個功能由哪個函式負責」，選擇器請直接看函式內容。

| 功能 | 負責函式 | 備註 |
|------|---------|------|
| 頁面型別判斷 | `get_fansigo_page_type()` | 模式定義在 `FANSIGO_URL_PATTERNS` |
| Cookie 格式整理 | `fansigo_normalize_cookie_value()` | |
| Cookie 寫入 | `nodriver_fansigo_inject_cookie()` | 以 CDP 寫入，不經過 JavaScript |
| 登入頁的「其他方式」按鈕 | `nodriver_fansigo_signin()` | 以按鈕文字尋找 |
| Cognito 登入表單 | `nodriver_fansigo_signin()` | 由主迴圈直接呼叫 |
| 場次清單 | `nodriver_fansigo_get_shows()` | |
| 進入場次 | `nodriver_fansigo_click_show()` | 直接導航，不點連結 |
| 票種清單與狀態 | `nodriver_fansigo_get_sections()` | 狀態由票種文字與是否有按鈕判斷 |
| 票種點選 | `nodriver_fansigo_area_auto_select()` | |
| 票數加號 | `nodriver_fansigo_assign_ticket_number()` | 一次點一下 |
| 結帳按鈕 | `nodriver_fansigo_click_checkout()` | 以按鈕文字（中英文數種寫法）尋找 |

---

## 相關文件

- 📋 [12-Stage 標準](../../02-development/ticket_automation_standard.md) - 完整流程規範
- 🏗️ [程式碼結構分析](../../02-development/structure.md) - FANSI GO 函式索引
- 📖 [zendriver API 指南](../../06-api-reference/zendriver_api_guide.md) - tab.evaluate() 用法

---

## 版本歷史

| 版本 | 日期 | 變更內容 |
|------|------|---------|
| v1.0 | 2026-03 | 初版：FANSI GO 完整實作參考文件 |
| **v1.1** | **2026-11** | **文件改為指向函式：移除行號；補上帳號密碼登入（Cognito）與登入頁路由；狀態字典改為模組層級 `_state`；場次、票種、票數與結帳的說明對齊現行程式；設定範例補上帳號欄位** |
