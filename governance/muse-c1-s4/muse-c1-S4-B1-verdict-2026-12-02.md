# B1 正式判定 — ✅ PASS（5A10 Checker 獨立核對,2026-12-02）

> 執行者在 5A10 本機跑已授權 v2(SHA `1a94c396`)。5A10(Checker)對提交結果**獨立核對**,非採信摘要。**0 API / 0 付款**(本判定純讀證據)。

## 1. 證據完整性(SHA 全自驗)
- 結果 zip SHA-256 = `b5636dff…` ✅(與交付聲稱相同)
- `b1_probe_result.json` SHA-256 = `6690b868f3885c30555b9f6753a30ab7e28912b31bd2eced17ff2ec3e4fc7278` ✅;`SHA256SUMS` `shasum -c` OK
- repo 留存:`tools/b1_probe_results/b1_probe_result.json` + `SHA256SUMS`

## 2. 逐項核對(5A10 自解 JSON,非引用摘要)
| 項 | 證據 | 判 |
|---|---|---|
| 模型 | 兩 call `model_returned` = `accounts/fireworks/models/muse-spark-open` | ✅ |
| 參數 | cap `0.01`、max_tokens `32`、calls_sent `2` | ✅ 未改 v1/未改參數 |
| CALL A | HTTP 200;body `prompt_tokens_details.cached_tokens=0`(`body_cached_class=cached_int`、`raw=0`);header `fireworks-cached-prompt-tokens=0`;prompt 876/comp 32(reasoning 29);reqID `chatcmpl-310ff6…` | ✅ |
| **CALL B** | HTTP 200;**body `cached_tokens=832`**(`cached_int`、`raw=832`);**header `832`**;body==header;prompt 876/comp 32(reasoning 29);reqID `chatcmpl-192611…` | ✅ |
| 停止條件 | 兩 call 皆送出且 200、usage 合法 → **無 halt/stop**;無 `problems`/`reason` 旗標 | ✅ |
| service_tier | `null` → v2 檢查 `not in (None,"default")` 放行;harness 視同 default(Jimmy 唯讀確認 cost_guard.py:296/316),不 halt | ✅ |
| call-1 殘留風險 | **未發生**:completion 32、reasoning 29 ≤ max_tokens 32,本次 output 未超界(單次觀察) | ✅ |
| 成本 | `total_charged_upper_usd=0.002462` ≤ cap `0.01`;exact-split ~$0.001547(Jimmy,cached 折扣);**遠低於 $3.15 餘額上界** | ✅ |
| 輸出安全 | grep 無 `authorization/bearer/api-key/sk-/fw-/secret`、無 `choices`/response 原文 | ✅ |

## 3. 判定（依預先約定標準）
- 標準:**PASS = CALL B `body_cached_tokens > 0`**。
- 事實:CALL B body `cached_tokens = 832 > 0`,**body 與 header 一致(832=832)**。
- ∴ **B1 = ✅ PASS**。

## 4. 意義
- **muse-spark-open serverless 確實在 response BODY 回 cached-token split**(非 header-only)。
- judge-pilot harness `cost_guard.read_usage` 只讀 body `usage.prompt_tokens_details.cached_tokens` → **讀得到 cached split** → 原本「第 1 筆 missing-split → 1/1=100% → latch HOLD」的執行風險**解除**。
- **B1 behavior CONFIRMED → B1 gate 由 NOT MET → MET**(Checker 判定;Emma 可複裁)。
- 附:call-1 reasoning 本次落在 max_tokens 內,殘留風險未觸發(單次,非通則保證)。

## 5. 不擴張
- B1 PASS/MET **僅**代表「cached-split 行為已確認」。**不**等於:Muse C1 三-run 授權、S4 授權、A2 加值。
- A2 加值 **HOLD** · Muse C1 三-run **INCOMPLETE/HOLD** · $8 預算 **不動** · S4 **NOT AUTHORIZED** · 其他 API **NOT AUTHORIZED**。
- 成本數字 Jimmy-sourced;Emma 尚未與帳單獨立再驗(月底對帳另記)。

## 6. Emma 正式裁定（2026-12-02,權威）
- **接受 5A10 Checker 獨立核驗 → B1 正式 = MET;Ledger = SPENT(~$0.0025)。**
- 🔴 **範圍限定(Emma)**:本判定僅驗證「**本次模型(muse-spark-open)、端點(serverless)、請求條件**」下的 cached-split 行為;**不擴張成所有模型或端點的普遍保證**。
- **B1 完成不構成** Muse C1 開跑、A2 加值或 S4 授權;後續仍須逐項取得正式核准。
- 治理邊界不變:A2 credits HOLD · C1 pricing 待 S5 前重抓 · Muse C1 三-run HOLD·INTENTIONAL · $8 預算未動用 · S4 NOT AUTHORIZED。
