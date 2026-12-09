# Active Polling Pattern（主動輪詢機制）

**文件說明**：定義冷卻刷新期間的等待與輪詢標準模式
**最後更新**：2026-12-10

> ⚠️ **文件狀態**：Active Polling 為設計概念，尚未實作。目前各平台使用 **Simple Wait 模式**。

---

## 目前實作：Simple Wait 標準模式

### 概述

平台在「沒選到、需要重新整理再試」時使用 Simple Wait 模式：先確認允許重新整理，等待設定的間隔，再重新載入頁面。

```
[check] → 未找到目標 → 間隔 > 0？ ─否→ 不重新整理，主迴圈下一輪再判斷
                          │是
                          ▼
                    [可中斷的等待] → [reload] → [check] → ...
```

### 標準做法

以拓元的 `nodriver_tixcraft_date_auto_select()` 與 `nodriver_tixcraft_area_auto_select()` 為範本（`src/platforms/tixcraft.py`），沒有選到目標時依序：

1. **先判斷是否允許重新整理**：`_is_page_reload_enabled()` 檢查 `advanced.auto_reload_page_interval` 是否大於 0。
   - 設定說明把 0 定義為「停用自動刷新」。間隔為 0 或負數時**不重新整理**，直接返回。
   - 這一步不能省。少了它，間隔為 0 時會略過等待、直接重新整理，而主迴圈約每 50 毫秒跑一輪，等於每秒重新整理數十次（#396）。
2. **取得等待秒數**：用 `util.get_reload_interval(config_dict)`。勾選區間刷新（`auto_reload_page_interval_range`）時，它每次呼叫都在下限與上限（`auto_reload_page_interval_max`）之間重新取值，所以一條路徑只呼叫一次，記錄與等待共用同一個值。
3. **記錄一行**：說明為什麼沒選到，以及接下來會在幾秒後重新整理，或自動刷新已停用。
4. **等待**：用 `nodriver_common.wait_before_reload()`。它每 0.5 秒檢查一次暫停與停止，回傳 True 表示等待被中斷，此時要**略過這次重新整理並返回**，由主迴圈處理暫停或停止。
5. **重新載入**：`tab.reload()` 包在 `try/except` 內，失敗時用 `debug.exception()` 記錄。
6. **回傳實際結果**：函式的回傳值要照常回傳（例如是否點到日期），不要寫成沒有回傳值的 `return`。

### 注意事項

- **不要用 `asyncio.sleep()` 或 `tab.sleep()` 等待重新整理間隔。** 這兩個在等待期間不檢查暫停，間隔設成 30 秒時，暫停與停止按鈕會有最多 30 秒沒有反應。`sleep_with_pause_check()` 也只在開始等待前檢查一次，同樣不適用。
- `tab.reload()` 送出指令後立刻返回，不等新頁面載入完成。重新整理後如果同一輪還要讀頁面，要先等清單出現。
- **順序並非所有平台都是「先等再重新整理」。** 寬宏的區域頁（`nodriver_kham_performance()`）是先重新整理、再等待：等待放在後面，是為了讓新頁面有時間載入，避免下一輪讀到空的清單又立刻重新整理；等待時間取間隔與 `CONST_KHAM_RELOAD_SETTLE` 中較大者。間隔為 0 時整段跳過：不重新整理，也不按「更新票數」。
- **「間隔 0 不重新整理」目前只有拓元模組透過 `_is_page_reload_enabled()` 統一處理。** 其他平台各自檢查間隔，行為不完全一致，例如寬宏的日期頁在間隔為 0 時會改等 1 秒後照樣重新整理。修改或新增平台時以拓元的做法為準。
- **節流或逾時計算（不是重新整理前的等待）直接讀 `auto_reload_page_interval`**，不要經過 `util.get_reload_interval()`，否則區間刷新開啟時每次算出的值都不同。
- 復原用的重新整理（例如 Ticketmaster 票數設定連續失敗 30 次後、拓元購票頁張數設定不了時）不屬於輪詢，不受「間隔 0 不重新整理」限制。拓元購票頁在間隔為 0 時至少先等 1 秒，避免頁面還沒載入完就又重新整理。

### 新平台實作檢查清單

- [ ] 用 `config_dict["advanced"].get("auto_reload_page_interval", 0)` 判斷間隔
- [ ] 間隔大於 0 才重新整理；0 或負數直接返回
- [ ] 等待秒數用 `util.get_reload_interval(config_dict)` 取得（支援區間刷新），一條路徑只呼叫一次，記錄與等待共用同一個值
- [ ] 等待使用 `wait_before_reload()`，被中斷時略過重新整理
- [ ] `tab.reload()` 包在 `try/except` 中，並以 `debug.exception()` 記錄失敗
- [ ] 重新整理後、讀取頁面前，確認新頁面已載入
- [ ] 沒選到的原因與下一步用一行 `debug.log()` 說明
- [ ] 使用 `DebugLogger`，不使用 `if show_debug_message: print()`

---

## 設計概念：Active Polling Pattern（待實作）

> 以下描述的 Active Polling 機制為**設計概念**，目前尚未在任何平台實作。
> 保留作為未來最佳化方向的參考。

### 問題背景

在搶票過程中，當頁面需要刷新重試時，通常會有一個冷卻間隔（`auto_reload_page_interval`）。Simple Wait 使用單一 `sleep()` 等待整個間隔，導致：

- **錯過快速出現的票**：票可能在等待期間出現，但 bot 在睡眠中
- **反應延遲**：必須等完整個間隔才能偵測
- **時機流失**：熱門票券可能在幾秒內售罄

### 設計方案

**Active Polling Pattern**：將單一長等待拆分為多次短輪詢，每次輪詢檢查目標元素是否出現。

```
Simple Wait：  [sleep 8s]          → [reload] → [check]
Active Polling：[0.2s check] × 40  → [reload] → [check]
                     ↑
                冷卻期間持續偵測，發現元素立即處理
```

### 設計原則

| 原則 | 說明 |
|------|------|
| **總時間不變** | 維持使用者設定的 `auto_reload_page_interval` |
| **輪詢間隔** | 固定 0.2 秒（快速反應，最小化錯過機會） |
| **早期發現早期處理** | 偵測到目標立即中斷等待，執行後續邏輯 |
| **自動計算** | 輪詢次數根據設定自動計算：`poll_count = interval * 5` |

### 標準公式

```python
poll_count = int(interval * 5)  # interval 秒 / 0.2 秒 = 輪詢次數
```

| 設定秒數 | 輪詢次數 | 說明 |
|----------|----------|------|
| 5s | 25 次 | 每 0.2s 檢查 |
| 8s | 40 次 | 每 0.2s 檢查（預設） |
| 10s | 50 次 | 每 0.2s 檢查 |
| 15s | 75 次 | 每 0.2s 檢查 |

### 概念範本

```python
# Active Polling Pattern - 概念模板（待實作）
interval = config_dict["advanced"].get("auto_reload_page_interval", 0)
if interval > 0:
    debug.log(f"[STAGE SELECT] Waiting up to {interval}s with active polling...")

    # Poll every 0.2s during the wait period
    poll_count = int(interval * 5)
    for poll_idx in range(poll_count):
        await asyncio.sleep(0.2)
        try:
            el = await tab.wait_for('TARGET_SELECTOR', timeout=0.1)
            if el:
                debug.log(f"[STAGE DELAYED] Elements detected after {(poll_idx + 1) * 0.2:.1f}s")
                break
        except:
            pass

    if not el:
        debug.log(f"[STAGE DELAYED] No elements detected during {interval}s polling")

# 輪詢結束後仍需 reload（實作時要比照上方標準做法：間隔 0 不重新整理、等待可被中斷）
try:
    await tab.reload()
except Exception:
    pass
```

### 預期效能

| 指標 | Simple Wait | Active Polling | 預期改善 |
|------|-------------|----------------|----------|
| 最快反應時間 | 等待整個 interval | 0.2s | 顯著 |
| 平均反應時間 | interval | ~interval/2 | ~2x |
| 錯過機會率 | 較高 | 較低 | 降低 |

### 平台選擇器對照表（參考用）

| 平台 | 階段 | 選擇器 | 說明 |
|------|------|--------|------|
| TixCraft | 日期 | `.btn-group .btn-primary` | 日期按鈕 |
| TixCraft | 區域 | `.zone a` | 區域連結 |
| iBon | 日期 | Shadow DOM (CDP) | 需使用 DOMSnapshot |
| KKTIX | 區域 | `.ticket-unit` | 票種區塊 |
| TicketPlus | 區域 | `.expansion-panel` | 展開面板 |

---

## 相關文件

- [機制 04：日期選擇 (Stage 4)](04-date-selection.md) — 說明搶票系統的日期選擇機制、關鍵字比對與自動遞補規則，並指出各平台負責的函式
- [機制 05：區域選擇 (Stage 5)](05-area-selection.md) — 說明搶票系統的區域選擇機制、關鍵字與排除關鍵字的比對規則、自動遞補，並指出各平台負責的函式
- [機制 12：錯誤處理 (Stage 12)](12-error-handling.md) — 錯誤處理與重試
- [NoDriver API 使用指南](../06-api-reference/nodriver_api_guide.md) — wait_for 用法
