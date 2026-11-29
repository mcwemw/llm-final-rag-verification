# 評估規則註冊（Pre-Registration）— Gate + Rank

> **凍結時間：2026-11-29（Emma 拍板）。**
> 🔴 **本檔在任何補跑產生新數字之前凍結。** 目的＝防「看到 Inkling/Muse 結果後才調門檻／排序」= 把閘擬合到資料（正是本研究批判的 trustworthy sin）。
> 補跑一旦開始，本檔規則不得更動；要改須在補跑開始前、留 git 紀錄。

## 範圍
- **資料集**：`calib_v1.1`，context = `cited_span`（與 Phase 1 同規，不切換）。
- **用途**：在 calib_v1.1 上對三候選做 **Gate → Rank**，產出「正式判官選定」。
- **重複次數**：每候選 **3 runs**。Nemotron-3-Ultra 已有 3 runs；Inkling-2-Small、Muse-Spark-Open 各補 2 runs 湊滿 3。
- **不在本檔範圍**：held-out `eval_40pos_v1.1` 正式評估（選定後另行核准預算 + Freeze Gate，目前 HOLD）。

## 候選
| 模型 | runs 狀態 | C1 補跑 |
|---|---|---|
| Nemotron-3-Ultra（NIM 免費，ToS UNKNOWN） | 3 runs ✅ | — |
| Inkling-2-Small（Fireworks） | 1 → 補 +2 | **核准**，硬上限 US$1.00，確認餘額後啟動 |
| Muse-Spark-Open（Fireworks） | 1 → 補 +2 | **暫緩**，待加值 + 付款核准 |

## Gate（硬閘，只量可用性）
- **Invalid Output Rate ≤ 1%**（跨 3 runs 聚合判定；同時報 per-run）。
- **Invalid 定義**：429 / timeout / 截斷 / malformed JSON / model 欄不符。
- **計數單位 = claim-eval（一組 (claim, run)）的最終結果**，非 raw API attempt。
- **Retry 計算方式**：resume/retry 後，每個 claim-eval 以**最終狀態**計一次 —— 先 error 後 retry 成功 → 計 **valid**（不計 invalid）；retry 用盡仍失敗 → 計 **invalid**。被取代的 error 列（superseded）保留供追溯與**成本**加總，但**不在 Invalid Rate 分子/分母重複計數**。
- **正式定義**：`Invalid Output Rate = retry 流程結束後最終仍為 invalid 的 claim-eval 數 ÷ 全部 claim-eval 數`。每個 claim-eval 僅計一次；成功 retry 列為 valid，retry 用盡仍失敗才列 invalid。Superseded error 不重複計入分子或分母，但保留原始紀錄；其實際 API 成本仍納入 Cost。（skip = 未評估，不列入 claim-eval 母數。）Gate 判定用 3 runs 合計；另報 per-run。
- 🔴 **Invalid 不計 0 分**：記 `invalid_output`、保留可追溯列、**不進 FE/Gold/F1 分母**（品質 metric 只在 valid claim 上算）。兩分母不同：Invalid Rate 分母 = claim-eval 最終結果；品質 metric 分母 = valid-only。
- Gate 只此一條。determinism、中文**不是** Gate。

## Rank（排序，lexicographic 優先序）
候選通過 Gate 後，依下列**順序**比較；前一項在容差內視為平手，才落到下一項：

1. **False Entailment rate（FE）** — 越低越好。容差 **±0.03**（≈ ±1–2/48）。FE = 負例中被判 entailed/faithful 之比例，分母 = valid 負例數。
2. **Gold Agreement** — 越高越好。容差 **±0.02**。= verdict 對 gold 一致率，分母 = valid claim 數。
3. **Determinism = 3 runs 的 F1 variance** — **越低越好**（variance 越小越穩定），排序方向＝升冪。容差 **±0.005**。
   - **計算方式**：每 run 先以 binary verdict（faithful / unfaithful）對 gold 在 valid claim 上算 **F1**，得 3 個 per-run F1 值；**determinism = 這 3 個 F1 的樣本變異數（n=3，分母 n−1=2）**。3 個 per-run F1 原值須保留並報告。
4. **Cost** — 越低越好，最終 tiebreak、無容差。
   - **口徑** = **實際 Fireworks 帳單**加總（3 runs，**含 retry/superseded 的所有實際呼叫**，與帳單一致），**非 token 推估**；token 推估僅供對照。Nemotron free-tier 記 cost=0 並標「not billing-confirmed」。
   - **同分處理**：cost 為最後一層；若 cost 仍在不可分辨範圍 → **宣告平手、不再加 tiebreak**，於報告明確揭露並列出並列候選。

- **跨模型比較用 common-valid 交集**（三模型皆有效的 claim），與 Phase-1 `compare_models` 一致；**同時併報 own-valid**。
- 容差為「量測噪音內不分勝負」之用，屬本註冊的一部分；要調須在補跑前改。

## Reporting 紀律
- 🔴 **保留各 run 原始數據 + variance，不只報平均**（Emma 明示）。
- 每候選報：FE（own + common）、Gold agreement、3-run F1 variance（附三個 run 的 F1）、Invalid rate、latency（avg + P95）、token、實際花費。
- 逐 claim verdict 保留（可追溯 determinism 的 per-claim 一致性）。
- 圖/表揭 valid-N、分母、逐項排除；null = N/A 不畫 0。

## Future Work（明確揭露為限制）
- **中文 / 跨語言評估** descope。repo 現無中文評估集、無中文 gold、無 owner；Noa PR #4 = RAGTruth **英文**。
- 本次**不臨時建集、不宣稱已驗證中文能力**；論文須明列此限制。

## 時程對齊
- **11/30**：Phase-1 圖表/產圖資料凍結（真截止）。非正式判官選定死線。
- **12/4**：報告以 Phase 1 + calib_v1.1 補跑的 Gate/Rank 結果為主。
- **正式 held-out eval**（`eval_40pos_v1.1` × 3）：選定後另批、HOLD；若來不及列 Phase 2 確認性評估，不影響報告主線。

## 凍結
- 由 Emma 核准，2026-11-29。
- 執行順序：**本註冊凍結 → 執行已核准的 Inkling 補跑（確認餘額後）→ Gate/Rank**。Muse 補跑與正式 eval 維持 HOLD。
