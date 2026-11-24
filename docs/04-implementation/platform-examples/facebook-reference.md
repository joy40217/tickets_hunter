# 平台實作參考：Facebook（登入輔助模組）

**文件說明**：Facebook 登入輔助模組的實作參考，說明何時觸發、自動填入帳密的流程與已知限制。
**最後更新**：2026-11-25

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
- 極簡實作，只有 2 個函式；模組狀態只記錄嘗試次數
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
| Main | `nodriver_facebook_main()` | 進入點：讀取帳號密碼、限制嘗試次數，條件符合才呼叫登入 |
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
2. **條件檢查**：帳號長度大於 4 個字元才繼續；密碼空白時不自動登入，只提示一次請使用者手動登入
3. **次數限制**：同一段時間內最多嘗試 2 次，兩次之間至少隔 10 秒；距離上次嘗試超過 10 分鐘才重新計算。用完次數後提示一次請使用者手動登入
4. **填入帳密**：`nodriver_facebook_login()` 以共用的原生 setter 直接設定帳號與密碼欄位的值，會取代欄位原有的內容；任一欄位找不到或填入失敗就不送出
5. **送出並等待**：以 CDP 送出 Enter 的按下與放開事件，再等待 2 秒（期間可暫停）

### 注意事項

- **為什麼限制次數。** 主迴圈每一輪只要網址還停在登入頁就會呼叫一次；登入失敗（密碼錯誤、跳出驗證）時重複送出，可能讓 Facebook 暫時鎖住帳號。次數與間隔寫在模組開頭的常數。
- **欄位找不到時不送出。** 只要帳號或密碼欄位任一個找不到，就不按 Enter，訊息 `[FACEBOOK LOGIN] account or password input not found` 只在開啟「輸出除錯訊息」時顯示。
- **不驗證結果。** 送出後不檢查是否登入成功；是否離開登入頁，由主迴圈下一輪的網址判斷決定。仍停在登入頁時，等 10 秒後才會嘗試第二次。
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
| Facebook → 密碼 | `accounts.facebook_password` | 空白時不自動登入 |

**安全提醒**：Facebook 帳密儲存於本機 `settings.json`，請確保該檔案不被提交至版本控制。

---

## 功能與負責函式對照

選擇器會隨網站改版變動，這裡只列出「哪個功能由哪個函式負責」，選擇器請直接看函式內容。

| 功能 | 負責函式 | 備註 |
|------|---------|------|
| 判斷是否為 Facebook 登入頁 | `main()` | 在 `src/nodriver_tixcraft.py`，以網址開頭比對 |
| 讀取帳密、判斷是否啟用 | `nodriver_facebook_main()` | 帳號長度大於 4 個字元才啟用 |
| 帳號、密碼欄位填入 | `nodriver_facebook_login()` | 以共用的原生 setter 設定，取代欄位原有內容 |
| 送出 | `nodriver_facebook_login()` | 以 CDP 鍵盤事件送出 Enter |
| 嘗試次數限制 | `nodriver_facebook_main()` | 最多 2 次、間隔至少 10 秒 |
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
4. 開啟「輸出除錯訊息」，檢查是否出現 `[FACEBOOK LOGIN] account or password input not found`，出現代表頁面欄位已改版，請對照 `nodriver_facebook_login()` 內的選擇器並回報
5. 確認「Facebook」列的密碼已填寫；密碼空白時只會提示手動登入
6. 已經嘗試過 2 次時不會再自動登入，見下一節

### 提示「Facebook login did not succeed after 2 tries」

**症狀**：出現這則警告後，停在 Facebook 登入頁不再自動填入
**原因**：已經自動送出 2 次仍停在登入頁，為了避免帳號被鎖，模組不再嘗試
**解法**：手動完成登入；確認「Facebook」列的帳密正確。距離上次嘗試超過 10 分鐘後，再到登入頁會重新計算次數

---

## 相關文件

- [機制 02：身份認證 (Stage 2)](../../03-mechanisms/02-authentication.md) — 各平台登入方式
- [搶票自動化標準功能定義](../../02-development/ticket_automation_standard.md) — 完整流程規範
- [函式結構分析與平台索引](../../02-development/structure.md) — 函式索引
