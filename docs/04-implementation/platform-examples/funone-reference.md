# 平台實作參考：FunOne Tickets

**文件說明**：FunOne Tickets (趣活) 平台的實作參考，涵蓋 Cookie 登入、購票步驟偵測、售罄偵測與票況更新、送出後的冷卻保護、OCR 驗證碼等技術重點。
**最後更新**：2026-11-13

> **閱讀方式**：本文件只說明流程、設計原因與容易踩到的陷阱，並指出負責的函式。
> 實際的選擇器、等待時間與判斷條件以 `src/platforms/funone.py` 內對應函式為準，本文件不複製程式碼，避免兩邊不一致。

---

## 平台概述

**平台名稱**：FunOne Tickets (趣活)
**網站**：`tickets.funone.io`
**市場地位**：台灣新興票務平台
**主要業務**：演唱會、音樂活動、展覽
**完成度**：92% ✅ (11/12 Stages)
**難度級別**：⭐⭐⭐ (高)

---

## 平台特性

### 核心特點
✅ **優勢**：
- 12 階段購票流程大致完整
- Cookie 登入（`ticket_session`）
- OCR 圖形驗證碼自動辨識
- 票種頁上的票況更新按鈕，不必整頁重新整理
- 售罄偵測與自動更新票況

⚠️ **挑戰**：
- OCR 驗證碼需要辨識模型支援
- 多步驟購票流程（活動詳情 → 等待頁 → 票種與張數 → 驗證碼 → 填寫資料 → 結帳），有些步驟只能從頁面內容分辨
- 平台以 OTP 登入，程式無法代為登入，需要手動取得 `ticket_session` Cookie
- 送出訂單後頁面還在轉跳時，票種列表會短暫消失，容易被誤判成售罄

### 特殊機制

1. **Cookie 登入**
   - 使用 CDP `network.set_cookie` 寫入 `ticket_session`
   - 由主程式的 `nodriver_goto_homepage()` 在啟動時寫入，與 TixCraft、ibon 相同模式
   - 設定鍵：`accounts.funone_session_cookie`（設定介面「FunOne cookie (ticket_session)」）

2. **票況更新按鈕**
   - 票種頁提供更新票況的按鈕（程式註解說明它透過 WebSocket 更新）
   - 售罄時優先點這個按鈕，找不到才整頁重新整理

3. **售罄偵測與自動更新**
   - 偵測符合「區域關鍵字」的票種是否售罄、剩餘張數是否足夠
   - 售罄時持續更新票況，**沒有重試次數上限**，也沒有對應的設定項

4. **OCR 驗證碼**
   - 驗證碼圖片直接內嵌在頁面（base64），不需要另外下載
   - 辨識失敗時換一張圖重試，最多 5 次（寫在程式內的固定值）

5. **送出後的冷卻保護**
   - 送出訂單後的幾秒內不再處理同一頁，避免把轉跳中的頁面誤判成售罄而重新整理

---

## 核心函式索引

所有函式都在 `src/platforms/funone.py`；找函式請直接搜尋名稱。

| 階段 | 函式名稱 | 說明 |
|------|---------|------|
| Main | `nodriver_funone_main()` | 主控制流程（頁面型別路由 + 步驟分派）|
| Stage 2 | `nodriver_funone_check_login_status()` | 檢查瀏覽器內有沒有 `ticket_session` Cookie |
| Stage 2 | `nodriver_funone_verify_login()` | 登入狀態確認（狀態改變時才輸出記錄）|
| Stage 2 | `nodriver_funone_inject_cookie()` | Cookie 寫入。**目前沒有任何地方呼叫**，實際寫入由主程式負責 |
| Stage 3 | `nodriver_funone_close_popup()` | 處理彈出視窗（年齡確認按確認、關閉登入視窗、Cookie 同意框按同意）|
| Stage 3 | `nodriver_funone_detect_step()` | 偵測購票流程步驟 |
| Stage 4 | `nodriver_funone_date_auto_select()` | 場次/日期自動選擇 |
| Stage 5 | `nodriver_funone_area_auto_select()` | 區域自動選擇 |
| Stage 5 | `nodriver_funone_check_sold_out()` | 售罄偵測 |
| Stage 5 | `nodriver_funone_click_refresh_button()` | 點選票況更新按鈕 |
| Stage 6 | `nodriver_funone_assign_ticket_number()` | 找到票種列並設定張數 |
| Stage 7 | `nodriver_funone_captcha_handler()` | 驗證碼處理主函式（含重試迴圈）|
| Stage 7 | `nodriver_funone_reload_captcha()` | 換一張驗證碼圖片 |
| Stage 7 | `nodriver_funone_ocr_captcha()` | 辨識驗證碼並填入 |
| Stage 9 | `nodriver_funone_ticket_agree()` | 同意條款勾選 |
| Stage 10 | `nodriver_funone_order_submit()` | 訂單送出 |
| Stage 12 | `nodriver_funone_auto_reload()` | 活動詳情頁的錯誤頁、即將開賣自動重新整理 |
| Stage 12 | `nodriver_funone_error_handler()` | 依例外訊息分類處理。**目前沒有任何地方呼叫** |
| Util | `_is_submit_cooldown()` | 判斷送出後的冷卻是否仍在進行 |
| Util | `_is_past_ticket_selection()` | 判斷頁面是否已經過了選票階段（之後不可再送出或重新整理）|

共用函式（不在 `funone.py`）：

| 函式名稱 | 位置 | 說明 |
|---------|------|------|
| `nodriver_goto_homepage()` | `src/nodriver_tixcraft.py` | 啟動時寫入 `ticket_session` Cookie 並重新整理 |
| `wait_before_reload()` | `src/nodriver_common.py` | 更新票況前的等待，每隔一小段時間檢查暫停與停止 |
| `nodriver_current_url_safe()` | `src/nodriver_common.py` | 讀取頁面當下的網址，頁面轉跳中時回傳空字串 |
| `check_and_handle_pause()` | `src/nodriver_common.py` | 暫停檢查 |
| `play_sound_while_ordering()` | `src/nodriver_common.py` | 播放音效 |
| `send_discord_notification()`、`send_telegram_notification()` | `src/nodriver_common.py` | 訂位成功通知 |
| `get_target_index_by_mode()` | `src/util.py` | 依排序方式算出要選第幾項 |
| `reset_row_text_if_match_keyword_exclude()` | `src/util.py` | 排除關鍵字比對 |

---

## 12 階段實作摘要

| 階段 | 名稱 | 狀態 | 說明 |
|------|------|------|------|
| 1 | 環境初始化 | ✅ 完成 | 由 `cli()` / 主程式進入點處理 |
| 2 | 身份驗證 | ✅ 完成 | 主程式寫入 Cookie + 登入狀態確認 |
| 3 | 頁面監控 | ✅ 完成 | 頁面型別路由 + 步驟偵測 + 彈出視窗關閉 |
| 4 | 日期選擇 | ✅ 完成 | 場次/日期自動選擇（活動詳情頁）|
| 5 | 區域選擇 | ✅ 完成 | 區域選擇 + 售罄偵測 + 自動更新票況 |
| 6 | 票數設定 | ✅ 完成 | 票數自動設定 |
| 7 | CAPTCHA | ✅ 完成 | OCR 圖形驗證碼辨識 + 換圖重試 |
| 8 | 表單填寫 | ⚠️ 未實作 | 需手動填寫購票人資訊（填寫資料頁只會嘗試填一次驗證碼）|
| 9 | 條款同意 | ✅ 完成 | 自動勾選同意條款 |
| 10 | 訂單送出 | ✅ 完成 | 自動點選送出按鈕 |
| 11 | 排隊/付款 | ✅ 完成 | 等待頁偵測（不做任何操作，等頁面自行轉跳）；付款由使用者手動完成 |
| 12 | 錯誤處理 | ✅ 完成 | 活動詳情頁的自動重新整理；依例外分類的處理函式尚未接上 |

**完成度**：11/12 階段 = 92%

---

## URL 路由表

`nodriver_funone_main()` 依網址判斷頁面型別，由上往下取第一個符合的：

| 頁面型別 | URL 模式 | 處理方式 |
|---------|---------|---------|
| `ACTIVITY_DETAIL` | `/activity/activity_detail/` | 已登入時 `nodriver_funone_date_auto_select()`；沒有成功點進場次時再跑 `nodriver_funone_auto_reload()` |
| `LOGIN` | `/login` | 只確認登入狀態，等待手動登入 |
| `MEMBER` | `/member` | 只確認登入狀態 |
| `HOME` | `https://tickets.funone.io` | 確認登入狀態；設定的「網址」不是首頁時轉過去 |
| `WAITING` | `/purchase_waiting_jump/` | 不做任何操作，等頁面自行轉跳 |
| `TICKET_FLOW` | 其他 `tickets.funone.io` 路徑 | 已登入時 `nodriver_funone_detect_step()` → 依步驟處理（見特殊設計 2）|

每一輪進入頁面處理之前都會先呼叫 `nodriver_funone_close_popup()`。

---

## 狀態字典（`_state`）

購票流程的狀態放在模組層級的 `_state` 字典（不是全域的 `funone_dict`，該名稱已不存在），第一次進入 `nodriver_funone_main()` 時初始化。完整欄位以該函式內的初始化內容為準，下表只列出影響流程的欄位：

| 欄位 | 型別 | 說明 |
|------|------|------|
| `last_page_type`、`last_step` | str、int | 上次的頁面型別與步驟；頁面型別改變時會重設下列多個旗標 |
| `next_button_clicked` | bool | 已點進場次；為真時活動詳情頁不再跑自動重新整理 |
| `order_submitted_url`、`order_submitted_time` | str、float | 最近一次送出訂單的網址與時間，供冷卻判斷使用 |
| `qty_fail_reason` | str | 張數設定失敗的原因（售罄、沒有相符票種等）|
| `refresh_retry_count` | int | 售罄更新的次數，只累加，沒有任何上限判斷 |
| `ocr_retry_count`、`ocr_exhausted` | int、bool | OCR 換圖重試次數；用完後改等使用者手動輸入 |
| `captcha_attempted` | bool | 填寫資料頁的驗證碼是否已處理過 |
| `played_sound_ticket`、`played_sound_order` | bool | 兩種音效是否已播放 |
| `ocr_instance` | 物件 | 快取的 OCR 辨識器 |

其餘欄位多半用來避免同一行記錄反覆輸出。`fail_list`、`reload_count`、`is_ticket_selecting` 只有初始化，目前沒有被使用。

---

## 特殊設計 1: Cookie 登入

### 流程

1. **寫入 Cookie**：設定的「網址」是 FunOne 且有填「FunOne cookie (ticket_session)」時，主程式的 `nodriver_goto_homepage()` 在開啟網址後以 CDP 寫入 `ticket_session`
2. **確認並重新整理**：寫入後從瀏覽器讀回確認，再重新整理頁面讓登入狀態生效
3. **每一輪確認登入**：`nodriver_funone_verify_login()` 呼叫 `nodriver_funone_check_login_status()`，瀏覽器內有 `ticket_session` 就視為已登入
4. **未登入時不動作**：活動詳情頁與購票流程都要求已登入才會繼續，否則等待使用者手動登入

### 注意事項

- **`funone.py` 裡的 `nodriver_funone_inject_cookie()` 沒有被呼叫。** 舊文件把它列在流程裡，實際寫入的程式在 `src/nodriver_tixcraft.py`。要改 Cookie 的寫入方式（網域、屬性）時，改的是主程式那一段，不是這個函式。
- **Cookie 只在啟動時寫入一次。** 執行途中 Cookie 失效不會重新寫入；程式只會停在未登入狀態等待。
- **登入判斷只看 Cookie 在不在，不向伺服器確認。** Cookie 已失效但仍留在瀏覽器時，程式仍會判定為已登入並繼續操作。
- **手動登入也可以。** 沒有填 Cookie 時，使用者在瀏覽器內自行登入後，只要瀏覽器內出現 `ticket_session`，同樣會被判定為已登入。
- **不要在記錄輸出 Cookie 內容。** 現行程式只輸出長度，修改時請維持。

---

## 特殊設計 2: 步驟偵測與各步驟動作

### 流程

`nodriver_funone_detect_step()` 先看網址（選票頁、填寫資料頁、結帳頁各有固定的網址片段），網址看不出來才看頁面內容。`nodriver_funone_main()` 依回傳的步驟處理：

**步驟 1（選票頁）**

1. 冷卻檢查：`_is_submit_cooldown()` 為真時這一輪直接結束（見特殊設計 4）
2. 無座位圖的選票頁先等票種列表載入，再做售罄偵測（見特殊設計 3）
3. `nodriver_funone_area_auto_select()` 嘗試選區域；選到就等頁面前往下一頁
4. 頁面上沒有區域可選時，代表這一頁就是票種與張數頁：`nodriver_funone_assign_ticket_number()` → `nodriver_funone_ticket_agree()` → `nodriver_funone_order_submit()`

**步驟 2（張數與驗證碼頁）**

`nodriver_funone_assign_ticket_number()` → `nodriver_funone_ticket_agree()` → `nodriver_funone_captcha_handler()`，張數與驗證碼都完成才呼叫 `nodriver_funone_order_submit()`

**步驟 3 以上（填寫資料、結帳）**

- 填寫資料頁：播放一次音效（「訂購時播放音效」開啟時）並送出已設定的 Discord、Telegram 通知，再呼叫一次 `nodriver_funone_captcha_handler()`，之後停止操作
- 結帳頁：不做任何操作，付款由使用者手動完成

**無法判斷步驟時**

依序嘗試選區域、設張數、勾選條款、處理驗證碼，但**不自動送出**，交給使用者確認。

### 注意事項

- **步驟 1 沒有驗證碼。** 無座位圖的選票頁是「票種加張數」合一的頁面，設好張數、勾完條款就直接送出。
- **「區域關鍵字」同時用在兩個地方。** 有區域方塊的頁面用它選區域；票種與張數頁用它找要加張數的那一列票種。
- **三處的關鍵字解析方式不一樣。** `nodriver_funone_date_auto_select()` 與 `nodriver_funone_area_auto_select()` 用共用函式解析，設定檔內的關鍵字必須是帶引號的格式（透過設定介面填寫時會自動處理）；`nodriver_funone_assign_ticket_number()` 與 `nodriver_funone_check_sold_out()` 則是去掉引號後用逗號切開，關鍵字本身含逗號時會被切斷。三處都只做「包含」比對，一組關鍵字內的空格不會被當成「全部都要包含」。
- **多組關鍵字沒有先後順序。** 場次與區域都是依頁面順序找出第一個符合任一組關鍵字的項目。
- **區域的索引有錯位風險。** `nodriver_funone_area_auto_select()` 取清單時記下的是「所有區域」中的位置，點選時卻是在「未停用的區域」中取同一個位置；目標前面有已停用（售完）的區域時，兩者不會指向同一個區域。修改這個函式時請一併處理。
- **張數設定可以重複呼叫。** `nodriver_funone_assign_ticket_number()` 會先讀目前的數量，只補點差額；已經是目標張數時直接回報成功。
- **場次的點選沒有次數上限。** 點了場次按鈕但頁面還沒換頁時，下一輪會再點一次。
- **活動詳情頁的錯誤頁判斷條件很寬。** `nodriver_funone_auto_reload()` 以頁面文字是否含有 500、502、503 等字樣判斷伺服器錯誤，符合就立刻重新整理，沒有間隔；即將開賣的重新整理則固定等 1 秒，不使用「自動刷新頁面間隔(秒)」。它只在還沒成功點進場次時執行。
- **`nodriver_funone_error_handler()` 沒有接上。** 逾時、網路錯誤目前不會經過這個函式。

---

## 特殊設計 3: 售罄偵測與票況更新

### 流程

在無座位圖的選票頁（步驟 1）：

1. **等列表載入**：頁面上還沒有張數加減按鈕時，這一輪先結束
2. **偵測**：`nodriver_funone_check_sold_out()` 讀取各票種的剩餘張數與加號、購買按鈕的狀態，回傳是否售罄與剩餘張數（有票種符合「區域關鍵字」時只計算相符的票種）
3. **判斷**：售罄，或剩餘張數大於 0 但少於「張數」，就進入更新
4. **更新票況**：`nodriver_funone_click_refresh_button()` 點選票況更新按鈕，再以 `wait_before_reload()` 等待「自動刷新頁面間隔(秒)」
5. **找不到按鈕時**：等待同樣的間隔後整頁重新整理
6. 下一輪重新偵測，直到有票為止

另外，`nodriver_funone_assign_ticket_number()` 發現關鍵字相符的票種加號已停用時會回報售罄，主流程同樣進入上述的更新循環。

### 注意事項

- **沒有重試上限。** 舊文件寫「可設定最大重試次數」，實際上計數只累加、沒有任何地方比較它，也沒有對應的設定項。會一直更新到有票，或使用者按下暫停、停止。
- **間隔就是「自動刷新頁面間隔(秒)」。** 設為 0 時不等待，會以主迴圈的速度連續點選更新按鈕。
- **剩餘張數不足時不會改買較少的張數。** 剩餘張數少於「張數」時視同還沒有票，繼續更新。
- **更新按鈕的後備條件很寬。** `nodriver_funone_click_refresh_button()` 先找文字含 instant、update、refresh、reload 的按鈕；找不到時改點第一個帶有圖示且未停用的按鈕，不保證就是更新按鈕。網站改版後若更新沒有作用，先檢查這裡。
- **偵測前一定要等列表載入。** 頁面初始 HTML 就含有「票種」字樣，只看文字會在列表還沒出現時誤判；現行程式改看張數加減按鈕是否已經出現。
- **整頁重新整理前要確認頁面沒有離開選票階段**，原因見特殊設計 4。

---

## 特殊設計 4: 送出後的冷卻與不可重新整理的頁面

### 挑戰

FunOne 送出訂單的請求要好幾秒才會完成轉跳。這段期間主迴圈仍在同一個網址上執行，而頁面上的票種列表已經被移除，看起來就像售罄；若因此重新整理，會把已經成立的訂單頁重新整理掉。

### 解決方案

1. **記錄送出**：`nodriver_funone_order_submit()` 成功點選送出按鈕後，把當下的網址與時間存入 `_state`
2. **冷卻判斷**：`_is_submit_cooldown()` 在「網址相同」且「距離送出未滿 `CONST_FUNONE_SUBMIT_COOLDOWN` 秒」時回傳真，步驟 1 這一輪直接結束
3. **過站保護**：`_is_past_ticket_selection()` 判斷網址是否已經是填寫資料頁、結帳頁或等待頁；是的話 `nodriver_funone_order_submit()` 不再送出，售罄循環也不再重新整理

### 注意事項

- **冷卻同時受網址與時間限制。** 頁面一換頁就解除；送出失敗而停在原頁時，時間到也會自動解除，不會永久卡住。
- **送出前讀的是頁面當下的網址。** `nodriver_funone_order_submit()` 用 `nodriver_current_url_safe()` 重新讀取，而不是沿用主迴圈傳進來的網址，因為前一次送出還在轉跳時，主迴圈手上的網址可能已經過時。
- **已經過了選票階段的頁面絕對不能重新整理。** 那些頁面是表單送出後的結果頁，重新整理會跳出瀏覽器原生的「重新提交表單」對話方塊，之後所有 `tab.evaluate()` 都會被擋住。
- **過站保護用的是排除清單。** 步驟 2 是靠頁面內容而不是網址判斷的，若改成「只允許特定網址送出」，步驟 2 的送出也會被擋掉。
- **新增任何會重新整理或送出的程式時，都要先經過這兩個判斷。**

---

## 特殊設計 5: OCR 驗證碼

### 流程

`nodriver_funone_captcha_handler()`（重試迴圈）→ `nodriver_funone_ocr_captcha()`（單次辨識）：

1. **偵測**：頁面上沒有驗證碼就視為完成；輸入框已有內容也視為完成
2. **提醒**：第一次遇到尚未填寫的驗證碼時，「有票時播放音效」開啟就播放一次音效
3. **辨識**：「OCR」開啟時，取出內嵌在頁面的圖片資料交給 `nodriver_funone_ocr_captcha()`
4. **填入**：結果只保留英數字並轉成大寫，長度在 4 到 6 個字元之間才填入
5. **換圖重試**：辨識失敗時 `nodriver_funone_reload_captcha()` 換一張圖再辨識，最多 5 次
6. **放棄**：5 次都失敗後不再嘗試，等待使用者手動輸入；換到別的頁面型別後才會重新計算

### 注意事項

- **圖片不需要另外下載。** 驗證碼是 base64 內嵌在頁面裡，直接解碼即可。
- **使用模組自己的辨識器。** `nodriver_funone_ocr_captcha()` 自行建立並快取一個 ddddocr 辨識器，限定字元範圍為大寫英文加數字；設定介面中其他 OCR 相關選項（圖片取得方式、自訓練模型等）在這個平台不會被讀取，只有「OCR」開關有作用。
- **長度不對就換圖，不要硬填。** 不換圖的話下一次會讀到同一張圖、得到同一個錯誤答案。
- **重試次數寫在程式內，不是設定項。**
- **函式只確認答案已經填入，不驗證答案是否正確。** 步驟 2 在填入後就會送出。
- **「OCR」關閉時**只會播放音效並等待使用者手動輸入；輸入框有內容後流程才會繼續。
- **填寫資料頁只處理一次。** 訂位已經成立，程式填完驗證碼就停手，不會送出該頁表單。

---

## 設定範例

Cookie 在設定介面的帳號區塊填寫，存放於 `accounts.*`。關鍵字在設定檔內是帶引號的 JSON 字串格式，透過設定介面填寫時會自動轉換（介面上以分號分隔）。

```json
{
  "homepage": "https://tickets.funone.io/activity/activity_detail/XXXXX",
  "ticket_number": 2,
  "date_auto_select": {
    "enable": true,
    "date_keyword": "\"12/25\"",
    "mode": "from top to bottom"
  },
  "area_auto_select": {
    "enable": true,
    "area_keyword": "\"全票\"",
    "mode": "from top to bottom"
  },
  "date_auto_fallback": false,
  "area_auto_fallback": false,
  "ocr_captcha": {
    "enable": true
  },
  "accounts": {
    "funone_session_cookie": "your_ticket_session_cookie"
  },
  "advanced": {
    "verbose": true,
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
| 排除關鍵字 | `keyword_exclude` |
| OCR | `ocr_captcha.enable` |
| FunOne cookie (ticket_session) | `accounts.funone_session_cookie` |
| 自動刷新頁面間隔(秒) | `advanced.auto_reload_page_interval` |
| 輸出除錯訊息 | `advanced.verbose` |

---

## 常見問題與解決方案

### Q1: 程式停在活動頁沒有動作？

**A**: 多半是沒有登入，或 Cookie 已失效。

**解決方案**：
1. 開啟「輸出除錯訊息」，檢視 `[FUNONE]` 的記錄是否顯示尚未登入
2. 重新取得 `ticket_session`，更新「FunOne cookie (ticket_session)」後重新啟動（Cookie 只在啟動時寫入）
3. 也可以直接在瀏覽器內手動登入

### Q2: 驗證碼辨識不出來？

**A**: 圖形驗證碼的辨識率不穩定。

**解決方案**：
1. 程式會自動換圖重試，最多 5 次
2. 5 次都失敗後請手動輸入，輸入後流程會繼續
3. 開啟「輸出除錯訊息」可在 `[FUNONE OCR]` 的記錄看到每次的辨識結果

### Q3: 售罄後一直在更新，停不下來？

**A**: 這是設計行為，售罄更新沒有次數上限。請按暫停或停止；更新的間隔由「自動刷新頁面間隔(秒)」控制。

### Q4: 訂位成功後還要做什麼？

**A**: Stage 8（購票人資訊表單）尚未自動化。到達填寫資料頁時程式會播放音效並送出通知，之後請手動填寫資料並完成付款。

---

## 功能與負責函式對照

選擇器會隨網站改版變動，這裡只列出「哪個功能由哪個函式負責」，選擇器請直接看函式內容。

| 功能 | 負責函式 | 備註 |
|------|---------|------|
| Cookie 寫入 | `nodriver_goto_homepage()` | 在 `src/nodriver_tixcraft.py`，啟動時執行一次 |
| 登入狀態 | `nodriver_funone_check_login_status()` | 只看 Cookie 是否存在 |
| 彈出視窗 | `nodriver_funone_close_popup()` | 年齡確認視窗要按確認，不能按關閉 |
| 步驟判斷 | `nodriver_funone_detect_step()` | 先看網址，再看頁面內容 |
| 場次清單與場次按鈕 | `nodriver_funone_date_auto_select()` | 略過已停用與售完的場次 |
| 區域方塊 | `nodriver_funone_area_auto_select()` | 套用「排除關鍵字」；只認區域方塊，不退回一般按鈕，避免把張數頁的票種名稱誤認成區域 |
| 剩餘張數與售罄 | `nodriver_funone_check_sold_out()` | |
| 票況更新按鈕 | `nodriver_funone_click_refresh_button()` | |
| 票種列與加號 | `nodriver_funone_assign_ticket_number()` | 套用「排除關鍵字」|
| 同意條款 | `nodriver_funone_ticket_agree()` | 自訂樣式的勾選框以父層狀態判斷是否已勾選 |
| 驗證碼圖片與輸入框 | `nodriver_funone_captcha_handler()` | |
| 驗證碼換圖 | `nodriver_funone_reload_captcha()` | |
| 驗證碼辨識與填入 | `nodriver_funone_ocr_captcha()` | |
| 送出按鈕 | `nodriver_funone_order_submit()` | 以按鈕文字尋找；送出前先做過站保護 |
| 即將開賣、錯誤頁 | `nodriver_funone_auto_reload()` | 只在活動詳情頁執行 |

---

## 相關文件

- 📋 [12-Stage 標準](../../02-development/ticket_automation_standard.md) - 完整流程規範
- 🏗️ [程式碼結構分析](../../02-development/structure.md) - FunOne 函式索引
- 📖 [Stage 7: 驗證碼處理機制](../../03-mechanisms/07-captcha-handling.md) - OCR 驗證碼詳解

---

## 版本歷史

| 版本 | 日期 | 變更內容 |
|------|------|---------|
| v1.0 | 2026-03 | 初版：FunOne 完整實作參考文件 |
| **v1.1** | **2026-11** | **文件改為指向函式：移除行號；Cookie 寫入改記在主程式、標明兩個未被呼叫的函式；售罄更新沒有重試上限；狀態字典改為模組層級 `_state`；補上步驟分派、送出後冷卻與 OCR 重試的說明** |
