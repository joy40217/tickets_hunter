# 機制 09：同意條款 (Stage 9)

**文件說明**：說明搶票系統的條款同意機制、自動勾選策略與各平台差異
**最後更新**：2026-11-25

---

## 概述

在送出訂單前，大多數平台都要求使用者同意服務條款。系統需要自動偵測並勾選這些條款 checkbox，以確保訂單可以成功送出。

**核心目標**：自動偵測並勾選所有必要的條款 checkbox，確保訂單提交不被阻擋。

**優先度**：🟡 P2 - 法律合規性重要

---

## 核心實作：Checkbox 勾選工具函式

系統提供三個層級的 checkbox 勾選函式，各平台依需求選用：

### `nodriver_check_checkbox()`（`src/nodriver_common.py`）

通用版本，每一次嘗試都交給下面的 `nodriver_check_checkbox_enhanced()` 處理：

1. **尋找目標 checkbox** — 使用 `document.querySelector(selector)`，**只取第一個符合的元素**
2. **檢查勾選狀態** — 若 `checkbox.checked` 為 true，直接回傳成功
3. **嘗試點擊** — 呼叫 `checkbox.click()` 後重新讀取 `checked`；點擊被頁面攔下、沒有變成已勾選時，直接設定 `checked = true` 並觸發 `change` 事件
4. **重試** — 沒有勾選成功時稍等再試，預設最多 2 次

注意事項：

- **這個函式不會勾選「所有」符合的 checkbox，也沒有過濾「記住密碼」之類的欄位。** 傳入的選擇器要夠精確，確保第一個符合的就是條款 checkbox；不要傳 `input[type="checkbox"]` 這種通用選擇器。
- 頁面上有多個需要勾選的 checkbox 時，選擇器加上 `:not(:checked)` 並重複呼叫，每次會處理下一個還沒勾選的。
- 選擇器以 `json.dumps` 轉成腳本的字串常值，含引號也能正確傳入。

### `nodriver_check_checkbox_enhanced()`（`src/nodriver_common.py`）

增強版本，專為 TixCraft 設計，使用精確的 CSS 選擇器（如 `#TicketForm_agree`）定位單一 checkbox，配合 DebugLogger 輸出操作結果。

`click()` 在 checkbox 上不會丟出例外，所以它在點擊後**重新讀取 `checked`**；沒有變成已勾選時，才直接設定 `checked = true` 並觸發 `change` 事件。記錄會寫出是哪一種方式成功（原本已勾選、點擊、強制設定）或失敗原因。通用版本只是在外面加上重試。

### `nodriver_force_check_checkbox()`（`src/nodriver_common.py`）

強制版本，接受已取得的 checkbox 元素物件，直接操作而非透過選擇器尋找。用於需要精確控制目標元素的情境。

---

## 各平台條款同意實作

| 平台 | 函式名稱 | 檔案 | 選擇器 / 方式 | 特殊邏輯 |
|------|----------|------|--------------|----------|
| TixCraft | `nodriver_tixcraft_ticket_main_agree` | `platforms/tixcraft.py` | `#TicketForm_agree` | 最多重試 3 次，使用 enhanced 版本 |
| KKTIX | 在 `nodriver_kktix_main` 的購票頁分支內 | `platforms/kktix.py` | `#person_agree_terms:not(:checked)` | 與確認訂單按鈕分開處理；頁面上有這個 checkbox 才勾 |
| iBon | `nodriver_ibon_ticket_agree` | `platforms/ibon.py` | `#agreen` | 最多重試 3 次 |
| iBon (不相鄰座位) | `nodriver_ibon_allow_not_adjacent_seat` | `platforms/ibon.py` | `div.not-consecutive input[type="checkbox"]` | 允許不相鄰座位的額外 checkbox |
| TicketPlus | `nodriver_ticketplus_ticket_agree` | `platforms/ticketplus.py` | 走訪 `input[type="checkbox"]` | 只勾標籤文字像條款的；加購、捐款、行銷訂閱略過；支援 JS fallback |
| TicketPlus (實名制) | `nodriver_ticketplus_accept_realname_card` | `platforms/ticketplus.py` | `div.v-dialog button.primary` | 彈出視窗按鈕點擊 |
| FamiTicket | 整合於 `nodriver_fami_ticket_select` | `platforms/famiticket.py` | `.ts-note__check` | 勾選兩個注意事項 checkbox |
| FunOne | `nodriver_funone_ticket_agree` | `platforms/funone.py` | 自訂 `.checkbox_block` | 支援自訂 div checkbox 和標準 input checkbox |

---

## 平台關鍵差異

### TixCraft — 簡單精確勾選（`nodriver_tixcraft_ticket_main_agree`）

TixCraft 的條款 checkbox 使用固定 ID `#TicketForm_agree`，是最單純的實作：

- 使用 `nodriver_check_checkbox_enhanced()` 精確定位
- 最多重試 3 次，失敗時記錄警告
- 在 `nodriver_tixcraft_ticket_main()` 中，不論票數是否已設定都會呼叫此函式，確保 checkbox 一定被勾選

### KKTIX — 條款與確認按鈕分開（`nodriver_kktix_main`）

KKTIX 的條款勾選**不在** `nodriver_kktix_confirm_order_button()` 內，那個函式只負責點確認訂單按鈕。

- 條款在 `nodriver_kktix_main()` 處理購票頁（`/registrations/new`）時勾選，位置在選票與按下一步之前。
- KKTIX 已於 2026-10 移除這個 checkbox。程式先查詢 `#person_agree_terms:not(:checked)` 是否存在，存在才呼叫 `nodriver_check_checkbox()`，避免在沒有這個欄位的頁面上每一輪都白等重試。
- 判斷「是否可以按下一步」時，找不到這個 checkbox 視為已同意。

### TicketPlus — 走訪、過濾 + JS Fallback（`nodriver_ticketplus_ticket_agree`）

TicketPlus 的條款 checkbox 沒有固定選擇器，系統走訪頁面上所有 `input[type="checkbox"]`，**但不是全部勾選**：

- 先取得每個 checkbox 的標籤文字，交給 `_is_terms_checkbox_label()` 判斷：
  - 文字含有 `CONST_TICKETPLUS_AGREE_EXCLUDE_KEYWORDS`（行銷、電子報、訂閱、捐贈、加購等）→ 略過
  - 文字含有 `CONST_TICKETPLUS_AGREE_KEYWORDS`（同意、條款、須知等）→ 視為條款
  - 取不到標籤文字 → 略過，不猜
- 逐一檢查 `el.checked` 狀態
- 未勾選時先嘗試 `checkbox.click()`（ZenDriver 原生點擊）
- 若點擊後仍未勾選，fallback 至 JavaScript：設定 `checkbox.checked = true` 並觸發 `change` 事件
- 額外處理實名制彈出視窗（`nodriver_ticketplus_accept_realname_card`）

### FunOne — 自訂 Checkbox 元件（`nodriver_funone_ticket_agree`）

FunOne 不使用標準 `<input type="checkbox">`，而是自訂 `<div class="checkbox">` 元件：

- 先搜尋 `.checkbox_block .checkbox` 或 `div.checkbox` 元素
- 勾選狀態由父元素的 `active` class 決定，而非 `checked` 屬性
- 若自訂 checkbox 找不到，fallback 至標準 `input[type="checkbox"]`
- 標準 checkbox 需檢查附近文字是否包含「同意」、「條款」、「agree」、「terms」等關鍵字，避免勾選無關 checkbox

### iBon — 不相鄰座位同意（`nodriver_ibon_allow_not_adjacent_seat`）

iBon 除了基本條款同意外，還有「允許不相鄰座位」的特殊 checkbox：

- 選擇器為 `div.not-consecutive > div.custom-control > span > input[type="checkbox"]:not(:checked)`
- 使用 `:not(:checked)` 偽類確保只操作未勾選的 checkbox
- 最多重試 3 次

基本條款的 `nodriver_ibon_ticket_agree()` 則直接用 `#agreen`，沒有加 `:not(:checked)`；已勾選時函式會直接回報成功。

### FamiTicket — 整合於票種選擇流程（`nodriver_fami_ticket_select`）

FamiTicket 的條款勾選不是獨立階段，而是整合在 `nodriver_fami_ticket_select()` 中：

- 票數選擇後、提交前，一次勾選所有 `.ts-note__check` checkbox
- 使用 JavaScript 走訪並呼叫 `cb.click()`

---

## 共通設計模式

### 重試機制

TixCraft 和 iBon 都採用最多 3 次的重試迴圈：

```
for i in range(3):
    is_finish = await nodriver_check_checkbox(...)
    if is_finish:
        break
```

這是因為 checkbox 可能在第一次點擊時因頁面動畫或 JavaScript 攔截而失敗。

### 避免勾到不相干的 checkbox

共用的 `nodriver_check_checkbox()` **沒有**內建「記住密碼」或其他過濾，避免誤勾要靠呼叫端：

- 能用固定 ID 就用固定 ID（拓元 `#TicketForm_agree`、ibon `#agreen`、KKTIX `#person_agree_terms`）。
- 沒有固定選擇器、必須走訪所有 checkbox 時，依標籤文字判斷是不是條款，並明確排除行銷、訂閱、加購、捐款（遠大的 `_is_terms_checkbox_label()`；FunOne 檢查附近文字）。
- 無法確認 checkbox 的身分時不要勾。

### JS Fallback 策略

勾選函式採用兩層策略：
1. 先嘗試 `checkbox.click()` — 模擬真實使用者行為
2. 沒有生效時直接設定 `checkbox.checked = true` — 繞過可能的點擊攔截

`click()` 在 checkbox 上不會丟出例外，所以「有沒有生效」要靠重新讀取 `checked` 判斷，不能靠 `try/except`。`nodriver_check_checkbox_enhanced()`（通用的 `nodriver_check_checkbox()` 也經由它）與遠大的函式是這樣做的。

---

## 成功標準

**SC-006: 條款同意成功率** >= 98%
- 系統正確同意所有必填條款的次數 / 總嘗試次數

**SC-009: 錯誤恢復能力** >= 90%
- 條款同意過程中遭遇錯誤時的恢復成功率

---

## 相關功能需求

| FR 編號 | 功能名稱 | 狀態 |
|---------|---------|------|
| FR-040 | 自動同意條款 | 實作 |
| FR-041 | 條款驗證 | 實作 |

---

## 故障排除

### Checkbox 點擊後沒有勾選

**症狀**：`click()` 執行成功，但 `checked` 狀態沒有改變
**原因**：某些前端框架（如 Vue、React）攔截了原生的 click 事件，或 checkbox 的狀態由 JavaScript 控制
**解法**：點擊後重新讀取 `checked`；沒有生效時直接設定 `checked = true` 並觸發 `change` 事件（TicketPlus 與 `nodriver_check_checkbox_enhanced()` 的做法）

### 條款已勾選，頁面仍無法進入下一步

**症狀**：條款同意完成，但頁面停在原處
**原因**：平台另外顯示了彈出視窗（例如 TicketPlus 的實名制卡片）
**解法**：處理彈出視窗。TicketPlus 額外呼叫 `nodriver_ticketplus_accept_realname_card()` 與 `nodriver_ticketplus_accept_other_activity()`

### 勾到不相干的 checkbox

**症狀**：誤勾了「電子報訂閱」或「記住密碼」等不是條款的 checkbox
**原因**：選擇器太寬，或走訪所有 checkbox 時沒有依標籤文字過濾。共用的勾選函式本身沒有過濾
**解法**：使用精確的 CSS 選擇器（如 `#TicketForm_agree`）。必須走訪所有 checkbox 的平台要依標籤文字過濾：遠大以 `_is_terms_checkbox_label()` 排除行銷、訂閱、加購、捐款；FunOne 檢查附近文字是否包含條款相關關鍵字

---

## 相關文件

- [機制 08：表單填寫 (Stage 8)](08-form-filling.md) — 說明搶票系統的表單填寫機制、驗證問題答案填入與驗證碼表單處理流程
- [機制 10：訂單送出 (Stage 10)](10-order-submit.md) — 說明搶票系統的訂單送出機制，包含各平台確認按鈕定位、條款勾選、送出成功偵測與送出後防重入
