# 平台實作參考：KKTIX

**文件說明**：KKTIX 平台的實作參考，涵蓋問答式驗證碼、價格列表選擇、下一步按鈕的防重入、登入與 Cloudflare Turnstile、購票資格等技術重點。
**最後更新**：2026-11-17

> **閱讀方式**：本文件只說明流程、設計原因與容易踩到的陷阱，並指出負責的函式。
> 實際的選擇器、等待時間與判斷條件以 `src/platforms/kktix.py` 內對應函式為準，本文件不複製程式碼，避免兩邊不一致。

---

## 平台概述

**平台名稱**：KKTIX
**網站**：kktix.com（帳號相關頁面）與 kktix.cc（主辦單位的活動頁），兩個網域都由同一個模組處理
**主要特色**：
- **問答式驗證碼**：以文字題目取代圖形驗證碼
- **價格列表模式**：在票種列表中比對票種，並把票數填進該列的輸入框
- **自動下一步**：可設定是否自動按下一步按鈕
- **購票資格**：部分活動要先選擇資格或填入會員序號

**實作狀態**：見 [平台實作狀態](../../02-development/structure.md#平台實作狀態)
**推薦作為**：問答式驗證碼、價格列表模式的參考實作

---

## 平台特性

### 核心特點
✅ **優勢**：
- 票種比對與票數輸入在同一頁完成
- 驗證問題支援自訂答案與自動猜測
- 送出後有冷卻機制，避免同一頁被重複送出

⚠️ **挑戰**：
- 購票頁是 AngularJS 範本，要等範本渲染完成才能操作，填值後也要觸發事件讓資料模型更新
- 登入表單內嵌 Cloudflare Turnstile，送出登入後還可能再被整頁驗證攔下
- 排隊頁與購票頁使用同一個網址，排隊期間不能重新整理
- 排隊結束後可能是未登入狀態，票種列沒有輸入框

---

## 核心函式索引

所有函式都在 `src/platforms/kktix.py`；找函式請直接搜尋名稱。

| 階段 | 函式名稱 | 說明 |
|------|---------|------|
| Main | `nodriver_kktix_main()` | 主控制流程（URL 路由、成功偵測）|
| Stage 2 | `nodriver_kktix_signin()` | 登入（含表單內的 Turnstile）|
| Stage 2 | `is_kktix_login_page()` | 判斷網址是不是登入頁（兩個網域都算）|
| Stage 2 | `is_kktix_account_configured()` | 判斷是否有填 KKTIX 帳號，所有地方共用同一個判斷 |
| Stage 2 | `nodriver_kktix_redirect_to_signin_if_guest()` | 購票頁是未登入狀態時轉往登入頁 |
| Stage 3 | `nodriver_kktix_check_queue_page()` | 偵測排隊頁，只記錄、不重新整理 |
| Stage 3 | `nodriver_kktix_check_ticket_page_status()` | 票種是否全部售完或全部未開賣 |
| Stage 3 | `nodriver_kktix_paused_main()` | 暫停期間由主迴圈呼叫 |
| Stage 4 | `nodriver_kktix_date_auto_select()` | 多場次活動頁的場次選擇 |
| Stage 4 | `nodriver_kktix_events_press_next_button()` | 活動頁的「立即購票」按鈕 |
| Stage 5 | `nodriver_kktix_travel_price_list()` | 擷取票種列並比對關鍵字 |
| Stage 5-6 | `nodriver_kktix_assign_ticket_number()` | 選定票種並填入票數 |
| Stage 5 | `nodriver_kktix_booking_main()` | 部分活動才有的選位頁 |
| Stage 7 | `nodriver_kktix_reg_captcha()` | 問答式驗證碼 |
| Stage 8 | `nodriver_kktix_reg_new_main()` | 購票頁主流程 |
| Stage 8 | `nodriver_kktix_check_form_state()` | 一次讀回整個表單的狀態 |
| Stage 8 | `nodriver_kktix_satisfy_qualification()` | 選擇購票資格並填入會員序號 |
| Stage 8 | `nodriver_kktix_select_qualification()` | 點選資格選項 |
| Stage 8 | `nodriver_kktix_order_member_code()` | 填入會員序號 |
| Stage 9 | `nodriver_kktix_check_guest_modal()` | 關閉「成為會員」彈窗 |
| Stage 10 | `nodriver_kktix_handle_qualification_and_next()` | 資格處理完成後按下一步，並記錄冷卻時間 |
| Stage 10 | `nodriver_kktix_press_next_button()` | 下一步按鈕（含重試）|
| Stage 10 | `nodriver_kktix_confirm_order_button()` | 訂單頁的確認按鈕，只在無圖形界面模式的成功頁呼叫 |
| Stage 11 | `check_kktix_got_ticket()` | 依網址判斷是否已進入訂單頁 |
| Stage 12 | `nodriver_kktix_dismiss_failure_modal()` | 關閉售完、被搶先等失敗彈窗 |
| Util | `debug_kktix_page_state()` | 收集頁面狀態供除錯 |

不在 `src/platforms/kktix.py` 的相關函式：

| 函式名稱 | 位置 | 說明 |
|---------|------|------|
| `nodriver_goto_homepage()` | `src/nodriver_tixcraft.py` | 有填帳號時，啟動後先開登入頁並帶上原本的網址 |
| `nodriver_check_checkbox()` | `src/nodriver_common.py` | 勾選同意條款 |
| `solve_turnstile_checkbox()` | `src/nodriver_common.py` | 點選 Turnstile 核取方塊 |
| `wait_for_turnstile_token()` | `src/nodriver_common.py` | 等待 Turnstile 產生權杖 |
| `cdp_click_at()` | `src/nodriver_common.py` | 以 CDP 在指定座標送出滑鼠點選 |
| `wait_before_reload()` | `src/nodriver_common.py` | 重新整理前的等待，按暫停或停止時會提早結束 |

---

## URL 路由表

路由全部寫在 `nodriver_kktix_main()`。主迴圈以網址是否含 kktix.c（同時涵蓋 kktix.com 與 kktix.cc）決定要不要交給這個函式。

| URL 模式 | 頁面型別 | 處理方式 |
|---------|---------|---------|
| `/users/sign_in` | 登入頁 | `nodriver_kktix_signin()` |
| 網站根網址 | 首頁 | 設定的「網址」不是根網址時轉回「網址」，間隔依「自動刷新頁面間隔(秒)」|
| `#/booking` | 選位頁 | `nodriver_kktix_booking_main()` |
| `/registrations/new` | 購票頁 | 彈窗、排隊、未登入、同意條款的處理，再呼叫 `nodriver_kktix_reg_new_main()` |
| `/events/…`（活動頁）| 活動頁 | `nodriver_kktix_date_auto_select()`；沒有選到場次時 `nodriver_kktix_events_press_next_button()` |
| `/events/…/registrations/…`（不是 `new`、不是 `#/booking`）| 訂單頁 | `check_kktix_got_ticket()` 判定成功：播放音效、送出通知 |

購票頁在呼叫 `nodriver_kktix_reg_new_main()` 之前依序做這些事：

1. 對話框處理函式曾標記「需要重新整理」時，重新整理頁面並結束該輪
2. `nodriver_kktix_check_guest_modal()` 關閉「成為會員」彈窗
3. `nodriver_kktix_dismiss_failure_modal()` 發現失敗彈窗時，重新整理頁面並結束該輪
4. 檢查頁面是否渲染完成；還沒完成時只呼叫 `nodriver_kktix_check_queue_page()`
5. `nodriver_kktix_redirect_to_signin_if_guest()` 發現未登入時轉往登入頁
6. 頁面上有尚未勾選的同意條款時勾選
7. `kktix.auto_fill_ticket_number` 開啟、而且不在送出後的冷卻時間內，才呼叫 `nodriver_kktix_reg_new_main()`

---

## 特殊設計 1: 問答式驗證碼

### 挑戰

KKTIX 部分活動在購票頁放一題文字題目，要在輸入框填入正確答案才能按下一步。題目由主辦單位自訂，沒有固定格式。

### 流程

負責函式：`nodriver_kktix_reg_captcha()`，由 `nodriver_kktix_reg_new_main()` 在票數填好之後呼叫。

1. 一次讀回題目文字、輸入框是否存在
2. 有題目時把題目寫入問題檔 `MAXBOT_QUESTION.txt`
3. 取得候選答案：先用 `util.get_answer_list_from_user_guess_string()`（「使用者自定字典」加上線上答案檔）；清單是空的、而且「自動猜測驗證問題」開啟時，改用 `util.get_answer_list_from_question_string()` 從題目文字推測
4. 取第一個不在失敗清單內的答案
5. 隨機延遲後填入答案，再隨機延遲後呼叫 `nodriver_kktix_press_next_button()`；整段最多嘗試 3 次
6. 下一步按成功後，把這個答案加進失敗清單

### 注意事項

- **答案在按下一步之後就先記進失敗清單。** 答對時頁面會前進，清單在離開購票頁時清空；答錯時題目還在，下一輪就會跳過這個答案改試下一個。這是避免同一個錯誤答案被主迴圈反覆送出的機制。
- **找不到可用答案時不會按下一步。** 有題目的情況下，下一步只由這個函式負責；沒有答案就停在原地，交還使用者手動作答。
- **有題目時不看「KKTIX點選下一步按鈕」設定。** 這個函式填完答案會直接按下一步；該設定只影響沒有題目時的流程（見特殊設計 3）。
- **購票資格要在這個函式之前處理。** 這個函式會自己按下一步，所以 `nodriver_kktix_reg_new_main()` 先呼叫 `nodriver_kktix_satisfy_qualification()`，否則有題目的活動永遠填不到會員序號（#436）。
- **答案是直接嵌進腳本字串的。** 含雙引號或反斜線的答案會讓腳本語法錯誤而填不進去；需要處理這類答案時，參考 `nodriver_kktix_order_member_code()` 以 `json.dumps` 產生字串常值的做法。
- **填入時逐字附加並逐字觸發 `input` 事件**，最後觸發 `change`，讓頁面的資料模型跟著更新；只設定輸入框的值而不觸發事件，頁面不會認得。

---

## 特殊設計 2: 價格列表模式（票種選擇加票數輸入）

### 挑戰

KKTIX 的購票頁不是「點選區域按鈕」，而是一張票種列表，每一列有自己的票數輸入框。選票種與填票數是同一個動作：把票數填進目標那一列的輸入框。

### 流程

`nodriver_kktix_reg_new_main()` → `nodriver_kktix_assign_ticket_number()` → `nodriver_kktix_travel_price_list()`：

1. **拆關鍵字**：`nodriver_kktix_reg_new_main()` 把「區域關鍵字」拆成多組，依序一組一組嘗試，前面的優先
2. **擷取票種列**：`nodriver_kktix_travel_price_list()` 用一次腳本呼叫取回所有票種列的文字、HTML、輸入框目前的值，以及該列輸入框在頁面上的順序編號
3. **過濾**：依序排除售完的列、沒有輸入框的列（未開賣的列除外）、符合「排除關鍵字」的列，以及「張數」大於 1 時剩餘張數不足的列
4. **比對**：同一組關鍵字內以空白分隔的每個詞都要出現在該列文字中
5. **挑選**：`nodriver_kktix_assign_ticket_number()` 依「區域排序方式」從符合的列中挑一列
6. **填入**：輸入框目前是 0 才填入票數，並觸發 `input`、`change`、`blur` 事件與 AngularJS 的資料模型更新
7. **都沒選到**：所有關鍵字都沒有符合時，「區域自動遞補」開啟就不帶關鍵字再選一次；仍然沒有選到就依「自動刷新頁面間隔(秒)」等待後重新整理頁面

### 注意事項

- **`nodriver_kktix_travel_price_list()` 回傳三個值**：頁面是否就緒、是否已經有票數、符合的輸入框編號清單。不是只回傳清單，呼叫端要三個一起接。
- **回傳的是輸入框的順序編號，不是元素物件。** 填值時再用這個編號在頁面上找到同一個輸入框，所以擷取與填值兩邊的選擇器必須一致（新舊兩種版面各有一組）。
- **已經有票數就不再選。** 過濾後的列中只要有一列的輸入框不是 0，就視為票數已填，直接進入後面的流程。
- **未開賣的列會保留下來比對，但不會被選。** 這類列沒有輸入框，只用來在記錄中說明「符合關鍵字的票種尚未開賣」。
- **整頁狀態另外由 `nodriver_kktix_check_ticket_page_status()` 判斷**：只有全部售完或全部未開賣才算需要重新整理，部分售完時繼續處理其餘票種。
- **「自動刷新頁面間隔(秒)」設為 0 就不會自動重新整理**（#396）。舊行為是主迴圈每一輪都重新整理。
- **等待重新整理時用 `wait_before_reload()`**，按暫停或停止會提早結束並取消這次重新整理。

### 與其他平台的差異

| 項目 | KKTIX | TixCraft、ibon |
|------|-------|----------------|
| 區域與票數 | 同一個函式完成：`nodriver_kktix_assign_ticket_number()` | 分成兩個函式，例如 `nodriver_tixcraft_area_auto_select()` 與 `nodriver_tixcraft_assign_ticket_number()` |
| 關鍵字比對對象 | 票種列的整列文字（票種名稱、價格等）| 各平台的區域列表 |

---

## 特殊設計 3: 下一步按鈕與防重入

### 挑戰

主迴圈約每 50 毫秒跑一輪，購票頁的網址在送出期間不會馬上改變。沒有防重入的話，同一頁會被重複送出；防重入寫得太死，又會在一次失敗後永遠不再動作。

### 流程

1. `nodriver_kktix_reg_new_main()` 在票數填好、而且頁面上沒有驗證問題時，呼叫 `nodriver_kktix_handle_qualification_and_next()`
2. `nodriver_kktix_handle_qualification_and_next()` 先處理購票資格；資格尚未滿足就不按
3. 「KKTIX點選下一步按鈕」關閉時不按，把表單留給使用者
4. 網址已經是訂單頁時不按
5. 呼叫 `nodriver_kktix_press_next_button()`；按成功後把當下的網址與時間記進 `_state`
6. `nodriver_kktix_main()` 下一輪發現「同一個網址、距離上次按下不到 `CONST_KKTIX_NEXT_BUTTON_COOLDOWN` 秒」時，跳過整個選票流程

`nodriver_kktix_press_next_button()` 本身：

1. 取按鈕區內最後一顆按鈕
2. 按鈕被停用、而且文字是「查詢空位中」這類處理中訊息時，視為已送出，等待後返回成功
3. 按鈕被停用但不是處理中時，視為失敗並重試，最多 3 次
4. 點選後嘗試關閉可能跳出的對話框，並檢查網址是否已到訂單頁

### 注意事項

- **冷卻同時受時間與網址限制，一定會過期。** 舊做法是「表單看起來填好了就不再執行」的布林值，但票數與條款都是程式自己填的，一次失敗就永遠鎖死（#377、#375）。現在 `nodriver_kktix_check_form_state()` 的結果只用來記錄，不再用來擋流程。
- **送出失敗時要清掉冷卻。** 對話框處理函式或失敗彈窗判定售完、被搶先時，`nodriver_kktix_main()` 會把冷卻記錄清空並重新整理，讓下一輪立刻重來。
- **「KKTIX購票最長停留(秒)」目前沒有作用。** 設定介面可以儲存 `kktix.max_dwell_time`，但搶票程式不會讀取它。關閉「KKTIX點選下一步按鈕」後程式不會倒數，也不會在逾時後代為送出，只是停在原地等使用者。
- **活動頁的「立即購票」也受同一個設定控制。** 沒有選到場次時，「KKTIX點選下一步按鈕」開啟才會呼叫 `nodriver_kktix_events_press_next_button()`。
- **對話框的處理有例外。** `nodriver_kktix_main()` 註冊的對話框處理函式會自動按確定，但訊息含「取消」或「不保留」時改按取消；暫停期間不處理，留給使用者。

---

## 特殊設計 4: 登入與 Cloudflare Turnstile

### 挑戰

KKTIX 的登入表單內嵌 Turnstile，沒有權杖就送出只會浪費一次登入嘗試。送出後 Cloudflare 還可能用整頁驗證取代表單。主迴圈在網址不變時會反覆進入登入函式，錯誤的帳號密碼不能因此被連續送出。

### 流程

啟動時：`nodriver_goto_homepage()`（`src/nodriver_tixcraft.py`）在 `is_kktix_account_configured()` 成立時，把起始網址改成登入頁，並用 `back_to` 參數帶上原本的「網址」。

登入頁：`nodriver_kktix_signin()`

1. 上次登入失敗還在等待期內時直接返回
2. 從網址的 `back_to` 參數取得登入後要回去的頁面，並記在 `_state`
3. `nodriver_kktix_check_queue_page()` 發現是排隊頁時返回
4. 找不到帳號欄時，檢查是不是被 Cloudflare 驗證蓋住，是的話嘗試處理一次後返回
5. 先清空再填入帳號與密碼
6. `_ensure_kktix_turnstile_token()` 確認表單已經有 Turnstile 權杖；沒有就不送出
7. `_get_kktix_submit_target()` 取得送出按鈕的座標，以 `cdp_click_at()` 點選；按鈕無法捲進畫面時改用腳本點選
8. 最長等待 10 秒，網址離開登入頁即視為成功
9. 等待期間出現登入錯誤訊息時，記錄失敗並進入等待期
10. 等待期間表單消失、頁面變成 Cloudflare 驗證時，`_pass_kktix_post_submit_challenge()` 嘗試一次；沒有成功就提示使用者手動完成，並進入較長的等待期
11. 登入後停在首頁或會員頁時，轉往第 2 步記下的頁面

### 注意事項

- **登入頁的 Turnstile 由登入函式自己處理。** 主迴圈在 `is_kktix_login_page()` 成立時會跳過通用的 Cloudflare 處理；兩邊同時處理會搶同一個核取方塊，可能在填完帳密與送出之間把它用掉。
- **填入前要先清空。** `send_keys` 是附加輸入，而主迴圈會反覆進入這個函式；某一輪在送出前結束的話，下一輪會把帳號密碼再打一次。
- **送出優先用 CDP 點選。** 腳本點選產生的事件不是使用者操作產生的，表單上的 Cloudflare 指令碼會以此評分；腳本點選只留作按鈕無法捲進畫面時的備援，避免對著座標點到別的元素。
- **送出按鈕不能只用中文文字比對。** 舊寫法只認「登入」，其他語系下會靜默失敗；現在依序嘗試多組選擇器。
- **Turnstile 不要一出現就點。** `_ensure_kktix_turnstile_token()` 先等一小段隨機時間，這段時間內自己通過的就不點。
- **不要在 Cloudflare 接手頁面時提早返回。** 主迴圈的 Cloudflare 檢查只在網址改變時重新啟動；在轉址途中返回會讓它在驗證出現之前就檢查完，之後不再檢查，程式會一直閒置。唯一的例外是第 10 步。
- **還在登入頁時不要直接轉往 `back_to`。** 登入沒成功就轉過去，會以未登入狀態進入活動頁。
- **帳號只要不是空的就算有設定**（#374）。以前三個地方的判斷不一致，1 到 4 個字元的帳號會被帶到登入頁卻沒有人填。

---

## 特殊設計 5: 購票資格與會員序號

### 流程

`nodriver_kktix_satisfy_qualification()`：

1. `nodriver_kktix_check_qualification()` 取得資格狀態（由 `nodriver_kktix_check_form_state()` 一次讀回）
2. 狀態是待處理時，`nodriver_kktix_select_qualification()` 點選第一個沒有被停用、也還沒被選取的選項
3. 選到的是需要會員序號的選項時，`nodriver_kktix_wait_member_code_enabled()` 等序號欄可以輸入
4. 這一輪有點選、或頁面已經預先選好唯一的選項而序號還沒填時，`nodriver_kktix_order_member_code()` 填入「優惠代碼」的內容
5. 重新讀取資格狀態並回傳

### 注意事項

- **表單狀態只有一個判斷來源。** 以前各處各寫一段判斷，彼此不一致，會出現「外層認為填好了、內層認為不能送」的死結（#377、#375）。新增判斷時請擴充 `CONST_KKTIX_FORM_STATE_JS`，不要另外寫。
- **先選資格，再填序號。** 序號欄屬於被選取的那個選項，先填會填到錯的欄位或填不進去。
- **頁面預先選好時也要填。** 只有一種資格的活動，頁面會預先選好；把「填序號」綁在「這一輪有點選」會永遠等不到（#403）。
- **邀請碼類型不自動處理。** 這種版面尚未驗證過，偵測到時只記錄訊息，請使用者手動填寫。
- **沒有「資格關鍵字」設定是刻意的。** 資格清單每個活動不同，存錯的關鍵字會無聲地擋住所有購買。
- **資格選項要用腳本點選。** 函式內的註解指出原生點選無法驅動 AngularJS 的單選按鈕。
- 完整機制見 [購票資格機制](../../03-mechanisms/19-purchase-qualification.md)。

---

## 特殊設計 6: 排隊頁、未登入狀態與暫停

### 流程

1. **判斷頁面是否渲染完成**：`nodriver_kktix_main()` 檢查頁面內容長度、是否含購票區塊，以及是否還留有未渲染的範本標記（`CONST_KKTIX_UNRENDERED_TEMPLATE_MARKER`）
2. **排隊頁**：尚未渲染完成時呼叫 `nodriver_kktix_check_queue_page()`，是排隊頁就只記錄一行狀態（有節流）
3. **未登入**：渲染完成後 `nodriver_kktix_redirect_to_signin_if_guest()` 檢查導覽列的登入狀態，是未登入而且有填帳號時轉往登入頁，並帶上目前網址
4. **暫停**：主迴圈在暫停期間改呼叫 `nodriver_kktix_paused_main()`

### 注意事項

- **排隊期間不可以重新整理。** 排隊頁會自己更新，並且提示不要手動重新整理；所以偵測函式只記錄，不做任何動作。
- **排隊頁沿用購票頁的網址。** 不能只靠網址判斷是不是已經進到購票頁。
- **渲染完成的判斷曾經綁在同意條款的文字上。** KKTIX 在 2026-10 移除了同意條款的核取方塊，原本的判斷因此失效；現在改看範本裡任何一個尚未轉換的翻譯運算式。同意條款也改成「頁面上有才勾」。
- **未登入時票種列沒有輸入框**，關鍵字怎麼比對都選不到，所以要先回去登入。轉往登入頁的頻率依「自動刷新頁面間隔(秒)」節流。
- **暫停期間實際上不做事。** `nodriver_kktix_paused_main()` 只在登入頁呼叫 `nodriver_kktix_signin()`，而 `nodriver_kktix_signin()` 一開始就檢查暫停並直接返回；其他頁面（含排隊頁）它完全不處理。

---

## 設定範例

帳號密碼在設定介面的帳號區塊「KKTIX」欄位填寫，存放於 `accounts.*`。關鍵字在設定介面以分號分隔，存檔後是下面這種每一項各自加引號的格式：

```json
{
  "homepage": "https://example.kktix.cc/events/your-event",
  "ticket_number": 2,
  "date_auto_select": {
    "enable": true,
    "date_keyword": "\"12/25\"",
    "mode": "from top to bottom"
  },
  "area_auto_select": {
    "enable": true,
    "area_keyword": "\"VIP\",\"早鳥票\",\"全票\"",
    "mode": "from top to bottom"
  },
  "keyword_exclude": "\"輪椅\",\"身障\"",
  "date_auto_fallback": false,
  "area_auto_fallback": false,
  "kktix": {
    "auto_press_next_step_button": true,
    "auto_fill_ticket_number": true
  },
  "accounts": {
    "kktix_account": "your_account",
    "kktix_password": "your_password"
  },
  "advanced": {
    "user_guess_string": "\"答案A\",\"答案B\"",
    "auto_guess_options": true,
    "discount_code": "",
    "auto_reload_page_interval": 5,
    "verbose": true
  }
}
```

| 設定介面名稱 | 設定鍵 | 在本平台的作用 |
|-------------|--------|---------------|
| 網址 | `homepage` | 活動頁或購票頁的網址 |
| 張數 | `ticket_number` | 填進票種列輸入框的票數 |
| 日期關鍵字／日期排序方式 | `date_auto_select.date_keyword`／`date_auto_select.mode` | 多場次活動頁的場次選擇 |
| 區域關鍵字／區域排序方式 | `area_auto_select.area_keyword`／`area_auto_select.mode` | 票種比對與挑選 |
| 排除關鍵字 | `keyword_exclude` | 場次與票種都會套用 |
| 日期自動遞補／區域自動遞補 | `date_auto_fallback`／`area_auto_fallback` | 關鍵字都沒有符合時，是否改從所有可選項目中挑選 |
| KKTIX點選下一步按鈕 | `kktix.auto_press_next_step_button` | 活動頁的「立即購票」與購票頁的下一步是否自動按下 |
| KKTIX購票最長停留(秒) | `kktix.max_dwell_time` | 尚未實作，填入任何數值都沒有作用 |
| （設定介面沒有這一項）| `kktix.auto_fill_ticket_number` | 關閉後購票頁不會選票種、填票數 |
| 使用者自定字典 | `advanced.user_guess_string` | 驗證問題的候選答案 |
| 自動猜測驗證問題 | `advanced.auto_guess_options` | 沒有候選答案時是否從題目推測 |
| 優惠代碼 | `advanced.discount_code` | 會員序號 |
| 自動刷新頁面間隔(秒) | `advanced.auto_reload_page_interval` | 沒選到票時重新整理前的等待秒數；0 表示不自動重新整理 |
| KKTIX | `accounts.kktix_account`／`accounts.kktix_password` | 登入帳號與密碼 |

---

## 最佳實踐建議

### 1. 問答式驗證碼

在設定介面「驗證問題」分頁的「使用者自定字典」填入可能的答案，多個答案以分號分隔，並開啟「自動猜測驗證問題」。

**使用者行動**：
1. 準備常見答案（地點、團名、日期）
2. 遇到題目時檢視問題檔 `MAXBOT_QUESTION.txt`
3. 根據答錯的題目補充答案

### 2. 價格列表關鍵字

「區域關鍵字」依優先順序填寫，以分號分隔，例如 `VIP;早鳥票;全票`：

- 第 1 個：最想要的票種
- 第 2 個：次要選擇
- 第 3 個：最後選擇

同一項內用空白分隔多個詞，表示這些詞都要出現，例如 `VIP 站席`。

### 3. 自動下一步開關

- **想自己確認再送出**：關閉「KKTIX點選下一步按鈕」。程式填好票數後停在原地，由使用者按下一步。
- **完全自動**：開啟「KKTIX點選下一步按鈕」。
- 有驗證問題而且程式找得到答案時，不論這個開關如何都會自動按下一步。

---

## 功能與負責函式對照

選擇器會隨網站改版變動，這裡只列出「哪個功能由哪個函式負責」，選擇器請直接看函式內容。

| 功能 | 負責函式 | 備註 |
|------|---------|------|
| 登入表單 | `nodriver_kktix_signin()` | 送出按鈕依序嘗試多組選擇器 |
| 登入錯誤訊息 | `_get_kktix_login_error()` | 選擇器是慣用寫法，尚未對照實際的失敗畫面；找不到訊息不代表登入成功 |
| 場次清單 | `nodriver_kktix_date_auto_select()` | 單一場次的活動頁沒有清單，直接返回 |
| 立即購票按鈕 | `nodriver_kktix_events_press_next_button()` | |
| 票種列與票數輸入框 | `nodriver_kktix_travel_price_list()`、`nodriver_kktix_assign_ticket_number()` | 新舊兩種版面各一組選擇器，兩個函式要一致 |
| 票種售完／未開賣狀態 | `nodriver_kktix_check_ticket_page_status()` | |
| 驗證問題與答案輸入框 | `nodriver_kktix_reg_captcha()` | |
| 購票資格與會員序號 | `CONST_KKTIX_FORM_STATE_JS`、`nodriver_kktix_select_qualification()`、`nodriver_kktix_order_member_code()` | 以已填票數的那個票種區塊為範圍，避免多票種頁面互相影響 |
| 同意條款 | `nodriver_kktix_main()` | 頁面上有才勾，使用 `nodriver_check_checkbox()` |
| 下一步按鈕 | `nodriver_kktix_press_next_button()` | 取按鈕區內最後一顆 |
| 「成為會員」彈窗 | `nodriver_kktix_check_guest_modal()` | 兩次檢查之間有節流 |
| 失敗彈窗 | `nodriver_kktix_dismiss_failure_modal()` | 這類訊息是頁面內的彈窗，不是瀏覽器對話框 |
| 排隊頁 | `nodriver_kktix_check_queue_page()` | |
| 選位頁 | `nodriver_kktix_booking_main()` | 關閉說明彈窗、展開確認選單、按完成 |
| 訂單確認按鈕 | `nodriver_kktix_confirm_order_button()` | |

---

## 故障排除

### 問答式驗證碼總是失敗

**症狀**：購票頁的驗證問題一直答不對
**原因**：「使用者自定字典」裡沒有這一題的正確答案（候選答案由 `nodriver_kktix_reg_captcha()` 取得）
**解法**：
1. 檢視問題檔 `MAXBOT_QUESTION.txt`，確認實際的題目
2. 找出常見的題目型別（地點、團名、日期）
3. 把答案補進「使用者自定字典」，多個答案以分號分隔

### 票數填好了卻沒有按下一步

**症狀**：票種列已經填入票數，頁面上沒有驗證問題，程式停在購票頁不按下一步
**原因**：「KKTIX點選下一步按鈕」是關閉的（`nodriver_kktix_handle_qualification_and_next()`）
**解法**：
1. 開啟「KKTIX點選下一步按鈕」
2. 已經開啟仍然不按時，啟用「輸出除錯訊息」檢視記錄

### 有驗證問題時票數填好了卻沒有按下一步

**症狀**：票種列已經填入票數，頁面上有驗證問題，答案欄是空的，程式不按下一步
**原因**：程式沒有可用的答案（`nodriver_kktix_reg_captcha()`）
**解法**：把答案補進「使用者自定字典」，做法見「問答式驗證碼總是失敗」

### 需要購票資格的活動票數填好了卻沒有按下一步

**症狀**：票種列已經填入票數，活動要求購票資格或會員序號，程式不按下一步
**原因**：購票資格尚未滿足（`nodriver_kktix_satisfy_qualification()`）
**解法**：
1. 需要序號時填在「優惠代碼」
2. 啟用「輸出除錯訊息」，檢視標籤 `[KKTIX QUALIFICATION]` 的記錄

### 「KKTIX購票最長停留(秒)」填了沒有反應

**症狀**：設定介面填了「KKTIX購票最長停留(秒)」，搶票時行為沒有任何改變
**原因**：這個設定尚未實作，搶票程式不會讀取它
**解法**：不需要填這一項，目前沒有替代的設定；關閉「KKTIX點選下一步按鈕」後程式不會倒數，也不會在逾時後代為送出，只是停在原地等使用者

---

## 相關文件

- [Stage 7: 驗證碼處理](../../03-mechanisms/07-captcha-handling.md) — 問答式驗證碼詳解
- [機制 05：區域選擇 (Stage 5)](../../03-mechanisms/05-area-selection.md) — Early Return Pattern
- [機制 19：購票資格（跨階段）](../../03-mechanisms/19-purchase-qualification.md) — 資格選擇與會員序號
- [機制 15：Cloudflare Turnstile 偵測與處理](../../03-mechanisms/15-cloudflare-turnstile.md) — Turnstile 處理
- [函式結構分析與平台索引](../../02-development/structure.md) — KKTIX 函式索引
- [搶票自動化標準功能定義](../../02-development/ticket_automation_standard.md) — 完整流程規範
