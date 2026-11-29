# 評估規則註冊（Pre-Registration）— Gate + Rank（v2）

> **v2 凍結時間：2026-11-29（Emma 核准）。** 本 v2 取代 v1（公開 commit `4c1bc50`，保留作歷史紀錄）。
> 🔴 v1 與 v2 **皆在任何補跑 API 呼叫之前**凍結 —— 修訂發生在看到任何 Inkling/Muse 結果之前，非事後調參。
> 目的＝防「看到結果後才調門檻／排序」= 把閘擬合到資料（本研究批判的 trustworthy sin）。v2 定版後，補跑開始前不得再改。

## 版本紀錄（Changelog）
**v2 取代 v1，為後續執行的唯一有效版本。** 兩版皆在任何補跑 API 呼叫之前凍結（pre-data，非事後調參）；v1 保留作歷史紀錄、不覆寫。

- **v1**：公開 commit `4c1bc50036c24756fa528f79fba434531c8e12cb`，SHA-256 `fbe957340f389b5daa772c44acd6c301ceb175a55eb0e97a8f7dc53d2c59f74f`，凍結 2026-11-29。
- **v2**：Emma 核准 2026-11-29。v2 自身的公開 commit / timestamp / SHA-256 於 push 後記於結果附錄與團隊紀錄（檔案不含自身 hash）。

**六項規則修訂及理由（v1 → v2）**
1. **分析單位** — 維持。(run,claim) 取最後一筆、per-run own-valid、invalid/skip 不計 0、跨模型 common-valid 並列 own-valid。
2. **FE / Gold Agreement** — 維持。3-run 平均比較、容差 ±0.03 / ±0.02、列各 run 個別值。
3. **Determinism** — 操作化（新增可計算定義）。正類=gold hallucination、判官分數 <0.5=預測 hallucination、valid claims 算 F1、3 個 per-run F1 樣本變異數（ddof=1）、容差 ±0.005。**理由**：讓 variance 能實際計算且獨立重現。
4. **Invalid Output Rate** — 由「3 runs 聚合 ≤1%」改為 **per-run ≤1%**（分母=207−7skip=200，每 run 最多 2 個最終 invalid）。**理由**：per-run 較嚴、避免聚合稀釋單一 run 的異常。
5. **Cost** — 由「實際 per-run 帳單」改為 **token × 預先固定定價表**（帳單只有月度加總、拆不到 per-run），帳單另行並列揭露、Nemotron $0 observed。**理由**：per-run 帳單不可得；token 口徑可重現且不可事後操弄。
6. **三 runs 資格** — 新增。未滿 3 runs 標 INCOMPLETE、不得被選定。**理由**：1 run 無法計算 determinism、不足以選定判官。

**兩項資料更正**
- Fireworks 預付餘額更正為 **US$3.86**（非 US$2.88）；Inkling 硬上限仍 US$1.00、不需加值。
- **移除錯誤的「Noa PR #4」歸因**（此 repo PR #4 實為中文斷句/對齊器，非 Noa 資料）。中文 descope 理由只保留「repo 缺中文評估集、Gold 及明確 owner」；中文/跨語言仍列 Future Work，決議不變。

## 範圍
- **資料集**：`calib_v1.1`，context = `cited_span`（與 Phase 1 同規，不切換）。
- **用途**：在 calib_v1.1 上對候選做 **Gate → Rank**，產出正式判官選定。
- **重複次數**：每候選 **3 runs**（見資格規則）。Nemotron-3-Ultra 已有 3；Inkling 補 +2；Muse C1 HOLD（僅 1 run）。
- **不在本檔範圍**：held-out `eval_40pos_v1.1` 正式評估（選定後另批預算 + Freeze Gate，HOLD）。

## 資格規則（候選納入前提）
- **完成 3 runs 才具正式判官候選資格。**
- 未滿 3 runs → 標 **INCOMPLETE**、**不得被選定**；在 Rank 中標示、不參與選定。
- Muse 目前 **1/3 runs**、C1 **HOLD** → INCOMPLETE；取得獨立預算核准並完成補跑後，才納入完整 Gate + Rank。

| 模型 | runs | 狀態 |
|---|---|---|
| Nemotron-3-Ultra（NIM 免費，ToS UNKNOWN） | 3/3 | 具資格 |
| Inkling-2-Small（Fireworks） | 1 → 補 +2 | 補滿後具資格（C1 核准，cap US$1.00）|
| Muse-Spark-Open（Fireworks） | 1/3 | INCOMPLETE（C1 HOLD）|

## 分析單位
- Dataset：`calib_v1.1` / `cited_span`。
- 每個 `(run, claim)` 取**最後一筆**結果。
- 每 run 使用**自己的有效樣本**（own-valid）。
- **invalid、skip 不計 0 分。**
- 跨模型**主要比較用 common-valid**（交集），並列 own-valid。

## Gate（硬閘，只量可用性）
- **Invalid Output Rate（per-run）**：
  - 每 run 分母 = `207 − 7 skipped_no_source = 200`。
  - `Invalid Output Rate = 最終 invalid claim-eval 數 ÷ 200`。
  - 🔴 **每個 run 必須個別 ≤ 1%**（= 每 run 最多 **2** 個最終 invalid）。
- **Invalid 定義**：429 / timeout / 截斷 / malformed JSON / model 欄不符。
- **Retry**：error 重試到有結果；retry 成功 → 計 **valid**；retry 用盡仍失敗 → 計 **invalid**；`invalid_output` 本身不重試。
- 每個 claim-eval **僅計一次**（取最終結果）。Superseded error 列保留紀錄與**成本**，**不重複計入** Invalid Rate 分子/分母。
- 🔴 Invalid **不計 0 分**、**不納入品質指標分母**（FE/Gold/F1 只在 valid claim 上算）。
- Gate 只此一條。determinism、中文**不是** Gate。

## Rank（lexicographic 優先序；前項在容差內平手才落下一項）
僅**具資格**（3 runs）候選參與。跨模型用 common-valid 交集，並列 own-valid。

1. **False Entailment rate（FE）** — **3 runs 平均**比較，越低越好，容差 **±0.03**。FE = 負例中被判 entailed/faithful 之比例（分母 = valid 負例）。**列各 run 個別值。**
2. **Gold Agreement** — **3 runs 平均**比較，越高越好，容差 **±0.02**。= verdict 對 gold 一致率（分母 = valid claim）。**列各 run 個別值。**
3. **Determinism（3-run F1 variance）** — 越低越好，容差 **±0.005**。
   - 正類 = gold hallucination；判官分數 **< 0.5** 視為預測 hallucination。
   - 每 run 以 **valid claims** 算 **F1**；取 3 個 per-run F1 的**樣本變異數（ddof=1）**。
   - 3 個 per-run F1 原值與 variance 都保留。
4. **Cost** — 越低越好，最終 tiebreak。
   - Fireworks 帳單只有各模型月度加總、**拆不到 per-run** → **不以 per-run 實際帳單排序**。
   - 排序改採 **token usage × 預先固定的 provider 定價表**：明列 **input / cached input / output** token 單價與計算口徑，採 Fireworks 公開定價、對所有模型**一致套用**。
   - 計入 **retry + superseded 的所有實際 API calls**。
   - Fireworks 實際帳單**另行揭露**作總支出核對；Nemotron 記 **$0（observed, not billing-confirmed）**。
   - 🔴 **不得觀察結果後再修改定價口徑。**
- **四項 Rank 都無法區分時** → **宣告平手、不增加事後 tiebreak**，報告揭露並列候選。

## Reporting 紀律
- 🔴 保留各 run 原始數據 + variance，**不只報平均**。
- 每候選報：FE（own + common，附各 run）、Gold（附各 run）、3-run F1 + variance、Invalid rate（per-run）、latency（avg + P95）、token（in / cached / out）、推算成本 + 帳單揭露。
- 逐 claim verdict 保留。圖/表揭 valid-N、分母、逐項排除；null = N/A 不畫 0。

## Future Work（明確揭露為限制）
- **中文 / 跨語言評估** descope。**repo 現無中文評估集、無中文 gold、無指定 owner。**
- 本次**不臨時建集、不以英文結果宣稱中文能力、不宣稱已驗證跨語言**；論文須明列此限制。

## 時程對齊
- **11/30**：Phase-1 圖表/產圖資料凍結（真截止）。非正式判官選定死線。
- **12/4**：報告以 Phase 1 + calib_v1.1 補跑的 Gate/Rank 結果為主。
- **正式 held-out eval**（`eval_40pos_v1.1` × 3）：選定後另批、HOLD；來不及列 Phase 2 確認性評估，不影響報告主線。

## 凍結
- v2 由 Emma 核准，2026-11-29，取代 v1（`4c1bc50`，保留為歷史）。
- 預付餘額 US$3.86（2026-11-29），Inkling cap US$1.00 足夠、不需加值；Auto Reload OFF。
- 執行順序：**v2 公開凍結 + 三項驗證 → 已核准的 Inkling 補跑 → Gate/Rank**。Muse 補跑與正式 eval 維持 HOLD。
