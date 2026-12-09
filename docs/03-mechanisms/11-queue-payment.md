# 機制 11：排隊與付款 (Stage 11)

**文件說明**：說明搶票系統的排隊機制（Queue-IT、平台內建排隊）與付款頁面偵測策略
**最後更新**：2026-12-10

---

## 概述

訂單送出後，部分平台會進入排隊等待或付款流程。系統需要偵測排隊狀態、等待排隊結束，並確認進入結帳/付款頁面。

**核心目標**：正確偵測並等待排隊結束，不干擾付款頁面。

**優先度**：🔴 P1 - 核心流程

---

## 排隊機制分類

### 1. 第三方排隊 — Queue-IT（iBon、TixCraft、Ticketmaster SG）

三個平台共用 Queue-IT SaaS 虛擬等候室，URL 均包含 `queue-it.net`。雖然各平台的 customerId 與整合方式不同，但 bot 端使用**完全相同的 URL-based 偵測邏輯**處理，無需區分客戶帳號。

**各平台 Queue-IT 配置對照**：

| 平台 | Queue-IT customerId | Queue Domain | 整合方式 | Token 有效期 |
|------|---------------------|--------------|---------|-------------|
| iBon | `ibontaiwan` | `ibontaiwan.queue-it.net` | Server-side (ASP.NET v4.0.5) | 240 秒 |
| TixCraft | （首頁未載入） | — | Client-side JS（按需觸發） | 隨 EPS tmpt |
| Ticketmaster SG | `ticketmasterasia` | `queue.queue-it.net` (TM SG)、`assets.queue-it.net/ticketmasterasia/...` | Client-side `fetch` 攔截 + `RequestInterceptHelper` | 隨 EPS tmpt |

> **注意**：Ticketmaster SG 於 2026-05-15 從共用的 `tixcraft` 帳號獨立為 `ticketmasterasia`。

**偵測與等待邏輯**（URL-based，customerId-agnostic）：

- 進入排隊：URL 包含 `queue-it.net` 時記錄 `queue_it_enter_time` 時間戳
- 等待排隊：直接 `return False` 讓主迴圈繼續輪詢，不執行任何頁面操作
- 離開排隊：URL 不再包含 `queue-it.net` 時，計算等待時間並重置時間戳

```
進入 queue-it.net → 記錄時間 → 每次輪詢 return False（不操作）→ URL 變化 → 排隊結束
```

**程式碼位置**：

| 平台 | 模組 | 函式 |
|------|------|------|
| iBon | `src/platforms/ibon.py` | `nodriver_ibon_main()` 入口處（`_ensure_state` 後、login page 偵測前） |
| TixCraft / Ticketmaster SG | `src/platforms/tixcraft.py` | `nodriver_tixcraft_main()` 入口處（alert handler 註冊後、EPS block 偵測前） |

兩處邏輯結構相同，sub-state key 統一使用 `queue_it_enter_time`。

**iBon 排隊常見問題**：[ibon Queue-IT 常見問題](../../guide/ibon-queue-it-faq.md)

### 2. 平台內建排隊 — TicketPlus

TicketPlus 使用 Vue.js 實作的頁面內排隊機制。

**排隊偵測** — `nodriver_ticketplus_check_queue_status()`（`src/platforms/ticketplus.py`）：

判定規則是「**沒有失敗對話框，而且（頁面文字含排隊關鍵字，或有可見的排隊對話框）**」：

- **關鍵字偵測**：頁面的可見文字含有 `CONST_TICKETPLUS_QUEUE_KEYWORDS` 內任一字詞。用的是可見文字，隱藏中的對話框不算。
- **對話方塊偵測**：掃描所有**可見**的對話框，內文含排隊字詞即算。
- **失敗對話框否決**：任何可見對話框含有 `CONST_TICKETPLUS_FAILURE_KEYWORDS`（購票失敗、銷售一空等）時，一律判定為不在排隊中，讓主流程去處理失敗彈窗。
- **遮罩層不參與判定**：`.v-overlay__scrim` 只寫進除錯記錄。Vuetify 的每個對話框與載入畫面都會帶遮罩，把它當成排隊指標會讓監控迴圈一直轉到時間上限（#389）。

**排隊監控迴圈** — `_ticketplus_monitor_queue()`（不在 `nodriver_ticketplus_main()` 內，由主流程呼叫）：

```
偵測到排隊 → 進入監控迴圈（上限 600 秒）
  每 0.5 秒：檢查網址與失敗彈窗
  每 5–10 秒（隨機）：重新判定是否仍在排隊
→ 網址含 /confirm/ 或 /confirmseat/ → 回傳 confirmed
→ 出現購票失敗彈窗（能關就關掉）→ 回傳 order_fail
→ 判定已不在排隊 → 回傳 queue_end
→ 超過時間上限、被暫停或發生錯誤 → 回傳 timeout
```

重要設計：
- 排隊狀態的重新判定維持 5–10 秒的隨機間隔，避免固定頻率；網址與失敗彈窗則每 `CONST_TICKETPLUS_QUEUE_URL_POLL_INTERVAL` 秒檢查一次，不必等到下一次重新判定才發現
- **有時間上限**：`CONST_TICKETPLUS_QUEUE_MONITOR_MAX`（600 秒）。超過後回到主迴圈重新判斷，不是無限迴圈
- 回傳狀態字串，呼叫端依狀態決定下一步
- 支援暫停機制，暫停時結束監控

### 3. 外部排隊頁面 — HKTicketing

HKTicketing 使用多種排隊/重導頁面。

**排隊 URL 模式**（`HKTICKETING_REDIRECT_URL_LIST`，`src/platforms/hkticketing.py`）：

```python
HKTICKETING_REDIRECT_URL_LIST = [
    'queue.hkticketing.com/hotshow.html',
    '.com/detection.aspx?rt=',
    '/busy_galaxy.',
    '/hot0.ticketek.com.au/' ... '/hot19.ticketek.com.au/'  # 動態生成 20 個
]
```

**重導處理** — `nodriver_hkticketing_url_redirect()`（`src/platforms/hkticketing.py`）：

偵測到排隊 URL 後，自動導回 `entry-hotshow.hkticketing.com/` 或對應的 galaxymacau / ticketek 首頁，並依 `auto_reload_page_interval` 設定等待後重試。

**錯誤頁面關鍵字**（`src/platforms/hkticketing.py`）：

系統偵測多種伺服器錯誤與排隊文字，包含：
- SQL Server 錯誤、HTTP 500/502/503/504
- `"Hi fans, you're in the queue to"`（英文排隊頁面）
- `"please stay on this page and do not refresh"`

**實測結論（2026-11-02）**：`queue.hkticketing.com/hotshow.html` 是靜態倒數頁，不是有排隊位置的虛擬等候室。

- 回應為 `Server: AmazonS3`、`X-Cache: Hit from cloudfront`、`Cache-Control: max-age=30`，沒有 `Set-Cookie`，所有人拿到同一份檔案。
- 頁面 JS 以 `setTimeout(reload, busyFor)` 倒數後跳到 `hkt.hkticketing.com/`；文案「do not refresh」只是提示，重新整理不會失去任何位置。
- bot 的 `url_redirect()` 導向 `entry-hotshow.hkticketing.com/`，該網址現已 301 到 `hkt.hkticketing.com/`，等於跳過倒數、終點相同。
- 上方的錯誤頁面關鍵字只在 `content_refresh()` 檢查 Type01 網址時才會比對；Type01 入口（`premier`、`entry-hotshow`）都已 301 到 Type02，這段實際上是死碼。
- 未驗證：開賣尖峰時，如果 HKT 把太忙的連線持續退回 `hotshow.html`，bot 會在「排隊頁 → entry → hkt」之間循環；「自動刷新頁面間隔」設成 0 時，中間沒有任何等待。
- Type02 新等候室（#350）是另一套機制，程式目前沒有偵測。

### 4. 等待頁面 — FunOne

FunOne 使用自動重導的等待頁面（`src/platforms/funone.py`）。

- 偵測 `page_type == "WAITING"` 時不執行任何操作
- 僅記錄一次記錄（`waiting_page_logged` 旗標）
- 等待平台自動重導到購票頁面

---

## 付款頁面偵測

系統**不自動進行付款操作**，而是偵測到付款/結帳頁面後：

1. 播放訂單音效通知使用者
2. 傳送 Discord / Telegram 通知
3. Headless 模式下自動開啟瀏覽器視窗

各平台的付款頁面判斷方式：

| 平台 | 判斷條件 | 程式碼位置 |
|------|---------|-----------|
| TixCraft | URL 含 `/ticket/checkout` | `platforms/tixcraft.py` |
| TicketPlus | URL 含 `/confirm/` 或 `/confirmseat/` | `platforms/ticketplus.py` |
| HKTicketing Type02 | URL 含 `#/generateSeat` | `platforms/hkticketing.py` |
| Cityline | URL 含 `/shoppingBasket` | `platforms/cityline.py` |
| KHAM | 進入結帳頁面 | `platforms/kham.py` |
| iBon | checkout 頁面偵測 | `platforms/ibon.py` |

---

## 設計原則

1. **不干擾排隊**：排隊期間不操作頁面，避免被踢出
2. **隨機間隔**：檢查頻率加入隨機性，降低自動化偵測風險
3. **僅通知不付款**：系統不自動填寫信用卡或完成付款，保障使用者安全
4. **一次性通知**：以模組 `_state` 內的旗標確保通知只觸發一次。多數平台用 `played_sound_order`，遠大用 `is_popup_confirm`

---

## 相關文件

- [機制 10：訂單送出 (Stage 10)](10-order-submit.md) — 說明搶票系統的訂單送出機制，包含各平台確認按鈕定位、條款勾選、送出成功偵測與送出後防重入
- [機制 12：錯誤處理 (Stage 12)](12-error-handling.md) — 說明搶票系統的錯誤分類、重試策略與各平台特殊錯誤處理機制
- [機制 15：Cloudflare Turnstile 偵測與處理](15-cloudflare-turnstile.md) — 說明搶票系統的 Cloudflare Turnstile 偵測機制與 CDP Shadow DOM 穿透點擊實作
