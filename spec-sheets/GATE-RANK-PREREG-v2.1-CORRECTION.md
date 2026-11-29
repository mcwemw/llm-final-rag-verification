# Gate + Rank 預註冊 — v2.1 程序更正紀錄（Procedural Correction）

> **性質**：程序更正紀錄，**不修改任何規則**，也**不覆寫、不 amend** v1／v2。
> `spec-sheets/GATE-RANK-PREREG.md`（v2 內容）原樣保留；v1、v2 的 commit 與版本歷史全部保留。
> **決議（Emma，2026-11-29）**：採方案 A —— Inkling C1 共三個 protocol runs：既有 Phase 1 一個，加上 Stage 2 C1 兩個。三個 runs 均納入本次 Gate／Rank，依 v2 規則計算；**不另花 US$0.82 重跑**。
> 原則：程序透明優先於形式上完美的時間線。**結果可以採用，但程序偏差不會被良好表現抵銷。**
>
> **v1（`4c1bc50`，08:26:16）是本次分析唯一合法的 pre-data 錨點。**

## 1. 更正事項

v2 檔案與兩個 v2 commit 訊息把 v1、v2 都描述為「在任何補跑 API 呼叫之前凍結（pre-data）」。**這對 v2 不正確。**

| 版本 | Commit | 公開時間（+08:00） | 與補跑的先後 | 正確描述 |
|---|---|---|---|---|
| v1 | `4c1bc50036c24756fa528f79fba434531c8e12cb` | 08:26:16 | 補跑（08:40:34）**之前** | pre-data frozen ✅ |
| v2 | `c1af62aada6de0443d181b7ff341f368d40ea466` | 08:57:13 | 補跑開始**之後**（protocol run 2 進行中） | **不是** pre-data |
| v2（final） | `02f97185ae038359178ce5e04af2e7319c08f403` | 09:00:17 | 同上 | **不是** pre-data |

需要更正的原文：
- v2 檔頭的「v1 與 v2 **皆在任何補跑 API 呼叫之前**凍結」。
- v2 Changelog 的「兩版皆在任何補跑 API 呼叫之前凍結（pre-data，非事後調參）」。
- commit `c1af62a` 訊息中的 "still before any backfill"。
- commit `02f9718` 訊息中的 "still pre-data"。

**更正後的表述**：
- v1 在補跑前凍結。
- v2 在補跑開始後才公開。
- 自本紀錄起，不得再把 v1／v2 兩版都描述為 pre-data frozen。

v2 的規則內容本身不變，仍是唯一有效版本。

## 2. 完整時間線（2026-11-29，+08:00）

時間來源：
- **[G]**：公開 git commit 時間。
- **[L]**：執行端本機紀錄，包括 `runs/stage2_c1.log`、`judge_calls.jsonl` 的 `t` 欄位、檔案 mtime，以及執行 session 的時間戳記錄。
- **[J]**：Jimmy 自述。

| 時間 | 事件 | 來源 |
|---|---|---|
| 08:26:16 | v1 公開：`4c1bc50`，SHA-256 `fbe95734…f74f` | [G] |
| 08:37 | Jimmy 收到 Emma 的 GO 訊息（「請直接進入已核准的 Inkling 補跑」） | [J] |
| 08:39:47 | GO 訊息轉入執行 session | [L] |
| 08:39:55–08:40:01 | 驗證 v1：公開 `ls-remote` 對得上 `4c1bc50`；從 GitHub Raw（未登入）取得檔案，SHA-256 = `fbe95734…f74f`，一致 | [L] |
| 08:40:28 | 寫下補跑前分析說明（第 3 節），SHA-256 `06a2e254…5dd2` | [L] |
| **08:40:34** | **Inkling C1 開跑**：run_id `20261129T004034Z_calib_v1.1_fireworks`，`--max-cost-usd 1.00` | [L] |
| 08:40:47 | 第一筆 judge call（protocol run 2 開始） | [L] |
| 08:41:21 | 建立報告程式 `prereg_report.py`（此時尚未產生任何輸出） | [L] |
| 08:41:27 / 08:41:31 | **程式測試時看到 run 2 的部分資料**（見第 4 節） | [L] |
| 08:41:45 | 回報 Jimmy「補跑已在背景執行」，內容不含任何 Inkling 新數字 | [L] |
| **08:57:13** | **v2 公開（`c1af62a`）——補跑已開始約 17 分鐘** | [G] |
| **09:00:17** | **v2 final 公開（`02f9718`）** | [G] |
| 約 09:00 | Emma 發出 v2 訊息，要求「v2 公開驗證完成前，不得啟動任何 API 呼叫」。執行端當時未處理，補跑持續進行 | [J] |
| 09:05:36 | protocol run 2 最後一筆 judge call | [L] |
| **09:05:42** | **protocol run 3 第一筆 judge call**：在 v2 公開與 Emma 09:00 訊息**之後**開始，且**未先驗證 v2** | [L] |
| 09:31:20 | protocol run 3 最後一筆 judge call | [L] |
| 09:31:23 | runner 結束（exit=0）；推算花費 US$0.8243，未超過 US$1.00 上限 | [L] |
| 09:31:31 | 首次在完整資料上計算 Gate／Rank | [L] |
| 15:05:44 | Emma 的 09:00 訊息轉入執行 session，開始評估影響 | [L] |
| 15:20 | Jimmy 確認 GO 訊息收到時間為 08:37 | [J] |

Gate／Rank 結果在 Emma 做出 A／B 決議之前，**沒有**傳給 Emma 或團隊。

**限制**：[L] 是執行端本機的時間紀錄，不是第三方可驗證的時間戳。可以獨立驗證的只有 [G]，以及檔案內容的 SHA-256。

## 3. 開跑前（08:40:34 之前）的獨立紀錄

- **檔案**：`spec-sheets/prereg-evidence/ANALYSIS_NOTE_before_inkling_c1.md`
  - 與執行端本機原檔位元級相同。
  - 檔內 `Written: 2026-11-29T00:40:28Z`，即 08:40:28 +08:00。
- **SHA-256**：`06a2e254eaf6603906166a3d5b9284d5595d997ea0d55414bf1ee94722075dd2`
- **內容**：依 v1 寫下 7 項實作解讀。
- **限制**：開跑前只存在執行端本機，並未在開跑前公開或傳給他人。可以驗證的是內容與雜湊，08:40:28 的時間只有 [L] 佐證。

這份分析說明與 v2 六項修訂的對照：

| v2 修訂 | 開跑前的依據 | 對照結果 |
|---|---|---|
| 1. 分析單位（維持） | v1 公開（08:26）；分析說明第 3、4 項 | 一致 |
| 2. FE／Gold Agreement（維持） | v1 公開；分析說明第 2、4 項 | 一致 |
| 3. Determinism 操作化 | ddof=1、±0.005 已在 v1；正類 = gold hallucination、分數 < 0.5 見分析說明第 1 項 | 一致 |
| 4. Invalid Rate 改為 per-run ≤1% | v1 是 3 runs 聚合判定，另報 per-run；分析說明照 v1 | **執行端在開跑前沒有 per-run 判定的紀錄** |
| 5. Cost 改為 token × 固定定價表 | 分析說明第 6 項照 v1 寫成「帳單差額」 | **與 v2 不同。執行端在開跑前沒有 v2 口徑的紀錄** |
| 6. 未滿 3 runs 為 INCOMPLETE | 分析說明第 7 項：Muse 只有 1 run，不排名 | 一致 |

**Emma 裁決（2026-11-29）**：
- v2 六項規則中，只有 **4/6**（#1、#2、#3、#6）有開跑前紀錄。
- **#4（per-run Gate）與 #5（token × 定價表）屬於後置 refinement**，不得倒推為事前預註冊。
- 沒有其他 08:40 之前的獨立紀錄，可以證明六項規則全部在開跑前凍結。

## 4. 揭露：開跑後、完成前看到的部分資料

報告程式在開發測試時，讀到了正在寫入的 `stage2_inkling_cited_span`。

**08:41:27 的輸出**
- 輸出：`inkling: runs [1, 2] gate invalid 0/206 pass=None`。
- 隨後因 run 2 的部分值為 None 而格式化錯誤。

**08:41:31 的輸出**
- 輸出：`run 2: invalid 0/6  FE 0/0  GA 3/6  F1 0.0000  AUROC N/A  cost $0.0129`。
- 即 protocol run 2 的前 6 筆：invalid 0/6。
- 同一輸出還列出由此得到的暫時值：`N common-valid: 6`。

**這份部分資料之後的處理**
- 08:41:30 對報告程式做了顯示修正：None 改印 N/A。
- 08:41:36 加上 `provisional` 標記：有候選未滿 3 runs 時，排名一律標示為暫定。
- 兩處都是顯示或標記上的修改，**沒有改變任何指標定義、門檻、容差或排序規則**。

**接觸範圍**
- 這兩次輸出只出現在執行 session 的工具輸出中。
- 沒有轉述給 Emma 或團隊。
- v2 的規則內容不是由執行端提出的。

此後直到 09:31:23 補跑結束，執行端只看過 `stage2_c1.log` 的進度列（筆數與累計花費），沒有看任何品質指標。

**Emma 裁決（2026-11-29）**：
- 保留本節揭露：invalid 0/6、GA 3/6、N common-valid 6。
- 列為**低但非零的污染風險**。
- **不得宣稱本次評估為 fully blind。**

## 4a. Run 3 裁決（post-stop）

Protocol run 3 的第一筆 judge call 在 09:05:42，晚於 Emma 約 09:00 的停止令（「v2 公開驗證完成前，不得啟動任何 API 呼叫」）。

**Emma 裁決（2026-11-29）**：核准本次 Inkling 分析附完整揭露採用，並明確區分三個層面：

| 層面 | 裁決 |
|---|---|
| Admissibility（資料可否採用） | **GO** |
| Procedural compliance（程序是否合規） | **不合規** |
| Evidence integrity（證據完整性） | **不得宣稱 run 3 在停止令之前啟動** |

此裁決**只適用本次分析，不構成未來先例。**

## 5. Run 對應與原始紀錄雜湊

原始紀錄全部保留在執行端，未公開，因為 `scores.jsonl` 含 claim 文字。

| Protocol run | 來源 | run_id | code |
|---|---|---|---|
| 1 | `phase1_inkling_cited_span` run 1 | `20261128T095702Z_calib_v1.1_fireworks` | `97b68011`，clean |
| 2 | `stage2_inkling_cited_span` run 1 | `20261129T004034Z_calib_v1.1_fireworks` | `774b4819`，clean |
| 3 | `stage2_inkling_cited_span` run 2 | 同上 | 同上 |

judge 程式碼在 `97b6801` 與 `774b481` 之間沒有差異。

| 檔案 | SHA-256 |
|---|---|
| `stage2_inkling_cited_span/scores.jsonl` | `bb0207a6e13ace387e5284923e6f752e396715f181f76a21f07648e40a0c4f3f` |
| `stage2_inkling_cited_span/judge_calls.jsonl` | `ef6c28c3e6096cb8f505226659e3b0be76c04dec5d86b5f11a56b9fdfe46f410` |
| `stage2_inkling_cited_span/manifest.json` | `dbd3c460b5d5578f5c41dc2e8575f77a26a0031f9e09e73bea4d831bcc49a925` |
| `stage2_inkling_cited_span/summary.json` | `9c1f21e3fe15e053b667cb79c2e80a3956ba3cb3a933aafb2639dcf8c6e95d00` |
| `phase1_inkling_cited_span/scores.jsonl` | `6cf929f7667477ad14defaf8eda9edabf953738b536623101a2efe990a49f389` |
| `phase1_inkling_cited_span/judge_calls.jsonl` | `22c4ed3af244360eb28ddac49fe2ce4344aef2350a8e281c9e3240f82c0c3c95` |
| `phase1_inkling_cited_span/manifest.json` | `3233fe4ad79b16c6a64f362c74236fc2ab7f4f65f7670167ab70613d1234fa09` |
| `phase1_inkling_cited_span/summary.json` | `77f85c61040260499b63d768767be3baccecd4b20df3187fdce2d31a9e590973` |
| `stage2_c1.log` | `f0bc23f7d2914118e35147ff6c8e6ae34353a8a6b7c4333cbb32da470971c389` |

## 6. 成本口徑限制與 Muse 前置條件

- runner 目前每筆只記錄 `prompt_tokens`、`completion_tokens`、`reasoning_tokens`，**沒有記錄 cached input tokens**。
- 因此 Inkling C1 的推算花費 US$0.8243 是以全部 input 按未快取單價計算，**不是精確的成本重建**。
- 同期 Fireworks 帳單增加約 US$0.71（Inkling 月度累計 US$0.35 → US$1.06，屬旁證，不能拆分到各 run）。
- v2 要求的「token × 固定定價表」目前缺少實際單價表。

**Muse 開跑前必須完成**（Muse C1 維持 HOLD）：
1. 提交 Cost 定價表：列明 input／cached input／output 單價、來源與日期、計算口徑，並在 Muse 開跑前公開、記錄雜湊。
2. 提交 token logging schema：至少逐 call 記錄 input、cached input、output、reasoning tokens，以及 retry／superseded calls。
3. cached tokens 未記錄的 run（含本次 Inkling C1、Phase 1 各 run），在報告中標示為「推算，上限估計，非精確重建」。

## 7. 決議紀錄

| 項目 | 決議 |
|---|---|
| Inkling C1 runs | Inkling C1 共三個 protocol runs：既有 Phase 1 一個，加上 Stage 2 C1 兩個。三個 runs 均納入本次 Gate／Rank，依 v2 計算，並附本更正紀錄 |
| 重跑（約 US$0.82） | 不執行 |
| v1／v2 | 原樣保留，不覆寫、不 amend |
| 原始實驗資料 | 全部保留 |
| pre-data 錨點 | 只有 v1（`4c1bc50`） |
| v2 #4、#5 | 後置 refinement，不得稱為事前預註冊 |
| Run 3 | Admissibility GO／Procedural compliance 不合規／不得宣稱在停止令前啟動；不構成先例 |
| Run 2 peek | 低但非零的污染風險；不得宣稱 fully blind |
| 本紀錄的合併 | 以 PR 方式（base `prereg/gate-rank`），審查核准後才 merge；不直接 fast-forward，不以 main 為目標 |
| 下一步 | 先交付 Inkling C1 完整 Gate／Rank 結果供獨立複核；Muse 維持 HOLD，定價表與 token logging schema 排在其後 |
