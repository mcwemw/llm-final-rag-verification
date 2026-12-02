# EXPERIMENT COST LEDGER — RAG Faithfulness Gate (535106)

> 研究成本的**正式追溯紀錄**,非估算表。目標 repo:`mcwemw/llm-final-rag-verification`(root)。
> 分攤依 §6a:費用由小組提出、另行處理分攤。所有金額以 **USD** 為準,NT$ 僅括號參考(匯率 ~31.9)。
>
> **三態嚴格區分 — 不得混用:**
> - 🟥 **已實際支出 (SPENT)**:API 已扣款、有 usage 佐證。
> - 🟨 **已核准未支出 (APPROVED / NOT SPENT)**:金額已核准、尚未執行;不得當成已支出。
> - ⬜ **尚待核准預估 (PENDING ESTIMATE)**:僅估算,未經核准、未執行。
>
> 欄位缺值標 `待補`,**不得以假值填充**(= fail-loud)。

---

## 🟥 已實際支出 (SPENT)

| 日期 | 階段 | Provider | 模型 | Dataset / Manifest SHA | 筆數×重複 | Context | Input tok | Output tok | Reasoning tok | 費用 USD | 執行者 | 墊付者 | Usage 佐證 | 狀態 / 備註 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-27 | Smoke + 單篇實測 | Fireworks | Muse-Spark-Open (+smoke) | calib_v1.1 / 待補 | 1 回答(9 句)×1 | cited_span + all_docs 各試 | 待補 | 15,869¹ | 13,714¹ | ~0.30² | Jimmy | Jimmy | 待補(Fireworks usage 截圖) | 已發生,**待 §6a 分攤** |

¹ 僅 Muse all_docs 單篇實測的 token(reasoning 佔 output 86%);smoke 部分 token 待 Jimmy 補。
² $0.30 = smoke + Muse 單篇**合計**近似值;拆分明細待 Jimmy 補 usage。

| 2026-12-02 | B1 v2 probe | Fireworks | muse-spark-open | 合成 prompt(無語料/無 SHA 綁) | 2×1 | 合成「reply OK」 | 876×2 | 32×2 | 29×2 | **$0.002462**(保守上界) | Emma(本機) | Emma 自付 | `tools/b1_probe_results/b1_probe_result.json`(SHA 6690b868;reqID chatcmpl-310ff6…/192611…) | **SPENT: US$0.002462 (conservative upper-bound estimate; exact usage-based estimate US$0.001547; pending provider invoice reconciliation).** [Emma 裁定 2026-12-02] 月底取得帳單後再更正實際支出,**保留原始估算與更正軌跡,不覆蓋歷史**。v2 SHA 1a94c396;2 calls 200;Checker B1=PASS。餘額:probe 前 $3.15 → 理論 ~$3.1475–3.1485;**正式以 Provider 顯示值為準** |

**小計(已支出):~US$0.30 + B1 probe ~US$0.0025 ≈ US$0.3025**

---

## 🟨 已核准未支出 (APPROVED / NOT SPENT)

| 日期 | 階段 | Provider | 模型 | Dataset / Manifest SHA | 筆數×重複 | Context | 預算上限 USD | 執行者 | 擬墊付 | 狀態 / 備註 |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-27 | Pilot | Fireworks | Muse + Inkling | calib_v1.1 / 待綁 SHA | 子集 ~60 句×3³ | all_docs(凍結後) | **3.10** | 待定 | Emma 自付(<NT$100)³ | **已核准,尚未執行**。runner `--max-cost-usd=3.10` 硬停;撞頂 fail-loud 記部分、標 incomplete |

³ 需你確認:$3.10(≈NT$99)對應的是**60 句 exploratory 子集**(非全 207×3,全跑是下方 Pending 的 $7.7–9)。若 scope 不同請更正。

**小計(已核准未支出):US$3.10**

---

## ⬜ 尚待核准預估 (PENDING ESTIMATE — 未核准、未執行)

| 階段 | Provider | 模型 | 筆數×重複 | Context | 預估 USD | 備註 |
|---|---|---|---|---|---|---|
| **A2 credit 加值** | Fireworks | —(預付餘額) | — | — | **~5.0**(3.15→≥8) | 🔴**未授權**。非逐-run 消耗=**預付 credit**;待①Payment Method 警示排除 ②Emma 授權。不計入下方「消耗」估算 |
| Pilot(全量) | Fireworks | Muse + Inkling | 207×3 | all_docs | 7.7–9.0 (≈NT$245–290) | 需小組分攤(§6a);未核准 |
| Eval | Fireworks | Muse(**若**選為正式 judge) | 209×3 | all_docs | 6.3–7.6 | 條件性;pilot 選定 judge 後**另案**核准 |

> NIM(Nemotron 等)= 免費,不列成本;若未來轉付費版本再新增列。

---

## 累計總覽

| 類別 | 金額 USD |
|---|---|
| 🟥 已實際支出 | ~0.3025(含 B1 probe ~0.0025,已執行 2026-12-02) |
| 🟨 已核准未支出 | 3.10 |
| ⬜ 尚待核准預估 | 14.0–16.6 + A2 加值 ~5.0(未授權) |

**已承諾(支出+已核准)上限:~US$3.40。** 超出此線的任何執行需新一輪核准。**B1 probe 已執行結案(SPENT,$0.0025,B1=PASS)**;A2 加值未授權。

---

## 記錄規則

1. 每筆 API run 結束後由執行者**當日**補登,附 Fireworks/provider usage 佐證連結或截圖。
2. 狀態只能是 `SPENT` / `APPROVED` / `PENDING` 三者之一,轉態需註明核准人與日期。
3. Dataset 必綁 **manifest SHA**;不同 gold/segmenter 版本分列,不混計。
4. runner 的 `--max-cost-usd` 實際值需與本帳本「預算上限」一致;不一致即為帳實不符,須先對齊再跑。
5. 本檔變更一律走 PR / commit review,**先確認金額與格式再合併**。
