# 平台實作參考：FamiTicket

**文件說明**：FamiTicket (全家網票務) 平台的實作參考，涵蓋登入流程、銷售頁的頁面分派、日期／區域選擇、驗證問題處理等技術重點。
**最後更新**：2026-11-13

> **閱讀方式**：本文件只說明流程、設計原因與容易踩到的陷阱，並指出負責的函式。
> 實際的選擇器、等待時間與判斷條件以 `src/platforms/famiticket.py` 內對應函式為準，本文件不複製程式碼，避免兩邊不一致。

---

## 平台概述

**平台名稱**：FamiTicket (全家網票務)
**網站**：`www.famiticket.com.tw`
**市場地位**：台灣便利商店票務系統
**主要業務**：演唱會、展覽、交通票券
**完成度**：80% ✅
**難度級別**：⭐⭐ (中等)

---

## 平台特性

### 核心特點
✅ **優勢**：
- 標準 Web 架構，DOM 結構清晰
- 登入流程相對簡單
- 支援自動日期/區域選擇
- URL 路由清晰

⚠️ **挑戰**：
- 問答式驗證（類似 KKTIX）
- 登入狀態維護
- 銷售頁的網址不變，日期、區域、票數、購物車四種畫面要靠頁面內容分辨

### 特殊機制

1. **URL 路由分派**
   - `/Home/User/SignIn` - 登入頁面
   - `/Home/Activity/Info/{id}` - 活動資訊頁面
   - `/Sales/Home/Index/{id}` - 銷售頁（日期、區域、票數、購物車共用同一個網址）
   - `/Payment/` - 結帳頁面

2. **問答式驗證**
   - 偵測到驗證問題的輸入框時，從「使用者自定字典」取答案填入
   - 以失敗清單（`fail_list`）避免重複送出已經答錯的答案
   - 「自動猜測驗證問題」在這個平台尚未實作

3. **活動頁面處理**
   - 每次進入活動資訊頁都會記下網址，日期清單是空的時候用它回到活動頁重新進場
   - 登入後落在首頁時，轉往設定的「網址」

---

## 核心函式索引

所有函式都在 `src/platforms/famiticket.py`；找函式請直接搜尋名稱。

| 階段 | 函式名稱 | 說明 |
|------|---------|------|
| Main | `nodriver_famiticket_main()` | 主控制流程（URL 路由）|
| Stage 2 | `nodriver_fami_login()` | 帳號登入 |
| Stage 3 | `nodriver_fami_activity()` | 活動資訊頁，按下購買按鈕 |
| Stage 3 | `nodriver_fami_home_auto_select()` | 銷售頁進入點：依頁面內容分派到購物車、票數、區域或日期其中一種處理 |
| Stage 4 | `nodriver_fami_date_auto_select()` | 日期自動選擇 |
| Stage 5 | `nodriver_fami_date_to_area()` | 把「區域關鍵字」拆成數組，依序交給區域選擇（名稱有 date，但不處理日期）|
| Stage 5 | `nodriver_fami_area_auto_select()` | 以單一組關鍵字選擇區域 |
| Stage 6 | `nodriver_fami_ticket_select()` | 票數頁：選張數、勾選注意事項、按下送出 |
| Stage 7 | `nodriver_fami_verify()` | 問答式驗證處理 |

共用函式（不在 `famiticket.py`）：

| 函式名稱 | 位置 | 說明 |
|---------|------|------|
| `get_answer_list_from_user_guess_string()` | `src/util.py` | 讀取「使用者自定字典」與線上答案檔，回傳答案清單 |
| `get_target_item_from_matched_list()` | `src/util.py` | 依排序方式從相符清單取出一項 |
| `wait_before_reload()` | `src/nodriver_common.py` | 重新進場前的等待，每隔一小段時間檢查暫停與停止 |
| `nodriver_goto_homepage()` | `src/nodriver_tixcraft.py` | 啟動時開啟網址；有填 FamiTicket 帳號時改開登入頁 |
| `is_ticket_com_tw_url()` | `src/nodriver_tixcraft.py` | 主迴圈分辨年代售票與 FamiTicket 用（見下方注意事項）|

---

## URL 路由表

路由全部寫在 `nodriver_famiticket_main()`，依網址內容由上往下判斷，只會進入第一個符合的分支。

| URL 模式 | 頁面型別 | 處理方式 |
|---------|---------|---------|
| `/Payment/` | 結帳頁面 | 只輸出一次提示訊息，付款由使用者手動完成 |
| `/Home/User/SignIn`（不含 `/SignInCheck`）| 登入頁面 | 帳號至少 4 個字元時呼叫 `nodriver_fami_login()` |
| `/Home/Activity/Info/` | 活動資訊 | 記下網址，依序呼叫 `nodriver_fami_activity()`、`nodriver_fami_verify()` |
| `/Sales/Home/Index/` | 銷售頁 | `nodriver_fami_home_auto_select()` |
| 網址以 `/Home` 或 `/Home/` 結尾 | 首頁 | 設定的「網址」是活動資訊頁時轉過去 |
| 其他 | 未知 | 不動作，並清空驗證問題的失敗清單 |

### 注意事項

- **`famiticket.com.tw` 的結尾剛好是 `ticket.com.tw`（年代售票的網域）。** 主迴圈若只用「網址包含 `ticket.com.tw`」判斷，FamiTicket 的每一頁都會同時被送進寬宏／年代的處理函式。現在由 `is_ticket_com_tw_url()` 排除 FamiTicket，新增網域判斷時不要改回單純的字串包含。
- **整個銷售頁受日期自動選擇的開關控制。** 設定檔的 `date_auto_select.enable` 關閉時，`nodriver_famiticket_main()` 不會呼叫 `nodriver_fami_home_auto_select()`，連區域、票數、購物車都不會處理。
- **狀態放在模組層級的 `_state`**（失敗清單、最後的活動頁網址、結帳提示是否已輸出），第一次進入 `nodriver_famiticket_main()` 時初始化。

---

## 特殊設計 1: 登入流程

### 流程

1. **開啟登入頁**：設定的「網址」是 FamiTicket 且有填帳號時，`nodriver_goto_homepage()` 啟動時直接開登入頁，而不是活動頁
2. **填入帳密**：`nodriver_fami_login()` 讀取 `accounts.fami_account` 與 `accounts.fami_password`（設定介面「FamiTicket」列的帳號、密碼），欄位是空的才填
3. **按下登入**：按下登入按鈕
4. **等待轉跳**：最多等 10 秒，網址有變就視為登入成功
5. **回到活動頁**：登入後若落在首頁，`nodriver_famiticket_main()` 的首頁分支把頁面轉往設定的「網址」

### 注意事項

- **欄位已有內容時不會覆寫。** 帳號欄已有不同的值時只記錄一行訊息，密碼欄已有內容時直接略過，接著照樣按下登入。瀏覽器自動填入了別的帳號時，送出的會是那個帳號。
- **成功與否只看網址有沒有變。** 帳密錯誤而停在原頁時，函式回傳失敗，但沒有重試上限：只要還在登入頁，主迴圈下一輪會再呼叫一次。
- **帳號長度的門檻有兩個。** 啟動時只要帳號不是空的就會開登入頁，但填寫要求至少 4 個字元；帳號只有 1 到 3 個字元時會停在登入頁不動作。
- **記錄不輸出帳密本身。** 只輸出帳號前三個字元與密碼長度，修改時請維持這個做法。
- **回到活動頁靠的是設定的「網址」。** 首頁分支只在「網址」含 `/Home/Activity/Info/` 時轉跳，「網址」填的是其他頁面時登入後不會自動前往。

---

## 特殊設計 2: 問答式驗證

### 挑戰

FamiTicket 部分活動使用問答式驗證（類似 KKTIX），需要回答活動相關問題。

### 流程

負責函式：`nodriver_fami_verify()`，由 `nodriver_famiticket_main()` 在活動資訊頁、按完購買按鈕後呼叫。

1. **偵測**：頁面上沒有驗證問題的輸入框時直接視為通過
2. **取答案**：`util.get_answer_list_from_user_guess_string()` 讀取「使用者自定字典」（`advanced.user_guess_string`），加上線上答案檔（檔名為 `CONST_MAXBOT_ANSWER_ONLINE_FILE`）的內容
3. **挑答案**：取清單中第一個不在失敗清單裡的答案；沒有可用答案就不動作
4. **填入並送出**：寫入輸入框、觸發輸入與 Enter 事件，並送出輸入框所在的表單
5. **判斷結果**：等 0.5 秒後輸入框還在就把這個答案加入失敗清單，輸入框消失則視為通過

### 注意事項

- **答案一定要透過共用函式取得。** 設定頁把字典存成 JSON 字串格式（`"答案A","答案B"`），直接用逗號切會把引號留在答案裡。舊版讀的是一個沒有在設定綱要宣告的鍵，而且用逗號切字串，使用者填在「使用者自定字典」的答案完全沒有作用；現行程式已改用共用函式。
- **「自動猜測驗證問題」尚未實作。** 開啟後若字典是空的，函式只記錄一行「尚未實作」的訊息，不會從問題文字推測答案。這個平台一定要自己填字典。
- **函式不讀取問題文字。** 它只看輸入框在不在，所以字典裡的答案是依序嘗試，不會依問題內容挑選。
- **失敗清單跨輪保留。** 清單存在 `_state` 內，只有在主流程遇到不認得的網址時才清空；每個答案只會送出一次，字典用完就停手，等使用者手動作答。
- **判斷依據只有「0.5 秒後輸入框是否還在」。** 修改等待時間或送出方式時要留意：正確答案送出後頁面若來不及切換，會被誤記成失敗。

---

## 特殊設計 3: 銷售頁的頁面分派

### 挑戰

日期、區域、票數、購物車四種畫面共用 `/Sales/Home/Index/` 這個網址，無法靠 URL 區分。

### 流程

負責函式：`nodriver_fami_home_auto_select()`。**每一輪只處理一種畫面**，處理完就返回，下一輪主迴圈再重新判斷。判斷順序如下：

1. **購物車**：按下前往下一步的按鈕（按鈕停用時不點）
2. **票數頁**：`nodriver_fami_ticket_select()` 選張數、勾選所有注意事項、按下送出，再等頁面前往訂單頁
3. **區域頁**：`nodriver_fami_date_to_area()` 把「區域關鍵字」拆成數組，依序呼叫 `nodriver_fami_area_auto_select()`，選到就停
4. **日期頁**（以上都不是時）：`nodriver_fami_date_auto_select()` 找出有「立即購買」按鈕的場次，依「日期關鍵字」與「日期排序方式」點選

### 注意事項

- **不是「日期、區域、票數一口氣做完」。** 舊文件把三個步驟寫成同一次呼叫內依序執行，實際上是靠主迴圈反覆進入、每次依畫面內容做一件事。新增步驟時要加在分派判斷裡，而不是接在某個步驟後面。
- **判斷順序有意義。** 先檢查購物車與票數頁，最後才落到日期頁；調換順序會讓後面的畫面被前面的條件攔走。
- **日期清單是空的時候會再判斷一次畫面。** `nodriver_fami_date_auto_select()` 找不到任何可購買的場次時，若頁面其實是票數頁或購物車就轉交處理；都不是才視為尚未開賣，等待「自動刷新頁面間隔(秒)」後回到先前記下的活動資訊頁重新進場（受設定檔的 `tixcraft.auto_reload_coming_soon_page` 控制，預設開啟，設定介面沒有對應欄位）。這次執行沒有經過活動資訊頁、沒有記下網址時，則不會轉跳。
- **區域沒選到時只等待、不重新整理。** `nodriver_fami_home_auto_select()` 在區域頁選不到時等待「自動刷新頁面間隔(秒)」後返回，下一輪重新讀取同一頁。
- **「區域自動遞補」開啟時，第一組關鍵字沒相符就直接遞補。** `nodriver_fami_area_auto_select()` 每次只拿到一組關鍵字，沒相符且遞補開啟時立刻從全部可選區域挑一個，後面幾組關鍵字不會被嘗試。
- **日期與區域的關鍵字規則不同。** 區域關鍵字一組之內以空格分隔代表「全部都要包含」；日期關鍵字只做單純的「包含」比對，空格不會被拆開。
- **這個平台不套用「排除關鍵字」。** 區域頁只略過標示售完或已停用的項目。
- **張數選不到時會改選別的數量。** 票數頁的下拉選單沒有與「張數」相同的選項時，`nodriver_fami_ticket_select()` 會改選清單中最後一個有值的選項，實際購買張數可能與設定不同。
- **`wait_before_reload()` 被暫停或停止打斷時會提早返回**，但這個模組的呼叫端目前沒有檢查它的回傳值，打斷後仍會接著執行後面的動作。

---

## 設定範例

帳號密碼在設定介面的帳號區塊填寫，存放於 `accounts.*`。關鍵字與字典在設定檔內是帶引號的 JSON 字串格式，透過設定介面填寫時會自動轉換（介面上以分號分隔）。

```json
{
  "homepage": "https://www.famiticket.com.tw/Home/Activity/Info/xxx",
  "ticket_number": 2,
  "date_auto_select": {
    "enable": true,
    "date_keyword": "\"12/25\"",
    "mode": "from top to bottom"
  },
  "area_auto_select": {
    "enable": true,
    "area_keyword": "\"一般區\",\"VIP區\"",
    "mode": "from top to bottom"
  },
  "date_auto_fallback": false,
  "area_auto_fallback": false,
  "accounts": {
    "fami_account": "your_account",
    "fami_password": "your_password"
  },
  "advanced": {
    "verbose": true,
    "user_guess_string": "\"答案A\",\"答案B\"",
    "auto_reload_page_interval": 5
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
| FamiTicket（帳號、密碼）| `accounts.fami_account`、`accounts.fami_password` |
| 使用者自定字典 | `advanced.user_guess_string` |
| 自動刷新頁面間隔(秒) | `advanced.auto_reload_page_interval` |
| 輸出除錯訊息 | `advanced.verbose` |

---

## 常見問題與解決方案

### Q1: 登入後沒有自動轉跳？

**A**: 可能是「網址」設定問題。

**檢查項目**：
1. 確認「網址」填的是活動資訊頁（含 `/Home/Activity/Info/`）
2. 確認帳號密碼正確，且帳號至少 4 個字元
3. 確認登入頁的欄位沒有被瀏覽器自動填入其他帳號

### Q2: 問答驗證一直失敗？

**A**: 需要補充答案庫。

**解決方案**：
1. 開啟「輸出除錯訊息」，檢視 `[FAMI VERIFY]` 的記錄，確認嘗試過哪些答案
2. 在「使用者自定字典」補上正確答案
3. 不要依賴「自動猜測驗證問題」，這個平台尚未實作

### Q3: 區域選擇失敗？

**A**: 關鍵字可能沒有相符的區域。

**解決方案**：
1. 開啟「輸出除錯訊息」，檢視 `[FAMI AREA]` 記錄的可選區域數量
2. 調整「區域關鍵字」，或開啟「區域自動遞補」
3. 確認頁面已完全載入

### Q4: 銷售頁完全沒有動作？

**A**: 設定檔的 `date_auto_select.enable` 被關閉時，整個銷售頁都不會自動處理，請確認它是開啟的。

---

## 功能與負責函式對照

選擇器會隨網站改版變動，這裡只列出「哪個功能由哪個函式負責」，選擇器請直接看函式內容。

| 功能 | 負責函式 | 備註 |
|------|---------|------|
| 帳號、密碼輸入與登入按鈕 | `nodriver_fami_login()` | 欄位是空的才填 |
| 活動頁購買按鈕 | `nodriver_fami_activity()` | 按鈕停用時不點，下一輪再試 |
| 驗證問題輸入框 | `nodriver_fami_verify()` | 以輸入框是否存在判斷有沒有驗證問題 |
| 銷售頁畫面判斷 | `nodriver_fami_home_auto_select()` | 順序：購物車、票數、區域、日期 |
| 日期／場次列 | `nodriver_fami_date_auto_select()` | 只取含「立即購買」按鈕的列 |
| 區域關鍵字分組 | `nodriver_fami_date_to_area()` | |
| 區域項目 | `nodriver_fami_area_auto_select()` | 略過售完與已停用的項目 |
| 張數下拉選單、注意事項勾選、送出 | `nodriver_fami_ticket_select()` | |
| 購物車的下一步按鈕 | `nodriver_fami_home_auto_select()` | 日期清單為空時 `nodriver_fami_date_auto_select()` 也會處理 |
| 結帳頁提示 | `nodriver_famiticket_main()` | 只輸出訊息，不操作頁面 |

---

## 相關文件

- 📋 [Stage 7: 驗證碼處理機制](../../03-mechanisms/07-captcha-handling.md) - 問答式驗證詳解
- 📋 [Stage 4: 日期選擇機制](../../03-mechanisms/04-date-selection.md) - 日期選擇邏輯
- 🏗️ [程式碼結構分析](../../02-development/structure.md) - FamiTicket 函式索引
- 📖 [12-Stage 標準](../../02-development/ticket_automation_standard.md) - 完整流程規範

---

## 版本歷史

| 版本 | 日期 | 變更內容 |
|------|------|---------|
| v1.0 | 2024 | 初版：基本功能支援 |
| v1.1 | 2025-08 | 登入流程最佳化 |
| v1.2 | 2025-12 | 問答驗證 + 完整文件 |
| **v1.3** | **2026-11** | **文件改為指向函式：移除程式碼片段、選擇器表與行號；設定範例改用 `accounts.*`；問答驗證（答案來源、自動猜測未實作）、銷售頁分派（每輪只處理一種畫面）、登入後轉跳的說明對齊現行程式** |
