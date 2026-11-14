# 平台實作參考：KHAM

**文件說明**：KHAM (寬宏售票) 平台的實作參考，涵蓋 ASP.NET 傳統架構、OCR 驗證碼、座點陣圖選擇、實名驗證等技術重點。
**最後更新**：2026-11-13

> **閱讀方式**：本文件只說明流程、設計原因與容易踩到的陷阱，並指出負責的函式。
> 實際的選擇器、等待時間與判斷條件以 `src/platforms/kham.py` 內對應函式為準，本文件不複製程式碼，避免兩邊不一致。

---

## 平台概述

**平台名稱**：KHAM (寬宏售票)
**關聯網站**：
- `kham.com.tw` - 主站
- `ticket.com.tw` - 年代售票（共用同一套系統，部分函式有 `nodriver_ticket_*` 專用版本）
- `tickets.udnfunlife.com` - UDN 售票網（部分函式有 `nodriver_udn_*` 專用版本）

**市場地位**：台灣主要票務平台之一
**主要業務**：演唱會、藝文活動、運動賽事
**完成度**：90% ✅
**難度級別**：⭐⭐⭐ (高)

---

## 平台特性

### 核心特點
✅ **優勢**：
- ASP.NET 傳統架構，頁面結構穩定
- 完整的座點陣圖選擇支援
- OCR 驗證碼辨識成功率高
- 支援多種購票流程（一般/座點陣圖）

⚠️ **挑戰**：
- 多種頁面型別（UTK0201/UTK0202/UTK0203/UTK0204/UTK0205）
- 實名驗證對話方塊處理
- 座點陣圖互動
- 舊版 ASP.NET 表單提交機制
- 三個網站共用模組，但登入頁、選位按鈕、彈窗的寫法各有差異

### 特殊機制

1. **多頁面型別**
   - `UTK0201_.aspx` - 產品頁面（直接購買）
   - `UTK0201_00.aspx` - 日期選擇頁面
   - `UTK0202_.aspx` - 票種／票數設定頁面
   - `UTK0203_.aspx` - 場次選擇頁面（UDN 專用）
   - `UTK0204_.aspx` - 區域選擇與座點陣圖同頁（UDN 專用）
   - `UTK0205_.aspx` - 座點陣圖選擇頁面

2. **實名驗證對話方塊**
   - 偵測到實名制提示時自動按下確定

3. **座點陣圖選擇**（UTK0205）
   - 票種選擇、座位選擇、驗證碼、送出

4. **OCR 驗證碼**
   - 圖形驗證碼辨識
   - 辨識結果長度不對時換一張圖

---

## 核心函式索引

所有函式都在 `src/platforms/kham.py`；找函式請直接搜尋名稱。

| 階段 | 函式名稱 | 說明 |
|------|---------|------|
| Main | `nodriver_kham_main()` | 主控制流程（URL 路由），三個網站共用 |
| Stage 2 | `nodriver_kham_login()` | 寬宏、UDN 帳號登入（含 OCR）|
| Stage 2 | `nodriver_ticket_login()` | 年代售票帳號登入 |
| Stage 3 | `nodriver_kham_product()` | 日期選擇頁的進入點，呼叫日期自動選擇 |
| Stage 4 | `nodriver_kham_date_auto_select()` | 日期自動選擇（含群組項目頁）|
| Stage 5 | `nodriver_kham_area_auto_select()` | 區域自動選擇 |
| Stage 5 | `nodriver_kham_seat_type_auto_select()` | 座點陣圖頁的票種選擇 |
| Stage 5 | `nodriver_kham_seat_auto_select()` | 座點陣圖頁的座位選擇 |
| Stage 5 | `nodriver_kham_seat_main()` | 座點陣圖頁主流程（寬宏、UDN 的 UTK0205）|
| Stage 5 | `nodriver_ticket_seat_main()` | 年代售票的座點陣圖頁主流程 |
| Stage 5 | `nodriver_udn_seat_main()` | UDN UTK0204 同頁座點陣圖主流程 |
| Stage 5 | `nodriver_kham_handle_seat_unavailable()` | 座點陣圖沒有可選座位時的處理 |
| Stage 6 | `nodriver_kham_performance()` | 區域選擇加票數設定 |
| Stage 7 | `nodriver_kham_captcha()` | 驗證碼主流程（含重試迴圈）|
| Stage 7 | `nodriver_kham_auto_ocr()` | 取圖、辨識、填入的單次流程 |
| Stage 7 | `nodriver_kham_keyin_captcha_code()` | 驗證碼輸入 |
| Stage 7 | `nodriver_kham_refresh_captcha()` | 換一張驗證碼圖片 |
| Stage 7 | `nodriver_kham_check_captcha_text_error()` | 驗證碼錯誤偵測 |
| Stage 9 | `nodriver_kham_check_realname_dialog()` | 實名驗證對話方塊 |
| Stage 10 | `nodriver_kham_go_buy_redirect()` | 點選購買按鈕 |
| Util | `nodriver_kham_allow_not_adjacent_seat()` | 允許非相鄰座位（年代版為 `nodriver_ticket_allow_not_adjacent_seat()`）|
| Util | `nodriver_kham_switch_to_auto_seat()` | 切換到系統選位（年代版為 `nodriver_ticket_switch_to_auto_seat()`）|
| Util | `nodriver_ticket_close_dialog_with_retry()` | 年代售票關閉彈窗（含重試）|

共用函式（不在 `kham.py`）：

| 函式名稱 | 位置 | 說明 |
|---------|------|------|
| `nodriver_get_captcha_image_from_dom_snapshot()` | `src/nodriver_common.py` | 用 DOM 快照取得驗證碼圖片，與 ibon 共用 |
| `check_and_handle_pause()` | `src/nodriver_common.py` | 暫停檢查 |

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
| 非 UTK0202 的 `*.aspx?performance_id=&product_id=` | 區域頁（含實體票 `UTK0201_000`）| 切換系統選位、`nodriver_kham_performance()`、售完節流（#357）|
| `utk0202_.aspx?performance_id=&activity_group_id=` | 群組福利券票種頁 | 票種選擇加 `nodriver_kham_captcha()`（以檔名 `utk0202` 區分，#357）|
| `*.aspx?performance_id=&performance_price_area_id=` | 票數設定 | 票數、`nodriver_kham_captcha()`、送單 |
| `utk0203_.aspx?product_id=` | UDN 場次選擇 | UDN 專用流程 |
| UDN 的 `*.aspx?performance_id=&product_id=`（無 `performance_price_area_id`）| UDN 區域選擇（UTK0204）| `nodriver_kham_performance()` 加 `nodriver_udn_seat_main()` |
| `utk0222_02.aspx` | UDN 快速購買 | UDN 專用流程 |
| `utk0205`（寬宏、UDN）| 座點陣圖 | `nodriver_kham_seat_main()` |
| `utk0205`（年代）| 座點陣圖 | `nodriver_ticket_seat_main()` |
| `/utk02/utk0206_.aspx` | 結帳頁 | 送單後確認、通知 |

---

## 特殊設計 1: 座點陣圖選擇（UTK0205）

### 流程

負責函式：`nodriver_kham_seat_main()`

1. **重複選位檢查**：頁面上已選的座位數達到購買張數時跳過選位、直接送出，避免重複點選
2. **票種選擇**：`nodriver_kham_seat_type_auto_select()`
3. **座位選擇**：`nodriver_kham_seat_auto_select()`
4. **驗證碼**：有開啟「OCR 驗證碼」時呼叫 `nodriver_kham_captcha()`
5. **送出**：呼叫頁面本身的 `addShoppingCart()`，再處理送出後的對話方塊

### 注意事項

- **切換「系統自動選位」不在這個函式裡。** `nodriver_kham_switch_to_auto_seat()` 是在 `nodriver_kham_main()` 的區域頁分支呼叫（進入座點陣圖頁之前），年代售票則改呼叫 `nodriver_ticket_switch_to_auto_seat()`。
- **沒有可選座位時不會直接重新整理。** 票種已選到、座點陣圖也載入完成卻選不到座位時，交給 `nodriver_kham_handle_seat_unavailable()` 處理。
- **年代售票走另一個主函式** `nodriver_ticket_seat_main()`；UDN 的 UTK0204 是區域選擇與座點陣圖同頁，走 `nodriver_udn_seat_main()`。修改選位邏輯前先確認改的是哪一個網站的版本。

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

## 設定範例

帳號密碼在設定介面的帳號區塊填寫，存放於 `accounts.*`。三個網站各用各的帳號：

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
  "advanced": {
    "verbose": true
  }
}
```

| 網站 | 帳號 | 密碼 |
|------|------|------|
| 寬宏 | `accounts.kham_account` | `accounts.kham_password` |
| 年代售票 | `accounts.ticket_account` | `accounts.ticket_password` |
| UDN 售票網 | `accounts.udn_account` | `accounts.udn_password` |

---

## 常見問題與解決方案

### Q1: 驗證碼一直失敗？

**A**: 可能是 OCR 辨識率問題。

**解決方案**：
1. 確認 ddddocr 已正確安裝
2. 檢查驗證碼圖片是否正常載入
3. 啟用 `verbose` 檢視 OCR 結果（記錄標籤 `[KHAM OCR]`）

### Q2: 座點陣圖無法選擇？

**A**: 可能是票種未正確選擇。

**檢查項目**：
1. 確認 `area_keyword` 包含正確的票種名稱
2. 檢查是否已切換到「系統自動選位」
3. 檢視記錄中的選擇結果

### Q3: 實名驗證對話方塊無法關閉？

**A**: 對話方塊的結構可能已變更。

**解決方案**：
1. 啟用 `verbose` 模式檢視對話方塊內容
2. 手動確認對話方塊的 HTML 結構
3. 對照 `nodriver_kham_check_realname_dialog()` 內的選擇器並回報

---

## 功能與負責函式對照

選擇器會隨網站改版變動，這裡只列出「哪個功能由哪個函式負責」，選擇器請直接看函式內容。

| 功能 | 負責函式 | 備註 |
|------|---------|------|
| 日期／場次列 | `nodriver_kham_date_auto_select()` | 先以關鍵字與排除關鍵字過濾每一列，再點列內按鈕。舊做法直接找購買按鈕，是 #357 的根因，已移除 |
| 區域列 | `nodriver_kham_area_auto_select()` | |
| 座點陣圖票種 | `nodriver_kham_seat_type_auto_select()` | 年代版為 `nodriver_ticket_seat_type_auto_select()` |
| 座點陣圖座位 | `nodriver_kham_seat_auto_select()` | 年代版為 `nodriver_ticket_seat_auto_select()`，UDN 版為 `nodriver_udn_seat_auto_select()` |
| 驗證碼圖片 | `nodriver_get_captcha_image_from_dom_snapshot()` | 在 `nodriver_common.py` |
| 驗證碼換圖 | `nodriver_kham_refresh_captcha()` | |
| 驗證碼輸入 | `nodriver_kham_keyin_captcha_code()` | 依序嘗試多個輸入框選擇器 |
| 票數設定 | `nodriver_kham_performance()` | |
| 系統選位切換 | `nodriver_kham_switch_to_auto_seat()` | |
| 加入購物車 | `nodriver_kham_seat_main()` | 優先直接呼叫頁面的 `addShoppingCart()` |
| 實名對話方塊 | `nodriver_kham_check_realname_dialog()` | jQuery UI 對話方塊 |

---

## 相關文件

- 📋 [Stage 7: 驗證碼處理機制](../../03-mechanisms/07-captcha-handling.md) - OCR 驗證碼詳解
- 📋 [Stage 5: 區域選擇機制](../../03-mechanisms/05-area-selection.md) - 座點陣圖處理
- 🏗️ [程式碼結構分析](../../02-development/structure.md) - KHAM 函式索引
- 📖 [12-Stage 標準](../../02-development/ticket_automation_standard.md) - 完整流程規範

---

## 版本歷史

| 版本 | 日期 | 變更內容 |
|------|------|---------|
| v1.0 | 2024 | 初版：基本功能支援 |
| v1.1 | 2025-08 | 座點陣圖選擇支援 |
| v1.2 | 2025-10 | OCR 驗證碼最佳化 |
| v1.3 | 2025-12 | UTK0205 座點陣圖完整支援 |
| v1.4 | 2026-06 | #357 群組活動修復：041 群組項目改走 date_auto_select、以檔名區分 UTK0201_000/UTK0202、售完節流；索引對齊 platforms/kham.py |
| **v1.5** | **2026-11** | **文件改為指向函式：移除程式碼片段、選擇器表與行號；設定範例改用 `accounts.*`；驗證碼、實名對話方塊、系統選位切換的說明對齊現行程式** |
