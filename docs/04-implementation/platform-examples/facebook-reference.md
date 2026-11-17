# 平台實作參考：Facebook（登入輔助模組）

**文件說明**：Facebook 登入輔助模組的實作參考，說明何時觸發、自動填入帳密的流程與已知限制。
**最後更新**：2026-11-17

> **閱讀方式**：本文件只說明流程、設計原因與容易踩到的陷阱，並指出負責的函式。
> 實際的選擇器、等待時間與判斷條件以 `src/platforms/facebook.py` 內對應函式為準，本文件不複製程式碼，避免兩邊不一致。

---

## 平台概述

**模組名稱**：Facebook 登入輔助
**觸發網址**：`https://www.facebook.com/login.php?` 開頭的頁面
**角色**：輔助模組，非獨立票務平台
**主要功能**：瀏覽器被導到 Facebook 登入頁時，自動填入帳號密碼並送出
**實作狀態**：登入輔助模組，只負責階段 2（身分認證），已實作
**難度級別**：低

---

## 模組特性

### 核心特點
✅ **優勢**：
- 極簡實作，只有 2 個函式，沒有模組狀態
- 自動填入 Facebook 帳號與密碼
- 填完密碼後送出 Enter 鍵
- 登入之後的轉跳由 Facebook 與原本的售票網站處理，本模組不介入

⚠️ **限制**：
- 不處理 Facebook 雙重驗證（2FA）
- 不處理安全警告頁面
- 只在網址以 `https://www.facebook.com/login.php?` 開頭時觸發，其他 Facebook 網址（含不帶 `?` 的登入頁）不處理
- 沒有防重入狀態，也不檢查登入是否成功

### 運作機制

本模組不綁定特定售票平台。不論從哪個網站被導過來，只要目前分頁的網址符合觸發條件，主迴圈就會呼叫本模組。

---

## 核心函式索引

所有函式都在 `src/platforms/facebook.py`；找函式請直接搜尋名稱。

| 階段 | 函式名稱 | 說明 |
|------|---------|------|
| Main | `nodriver_facebook_main()` | 進入點：讀取帳號密碼，帳號長度足夠才呼叫登入 |
| Stage 2 | `nodriver_facebook_login()` | 填入帳號、密碼並送出 Enter |

---

## URL 路由表

Facebook 的判斷寫在 `src/nodriver_tixcraft.py` 的 `main()` 分派區段最後一項，比對方式是「網址開頭相同」，不是「網址包含」。

| URL 模式 | 頁面型別 | 處理方式 |
|---------|---------|---------|
| 以 `https://www.facebook.com/login.php?` 開頭 | Facebook 登入頁 | `nodriver_facebook_main()` |
| 其他 Facebook 網址 | - | 不處理 |

同一段判斷也用在 `describe_route()`，用來在記錄中印出目前網址會交給哪個函式。

---

## 特殊設計 1: 自動登入

### 流程

1. **讀取設定**：`nodriver_facebook_main()` 讀取 `accounts.facebook_account` 與 `accounts.facebook_password`，去掉前後空白
2. **長度檢查**：帳號長度大於 4 個字元才繼續；否則什麼都不做
3. **填帳號**：`nodriver_facebook_login()` 找到帳號欄位後輸入帳號
4. **填密碼並送出**：找到密碼欄位後輸入密碼，接著以 CDP 送出 Enter 的按下與放開事件
5. **等待**：送出後等待 2 秒再返回主迴圈

### 注意事項

- **沒有防重入狀態。** 模組沒有 `_state`，主迴圈每一輪只要網址還停在登入頁就會再呼叫一次。輸入帳號前也不會先清空欄位，所以登入沒有成功（密碼錯誤、跳出驗證）而頁面仍停在同一個網址時，帳號密碼會被重複輸入並重複送出。修改這個模組時應優先補上防重入與重試上限。
- **只檢查帳號長度。** 密碼沒有長度檢查，密碼留空時仍會輸入空字串並送出 Enter。
- **欄位找不到時只印訊息。** 找不到帳號欄位會印出 `[FACEBOOK] account input not found` 後繼續找密碼欄位；找不到密碼欄位則不會送出 Enter。兩則訊息都是直接印出，不受「輸出除錯訊息」開關控制。
- **不驗證結果。** 送出後不檢查是否登入成功；是否離開登入頁，由主迴圈下一輪的網址判斷決定。
- **等待期間不檢查暫停。** 送出後的 2 秒等待用的是 `asyncio.sleep()`，使用者在這 2 秒內按暫停要等它結束才生效。
- **與「擋掉 Facebook 連線」互斥。** 進階設定的「擋掉 Facebook 連線」（`advanced.block_facebook_network`）開啟時，`nodrver_block_urls()` 會把 `*facebook.com/*` 加入封鎖清單，Facebook 登入頁的網址也符合這個樣式。需要用 Facebook 登入時請保持關閉。

---

## 12 階段實作摘要

| 階段 | 名稱 | 狀態 | 說明 |
|------|------|------|------|
| 1 | 環境初始化 | 不適用 | 由主平台處理 |
| 2 | 身分認證 | 已實作 | 帳密自動填入 + Enter 送出 |
| 3 | 頁面監控 | 不適用 | 由主平台處理 |
| 4 | 日期選擇 | 不適用 | 非票務平台 |
| 5 | 區域選擇 | 不適用 | 非票務平台 |
| 6 | 票數設定 | 不適用 | 非票務平台 |
| 7 | 驗證碼處理 | 不適用 | 非票務平台 |
| 8 | 表單填寫 | 不適用 | 非票務平台 |
| 9 | 同意條款 | 不適用 | 非票務平台 |
| 10 | 訂單送出 | 不適用 | 非票務平台 |
| 11 | 排隊與付款 | 不適用 | 非票務平台 |
| 12 | 錯誤處理 | 不適用 | 非票務平台 |

**備註**：此模組為登入輔助，12 階段標準不完全適用。僅 Stage 2（身分認證）為本模組職責。

---

## 設定範例

帳號密碼在設定介面「自動填表單」分頁的「Facebook」列填寫（帳號、密碼兩個欄位），存放於 `accounts.*`：

```json
{
  "accounts": {
    "facebook_account": "your_email@example.com",
    "facebook_password": "your_password"
  }
}
```

| 設定介面欄位 | 設定鍵 | 說明 |
|-------------|--------|------|
| Facebook → 帳號 | `accounts.facebook_account` | 長度需大於 4 個字元才會啟用自動登入；留空即停用本模組 |
| Facebook → 密碼 | `accounts.facebook_password` | 沒有長度檢查 |

**安全提醒**：Facebook 帳密儲存於本機 `settings.json`，請確保該檔案不被提交至版本控制。

---

## 功能與負責函式對照

選擇器會隨網站改版變動，這裡只列出「哪個功能由哪個函式負責」，選擇器請直接看函式內容。

| 功能 | 負責函式 | 備註 |
|------|---------|------|
| 判斷是否為 Facebook 登入頁 | `main()` | 在 `src/nodriver_tixcraft.py`，以網址開頭比對 |
| 讀取帳密、判斷是否啟用 | `nodriver_facebook_main()` | 帳號長度大於 4 個字元才啟用 |
| 帳號欄位輸入 | `nodriver_facebook_login()` | 輸入前不清空欄位 |
| 密碼欄位輸入與送出 | `nodriver_facebook_login()` | 以 CDP 鍵盤事件送出 Enter |
| 封鎖 Facebook 連線 | `nodrver_block_urls()` | 在 `src/nodriver_tixcraft.py`，與本模組互斥 |

---

## 故障排除

### 登入送出後停在 Facebook 的驗證頁面

**症狀**：自動登入送出後，畫面停在 Facebook 要求輸入驗證碼的頁面
**原因**：帳號啟用了雙重驗證（2FA），本模組不處理
**解法**：手動輸入驗證碼。建議搶票前先在同一個瀏覽器手動完成 Facebook 登入

### Facebook 顯示安全警告

**症狀**：Facebook 顯示安全警告頁面，登入沒有繼續
**原因**：本模組不處理安全警告頁面
**解法**：搶票前先在同一個瀏覽器手動登入一次 Facebook

### 到了 Facebook 登入頁卻沒有自動填入

**症狀**：畫面已經是 Facebook 登入頁，帳號密碼欄位沒有被填入
**原因**：`nodriver_facebook_main()` 的觸發條件沒有成立，或 `nodriver_facebook_login()` 找不到輸入欄位
**解法**：
1. 確認「Facebook」列的帳號已填寫，且長度大於 4 個字元
2. 確認網址以 `https://www.facebook.com/login.php?` 開頭（其他形式的登入網址不會觸發）
3. 確認進階設定的「擋掉 Facebook 連線」為關閉
4. 檢查主控台是否出現 `[FACEBOOK] account input not found` 或 `[FACEBOOK] password input not found`，出現代表頁面欄位已改版，請對照 `nodriver_facebook_login()` 內的選擇器並回報

### 帳號欄位被重複輸入好幾次

**症狀**：帳號欄位裡同一個帳號被輸入好幾次，並重複送出
**原因**：模組沒有防重入狀態（見特殊設計 1 的注意事項），登入沒有成功、頁面仍停在登入頁時就會發生
**解法**：手動完成登入，或先清空「Facebook」列的帳號讓模組停用

---

## 相關文件

- [機制 02：身份認證 (Stage 2)](../../03-mechanisms/02-authentication.md) — 各平台登入方式
- [搶票自動化標準功能定義](../../02-development/ticket_automation_standard.md) — 完整流程規範
- [函式結構分析與平台索引](../../02-development/structure.md) — 函式索引
