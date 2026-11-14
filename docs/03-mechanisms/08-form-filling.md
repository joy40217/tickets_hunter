# 機制 08：表單填寫 (Stage 8)

**文件說明**：說明搶票系統的表單填寫機制、驗證問題答案填入與驗證碼表單處理流程
**最後更新**：2026-11-14

---

## 概述

表單填寫是購票過程中的關鍵階段。在本系統中，Stage 8 主要處理兩類表單：
1. **驗證問題表單** — 主辦方設定的文字問答（最常見）
2. **驗證碼輸入表單** — OCR 辨識結果的填寫與提交

**核心目標**：自動偵測表單型別、填入正確答案並提交，為訂單送出做準備。

**關鍵技術**：
- **答案推論**：先用使用者提供的答案，沒有才依 `auto_guess_options` 自動猜測
- **驗證碼 OCR**：辨識圖形驗證碼後自動填入（與 Stage 7 CAPTCHA 緊密關聯）
- **失敗重試**：維護 `fail_list` 追蹤錯誤答案，避免重複提交

**優先度**：🔴 P1 - 核心流程，直接影響購票成功

---

## 核心流程：驗證問題填寫

### 通用填寫函式 `nodriver_fill_verify_form()`（`src/platforms/tixcraft.py`）

此函式為 TixCraft 系平台的通用驗證表單處理器，流程如下：

1. **偵測輸入框** — 用 `document.querySelector(input_text_css)` 檢查輸入欄位是否存在
2. **比對現有值** — 若輸入框已有值且與目標答案相同，跳過填寫
3. **清空後填入** — 先 `input.value = ""`，再寫入答案，觸發 `input` 和 `change` 事件
4. **提交表單** — 根據 `submit_by_enter` 參數，以 Enter 鍵或點擊提交按鈕送出

### 答案來源優先順序

系統依以下順序嘗試取得答案（以拓元的 `nodriver_tixcraft_input_check_code()` 為例）：

1. **使用者提供的答案** — `util.get_answer_list_from_user_guess_string()` 把兩個來源合併成一份清單：
   - 設定中的「使用者自定字典」（`advanced.user_guess_string`），排在前面
   - 線上答案檔（`CONST_MAXBOT_ANSWER_ONLINE_FILE`，多開時每個實例各自一份），排在後面
2. **自動猜測** — 上一步沒有任何答案，且 `auto_guess_options` 啟用時，呼叫 `util.guess_tixcraft_question()` 或 `util.get_answer_list_from_question_string()` 從題目文字推導
3. **優惠代碼** — 拓元在前兩步都沒有答案、且題目看起來是在問序號或代碼時，改用 `advanced.discount_code`
4. **fail_list 過濾** — 從清單中取第一個不在 `fail_list` 內的答案；已失敗的答案不再重複使用

「使用者自定字典」在設定檔內的格式與關鍵字相同（每個答案加雙引號、以逗號分隔），設定介面則以分號分隔。

各平台的差異：全網的 `nodriver_fami_verify()` 只用使用者提供的答案，自動猜測尚未實作。

---

## 各平台表單填寫實作

| 平台 | 函式名稱 | 檔案 | 填寫內容 | 特殊機制 |
|------|----------|------|----------|----------|
| TixCraft | `nodriver_fill_verify_form` | `platforms/tixcraft.py` | 驗證問題答案 | 支援 Enter 鍵或按鈕提交 |
| TixCraft | `nodriver_tixcraft_keyin_captcha_code` | `platforms/tixcraft.py` | 圖形驗證碼 | OCR 辨識後填入 |
| KKTIX | `nodriver_kktix_reg_captcha` | `platforms/kktix.py` | 驗證問題答案 | 人類化延遲 0.3-1 秒，模擬逐字輸入 |
| iBon | `nodriver_ibon_verification_question`、`nodriver_ibon_fill_verify_form` | `platforms/ibon.py` | 驗證問題答案 | 支援雙輸入框模式（多題） |
| iBon | `nodriver_ibon_keyin_captcha_code` | `platforms/ibon.py` | 圖形驗證碼 | OCR 辨識後填入 |
| FamiTicket | `nodriver_fami_verify` | `platforms/famiticket.py` | 驗證問題答案 | 使用 `#verifyPrefAnswer` 選擇器 |
| KHAM | `nodriver_kham_keyin_captcha_code` | `platforms/kham.py` | 圖形驗證碼 | OCR 辨識後填入 |
| TicketPlus | `nodriver_ticketplus_account_auto_fill` | `platforms/ticketplus.py` | 登入帳號資訊 | 帳號密碼自動填入登入表單 |

---

## 平台關鍵差異

### KKTIX — 人類化填寫與 Angular 整合

KKTIX 的驗證問題出現在票種選擇頁面。填寫流程：

- 偵測 `div.custom-captcha-inner > div > div > input` 輸入框
- 模擬人類打字：逐字寫入 `input.value += answer[i]`，每字觸發 `input` 事件
- 填寫前加入 0.3-1 秒隨機延遲，填寫後 0.5-1.2 秒再點擊按鈕
- 問題文字寫入檔案（`write_question_to_file`），供使用者檢視

#### 會員序號的時序約束（`nodriver_kktix_order_member_code`）

限定資格票券的序號欄位（`input.member-code`）有兩個容易踩的限制：

- **必須在資格 radio 選定之後才填。** 序號欄位隸屬於某一個資格選項，
  選定之前填寫會寫到錯誤的（或不存在的）選項上。詳見 `19-purchase-qualification.md`。
- **必須繫結作用域。** 欄位位於各自的 `.ticket-unit` 內，
  全域 `document.querySelectorAll` 在多票種頁面會填到別的票種去。
  作法是先找出張數 > 0 的 ticket-unit 再查詢。

**值的來源限制**：取自 `advanced.discount_code`，且**所有欄位填同一個值**。
該設定同時服務三個用途（TicketPlus 折價碼、KKTIX 會員/資格序號、
TixCraft 家族驗證題的最終 fallback），目前沒有「不同欄位填不同序號」的機制。

### iBon — 雙輸入框模式（`nodriver_ibon_fill_verify_form`）

iBon 驗證表單可能同時出現兩個輸入框（例如同時填寫身分證與手機號碼）：

- 檢查 `form_input_count`，若為 2 且 `answer_list` 長度 >= 2，啟用多欄位模式
- 使用 `json.dumps()` 安全序列化答案避免 JS 注入
- 分別填入第一和第二個輸入框，觸發事件後點擊提交按鈕

### FamiTicket — 獨立驗證頁面（`nodriver_fami_verify`）

FamiTicket 的驗證問題出現在獨立頁面（非彈出視窗）：

- 選擇器為 `#verifyPrefAnswer`
- 填入答案後模擬 Enter 鍵提交，或直接 `form.submit()`
- 驗證成功判斷：等待 0.5 秒後檢查 `#verifyPrefAnswer` 是否仍存在
  - 仍存在 = 答案錯誤，加入 `fail_list`
  - 消失 = 驗證通過，頁面已跳轉

### TicketPlus — 登入表單自動填寫（`nodriver_ticketplus_account_auto_fill`）

TicketPlus 的表單填寫集中在登入階段而非購票階段：

- 從 `config_dict["accounts"]["ticketplus_account"]` 讀取帳號
- 先嘗試點擊全螢幕模式的登入按鈕，失敗則嘗試 RWD 模式
- 呼叫 `nodriver_ticketplus_account_sign_in()` 填入帳密
- 以模組的 `_state["signin_form_filled"]` 避免重複填寫（不是全域變數；離開遠大網站後會重設）

---

## 問題文字紀錄機制

拓元、KKTIX、ibon 的驗證問題文字會透過 `write_question_to_file()`（`src/nodriver_common.py`）寫入檔案，讓使用者能在外部檢視目前題目：

- 呼叫 `util.write_string_to_file(target_path, question_text)` 寫入磁碟
- 搭配 `auto_guess_options` 設定自動推論答案

其他平台（全網、寬宏、HKTicketing 等）不寫入這個檔案。

---

## 成功標準

**SC-008: 表單填寫成功率** >= 95%
- 系統正確填寫表單欄位的次數 / 總嘗試次數

---

## 相關功能需求

| FR 編號 | 功能名稱 | 狀態 |
|---------|---------|------|
| FR-035 | 驗證問題自動填寫 | 實作 |
| FR-036 | 表單驗證 | 實作 |

---

## 故障排除

### 反覆送出相同的錯誤答案

**症狀**：驗證問題一直送出同一個錯誤答案
**原因**：送出失敗的答案沒有被記進 `fail_list`，下一輪又被選中
**解法**：確認該平台的驗證函式會把送出失敗的答案加入 `fail_list`。處理驗證問題的平台都維護這份清單，已失敗的答案不會再用；所有答案用完後程式不再填入，等待使用者介入

### 填入值後送出，平台回報欄位為空

**症狀**：輸入框的值已經設定，送出後平台卻回報欄位是空的
**原因**：只改了輸入框的 `value`，沒有觸發前端框架監聽的事件，框架內部的資料沒有更新
**解法**：填入值後觸發 `input` 與 `change` 事件。KKTIX 另外需要 `blur` 事件與 Angular 的 `$apply()`。優先使用 `nodriver_common.CONST_NATIVE_INPUT_SETTER_JS`，不要自己重寫

### 選擇器找不到目標欄位

**症狀**：查詢表單欄位時找不到元素
**原因**：欄位是頁面動態產生的，查詢當下還沒出現
**解法**：使用 `tab.wait_for()` 或 `setInterval` 輪詢，等欄位出現後再操作

---

## 相關文件

- [Stage 7: 驗證碼處理](07-captcha-handling.md) — 說明各平台驗證碼的自動處理方式與相關設定
- [機制 19：購票資格（跨階段）](19-purchase-qualification.md) — KKTIX 限定身分票券的資格選擇機制——三種 `oq.type` 的 DOM 判定、資格區塊隨票數動態插入的時序、radio 與序號的填寫順序，以及 #377 / #375 死結的成因
- [機制 09：同意條款 (Stage 9)](09-terms-agreement.md) — 說明搶票系統的條款同意機制、自動勾選策略與各平台差異
