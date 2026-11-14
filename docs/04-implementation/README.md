# 平台實作參考 (Implementation Reference)

**文件說明**：各售票平台的實作參考指南，包含 TixCraft、KKTIX、iBon、TicketPlus、FamiTicket、Cityline、KHAM、HKTicketing、FunOne、FANSI GO 等平台的具體實作方法、特性分析與完成度評估。
**最後更新**：2026-11-14

---

## 概述

本目錄包含針對各個售票平台的具體實作參考文件。每份文件詳細說明該平台的特定實作方法、常見問題與解決方案。

**適用情境**：
- 新增對某平台的支持
- 修復該平台的特定問題
- 了解該平台的獨特特點

---

## 平台文件導航

### 台灣平台

#### 1. TixCraft - `tixcraft-reference.md`
**特點**：台灣最大售票平台，支援直播、演唱會、運動賽事

**核心特性**：
- 直接頁面導航，無排隊機制
- Cookie 認證有效期 30 天
- 支援進階選擇選項（展開面板）
- 多種支付方式

**實作難度**：中等

**完成度**：84.4%

---

#### 2. KKTIX - `kktix-reference.md`
**特點**：中等規模平台，專注於演唱會與文化活動

**核心特性**：
- AJAX 動態更新，無頁面刷新
- Cookie 有效期相對較短 (7-14 天)
- 問答式驗證碼
- 排隊機制

**實作難度**：中等

**完成度**：100%

---

#### 3. iBon - `ibon-reference.md`
**特點**：主要用於演唱會與電影票

**核心特性**：
- Angular SPA 框架，複雜的 DOM 結構
- Shadow DOM 使用
- Cookie 認證
- 複雜的購買人驗證流程

**實作難度**：高

**完成度**：100%

---

#### 4. TicketPlus - `ticketplus-reference.md`
**特點**：台灣中型票務平台（遠大售票）

**核心特性**：
- Vue.js SPA 架構，多版面自動識別
- 展開面板（Accordion）設計
- 實名驗證需求
- 排隊偵測機制

**實作難度**：高

**完成度**：85%

---

#### 5. FamiTicket - `famiticket-reference.md`
**特點**：台灣便利商店票務系統（全家網票務）

**核心特性**：
- 標準 Web 架構，DOM 結構清晰
- 登入流程相對簡單
- 支援自動日期/區域選擇
- 問答式驗證（類似 KKTIX）

**實作難度**：中等

**完成度**：80%

---

#### 6. KHAM - `kham-reference.md`
**特點**：台灣主要票務平台之一（寬宏售票）

**核心特性**：
- ASP.NET 傳統架構，頁面結構穩定
- 完整的座點陣圖選擇支援
- OCR 驗證碼辨識
- 支援 UDN 聯合報系統

**實作難度**：高

**完成度**：90%

---

#### 7. FunOne - `funone-reference.md`
**特點**：台灣新興票務平台（FunOne Tickets）

**核心特性**：
- Cookie 認證（ticket_session）
- OCR 圖形驗證碼
- 即時票務狀態更新（WebSocket）
- 完整 12 階段實作

**實作難度**：高

**完成度**：92%

---

#### 8. FANSI GO - `fansigo-reference.md`
**特點**：台灣新興票務平台（FANSI GO）

**核心特性**：
- Next.js SPA 架構
- Cookie 認證（FansiAuthInfo）
- tab.evaluate() 為主要 DOM 操作方式
- 簡潔的購票流程

**實作難度**：中等

**完成度**：58%

---

### 香港平台

#### 9. Cityline - `cityline-reference.md`
**特點**：香港最大票務平台（城市電腦售票）

**核心特性**：
- 多網域處理（cityline.com / shows / venue）
- Cloudflare Turnstile 驗證
- 多分頁自動關閉
- 廣告自動清除

**實作難度**：高

**完成度**：85%

---

#### 10. HKTicketing - `hkticketing-reference.md`
**特點**：香港主要票務平台（香港快達票）

**核心特性**：
- 雙架構支援（ASP.NET + Vue/React SPA）
- 排隊頁面自動重導向
- 流量過載自動刷新
- 詳細的購票流程控制

**實作難度**：極高

**完成度**：90%

---

### 輔助模組

#### Facebook - （無獨立參考文件）
**特點**：Facebook OAuth 登入輔助模組，非獨立票務平台

**核心特性**：
- 自動填入 Facebook 帳號密碼
- 支援 OAuth 登入跳轉
- 僅包含 2 個函式（`nodriver_facebook_login` + `nodriver_facebook_main`）

**實作難度**：低

---

## 平台完成度對比

| 平台 | 完成度 | 優先度 | 難度 | 推薦學習順序 |
|------|--------|--------|------|-------------|
| TixCraft | 84.4% | P1 | 中 | 1 |
| KKTIX | 100% | P1 | 中 | 2 |
| iBon | 100% | P1 | 高 | 3 |
| TicketPlus | 85% | P1 | 高 | 4 |
| KHAM | 90% | P1 | 高 | 5 |
| HKTicketing | 90% | P2 | 極高 | 6 |
| FunOne | 92% | P2 | 高 | 7 |
| Cityline | 85% | P2 | 高 | 8 |
| FamiTicket | 80% | P2 | 中 | 9 |
| FANSI GO | 58% | P3 | 中 | 10 |

---

## 使用指南

### 快速找到平台文件

1. **我要新增平台** → 先讀 TixCraft 文件學習基本流程
2. **我要修復特定平台的問題** → 尋找該平台的參考文件
3. **我要了解平台差異** → 對比不同平台的實作參考
4. **我要完整了解 12 階段** → 先讀 `docs/03-mechanisms/` 中的機制文件

### 推薦學習路徑

#### 初學者
```
1. docs/03-mechanisms/README.md         <- 了解 12 階段概念
2. docs/04-implementation/tixcraft-reference.md  <- 學習 TixCraft（最簡單）
3. docs/04-implementation/kktix-reference.md     <- 學習 KKTIX
4. docs/03-mechanisms/01-12.md          <- 深入每個機制
```

#### 有經驗的開發者
```
1. docs/04-implementation/tixcraft-reference.md  <- 快速複習
2. docs/02-development/structure.md              <- 尋找現有函式
3. docs/03-mechanisms/[related-stage].md         <- 根據需要查看機制文件
```

---

## 平台特性對比表

| 特性 | TixCraft | KKTIX | iBon | TicketPlus | FamiTicket | KHAM | Cityline | HKTicketing | FunOne | FANSI GO |
|-----|---------|-------|------|-----------|-----------|------|---------|------------|--------|----------|
| 排隊機制 | 否 | 是 | 否 | 是 | 否 | 否 | 否 | 是 | 是 | 否 |
| Shadow DOM | 否 | 否 | 是 | 否 | 否 | 否 | 否 | 否 | 否 | 否 |
| 動態更新 | 否 | 是 | 是 | 是 | 否 | 否 | 否 | 是 | 是 | 是 |
| OCR 驗證碼 | 是 | 否 | 是 | 是 | 否 | 是 | 否 | 否 | 是 | 否 |
| 問答式驗證碼 | 否 | 是 | 否 | 否 | 是 | 否 | 否 | 否 | 否 | 否 |
| CF Turnstile | 否 | 否 | 否 | 否 | 否 | 否 | 是 | 否 | 否 | 否 |
| Cookie 認證 | 是 | 是 | 是 | 是 | 是 | 是 | 是 | 是 | 是 | 是 |
| SPA 架構 | 否 | 否 | 是 | 是 | 否 | 否 | 否 | (部分) | 否 | 是 |

---

## 開發檢查清單

- [ ] 已閱讀 `docs/03-mechanisms/` 目錄下的相關機制文件
- [ ] 已閱讀該平台的參考實作文件
- [ ] 已在測試環境驗證實作
- [ ] 已針對該平台的特性進行調整
- [ ] 已通過所有相關的單位測試
- [ ] 已更新 `docs/02-development/structure.md` 的平台實作狀態

---

## 版本與更新

**目前支持的平台數**：10 個票務平台 + 1 個 Facebook 登入輔助模組

| 區域 | 平台 |
|------|------|
| 台灣 | TixCraft、KKTIX、iBon、TicketPlus、FamiTicket、KHAM、FunOne、FANSI GO |
| 香港 | Cityline、HKTicketing |
| 輔助 | Facebook（OAuth 登入） |

---

## 貢獻指南

如果要新增平台或更新現有平台的參考文件：

1. 複製 `tixcraft-reference.md` 作為範本
2. 根據新平台的特性進行調整
3. 更新 `platform-checklist.md` 的統計資料
4. 更新本 README 的平台列表
5. 提交合併請求

---

## 相關文件

- [12-Stage 搶票機制文件索引](../03-mechanisms/README.md) — 提供 12 階段搶票自動化機制的完整索引與導覽，便於尋找相關文件
- [搶票自動化標準功能定義](../02-development/ticket_automation_standard.md) — 定義完整搶票程式的 12 階段標準架構、功能模組拆分規範與開發評估標準
- [函式結構分析與平台索引](../02-development/structure.md) — 提供 Tickets Hunter 專案的模組結構、核心函式索引、平台實作分析與功能完整度評分
- [程式開發規範指南](../02-development/development_guide.md) — 定義 Tickets Hunter 專案的開發規範、WebDriver 除錯流程、程式碼風格標準與最佳實踐
