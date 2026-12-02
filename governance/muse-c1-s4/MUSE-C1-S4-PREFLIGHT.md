# Muse C1 — S4 Pre-flight Gates(A1–H1,Emma 正典 2026-12-02)

> 獨立於 Execution Authorization(見 `MUSE-C1-S4-EXECUTION-AUTHORIZATION.md`)。**A1–H1 全部通過** → 才餵入 Emma 一次性書面雙重授權。**任一未過 → 維持 HOLD,不啟動三次正式 API runs。** 純治理核對,5A10 不碰 API/credits。現況(Checker 5A10 重算 2026-12-02,見 `muse-c1-S4-H1-checker-recompute-2026-12-02.md`):**A1 / D1-b / E1 / F1 / H1 通過**;**A2 / C1 PARTIAL、B1 NOT MET、G1 ✅ MET(文件落地 Checker PASS 2026-12-02)** → **整體仍 HOLD / S4 NOT AUTHORIZED**(卡 A2+C1+B1)。

| 閘門 | 負責者 | GO 判定標準 | 狀態 |
|---|---|---|---|
| **A1** Fireworks 帳號復權 | Emma / Jimmy | 帳號確實解除停權,能正常使用 Fireworks API(附證) | ✅ MET(Checker 12-02;警示待查) |
| **A2** API key + credits | Emma / Jimmy | 執行環境有有效 API key,帳戶有足額 credits | 🟠 PARTIAL(credits $3.15<$8) |
| **B1** cached-split 行為 | **Provider 文件優先** | 確認 Muse 是否回 cached-token split + 缺欄位時的預期結果 | ✅ **MET(Checker PASS 2026-12-02)**:v2 probe(SHA 1a94c396,Emma 本機執行)實證 muse-spark-open serverless **body 回 cached split**(CALL B body cached_tokens=832=header,>0)→ harness 讀得到 → missing-split→HOLD 風險解除。詳 `muse-c1-S4-B1-verdict-2026-12-02.md` |
| **C1** price table | Jimmy | 執行環境有凍結 muse-spark-open Standard pricing,對應 S2 證據 `3de23cd5` | ✅ **PASS/MET — Emma 裁定 2026-12-02 + 5A10 zip 第二方稽核 PASS**(zip `b1d8f353`✅、SHA256SUMS 10/10✅、6 源 HTTP200✅、compare 0 差異、原始源親驗含 1.25/0.15/4.25;凍結檔本體仍在 Jimmy 環境、非 5A10 直接 hash)。重抓 6/6 HTTP 200;4 有價源一致 Standard **1.25/0.15/4.25**;凍結表 `3de23cd5…c57345` **0 差異**;model .md snapshot 逐位元同;**未退 S3、凍結表不改**。🔴 **S5 條件**:本次=2026-12-02 15:24Z 之核驗;S5 若短時間內執行且無變動通知→可沿用;**S5 延後/跨較長時間/收 Fireworks 變動通知→S5 前重抓**;S5 執行前必確認價仍==凍結表,否則停並退 S3。詳 `muse-c1-S4-C1-price-refetch-result-2026-12-02.md` |
| **D1** reasoning 計費 | Muse 文件 / 帳務證據 | 確認 reasoning tokens 是否另計費 + 實際計價方式 | ✅ D1-a✓ / D1-b CONFIRMED(Checker 12-02) |
| **E1** 輸入與對齊資料凍結 | Jimmy / Emma | 三次實驗用同一份凍結輸入 + 可比 alignment(對齊 Inkling/Nemotron 預註冊協定) | ✅ MET(SHA cf2b53a6 核過) |
| **F1** Rate limit / 執行時間 | Jimmy | 執行條件、限流風險、預期耗時已確認(可 resume、不綁前台) | ✅ MET(歷史基準) |
| **G1** 部分結果治理 | Jimmy / Emma | 中途 HOLD/失敗結果不得當完整實驗、不納判官排名(E8 A′) | ✅ **MET**(PR#16 round-2 Checker D+F PASS 2026-12-02;runbook fail-closed 落地) |
| **H1** 成本上界 | Jimmy 提供證據 / Emma 審核 | reasoning 計費已釐清,或已有可信保守成本上界,足以支持 US$8 | ✅ MET(Checker 12-02:3-run<$8) |

## B1 特別注意 — Probe 不是免費前置(Emma 2026-12-02)
- **優先取 provider 文件 / 既有帳務證據**確認 cached-split 行為。
- **若必須用一次 API probe:該 probe 本身就是真實 API 呼叫**,不能因稱「測試」就視為已獲 S4 授權。**須先有獨立、明確的 probe 執行授權 + 費用上限**(與 S4 三-run 授權分開)。
- 政策確認:第一題成功回應但無 cached split → 計 `upper_bound_all_uncached` → 缺失比例 1/1=100% → 觸發 **HOLD**。此為**預期 fail-closed 行為,非 harness bug**。

### 🟠 call-1 殘留風險(RECORDED 2026-12-02;未接受)
> Emma 要求「列入記錄」。此為 **v2 probe(`tools/b1_probe.py` SHA `1a94c396`)執行前仍存在、無法根除的風險**,記錄於此正典;**尚未由 Emma 接受**,B1 維持 NOT AUTHORIZED。
- **風險**:`--max-cost-usd/CAP_USD=$0.01` 是**腳本送出前的估計檢查,非 Fireworks 端硬性消費上限**。估計假設「輸出成本 = max_tokens(32) × 輸出費率」。
- **成因**:muse-spark-open 為**推理模型**,reasoning token 以 output 費率計(D1)。**未知** Fireworks `max_tokens=32` 是否連 reasoning 一起限制;若否(只限最終答案),**第 1 次呼叫**可能產出超量 reasoning → 實際成本 > 估計、甚至 > $0.01。
- **為何無法事前防**:錢在呼叫完成瞬間已花;v2 的回應後檢查(實際>估計即停)只能**偵測並擋第 2 次**,無法倒帶第 1 次。v1/v2 皆然(provider 行為)。
- **量級界定(Emma 2026-12-02 修正)**:**預期** ~$0.0074(prompt 極簡「reply OK」);**「幾美分」是預期情境,非已證明最大值**。**已證明最大上界 = 剩餘 $3.15 prepaid credits**——依 **prepaid + Auto Reload OFF 有效**之前提(官方文件:credits 耗盡且 AutoReload off → usage 暫停),餘額耗盡即暫停。**$25 spend limit 為另一道 provider 限制,不與 prepaid 餘額混計。** 風險接受不代表超額機率為零。
- **帳號前提 ✅ CONFIRMED(Jimmy 2026-12-02)**:帳號為 **prepaid**(非 post-paid 合約);**A1/A2 的「Payment Method 警示」= 「spend limit 最低要 $25」之通知**,非付款方式/透支問題。→ 「餘額耗盡暫停、最大曝險 $3.15」**帳號特定前提已閉合**(先前僅官方通則,現 + 帳號確認)。
- **零風險選項**:於 Fireworks 後台設**帳號級硬性消費上限**→ provider 端兜底,再執行。
- **裁定狀態**:✅ **ACCEPTED + GO — Emma 2026-12-02 正式書面裁定(選 (a))**。接受風險邊界=最高可能消耗現有 $3.15 prepaid(非「幾美分」);Tier1 無法設 <$25 硬上限,以 prepaid $3.15(餘額耗盡暫停)+ $25 spend limit 為兜底。**B1 v2 probe 執行授權成立**:限 v2 `1a94c396`、≤2 呼叫、$0.01 preflight cap、只用現有 $3.15、不加值/不開 AutoReload/不提 spend limit;Emma 本機執行,5A10 不跑(無 key)。**GO≠B1 MET**(待結果由 Checker 判)。詳 `muse-c1-S4-B1-risk-acceptance-APPLICATION-2026-12-02.md`。

## H1 特別注意 — 財務阻擋不可省(Emma)
`--max-cost-usd 8` = harness 預算防線,**≠ provider 保證帳單 ≤ US$8**。reasoning token 計價方式不清 → 不能認定此上限足夠保守。**月底對帳不能代替執行前成本驗證。** 解除路徑見 `MUSE-C1-S4-COST-UPPER-BOUND.md`(reasoning 計在 max_tokens 內且 output 費率 → 可建上界;否則無可信上界 → 不授權)。

## 現況評估 — Emma 逐閘 Checker 裁定(2026-12-02,權威)
| 閘 | Emma 裁定 | 說明 |
|---|---|---|
| A1 | ✅ MET(Checker 12-02) | 無停權/欠款;412 反推算術核過(3.15+2.8546−5.00≈$1.00 初始額耗盡,非欠款/非 spend limit);Prepaid $3.15、Auto Reload Off、Tier1 $25。**尾巴 ✅ 已解(Emma/Jimmy 2026-12-02)**:先前所謂「Payment Method 警示」實為**截圖最下方剛好被一個 error toast(「spend limit 最低要 $25」,Tier1 設 <$25 被拒)視覺疊到 Payment Method 區塊**所致的誤讀——**Payment Method 本身無警示、無問題**;帳號確認 prepaid。A2 加值仍另案 HOLD(此澄清不等於授權加值) |
| A2 | 🟠 PARTIAL | `.env` 有 key **≠ key 已驗證有效 ≠ credits 足額**;Auto Reload OFF;加值須另取費用授權。**餘額**:probe 前 $3.15 → probe 後約 **$3.148–3.149**(Jimmy 2026-12-02;下次查 Payment Method 警示時一併截新餘額) |
| B1 | ❌ NOT MET | 文件+Phase1 log 不足;保留 1claim×2次/獨立 probe 資料夾/US$0.10 方案,**但目前不授權執行** |
| C1 | 🟠 PARTIAL | SHA `3de23cd5…7345` Jimmy-attested,待執行環境+檔案核對;**S5 前必重抓價格頁,單價變動退 S3** |
| D1 | ✅ D1-a✓ / D1-b CONFIRMED(Checker 12-02) | **D1-a**=cost 只算 completion、I5 鎖 reasoning⊆completion ✅;**D1-b**=Checker 從 d1b token 自算,all_uncached/cached_floor/reasoning_not_billed 逐位吻合;帳單 $1.502 ≫ reasoning-not-billed $0.698 → **reasoning 以 output 費率計費**。逐-token 精確對帳因帳單無分項=不可得(依 ⑥ 記為限制,不宣稱精確通過);對 H1 公式 completion×$4.25 已足。D1 ≠ H1 |
| E1 | ✅ MET(限定範圍) | 公開 claims SHA `c192d531…`、207 claims、32 bundles、harness `59d61eb` 有 Checker 獨立佐證;**其餘完整輸入+程式檔 SHA 清單仍須整理** |
| F1 | 🟢 MET(歷史基準) | 接受 Phase1 歷史資料作執行規劃依據;**須保留來源,不將歷史 rate limit 視為未來保證** |
| **G1** | ✅ **MET（文件落地）** | 原則已核准(halt→INCOMPLETE·已完成 run 僅描述不排名·ClaimFailed=error 不當零分·resume 前審·**只有 Emma 可核准 `--clear-halt`**)。**文件落地已驗**:PR#16 round-2 Checker **D+F PASS**(2026-12-02),封存指令 fail-closed(V1 佔位符/靜默 + V2 tee 掩蓋 checksum 失敗 雙漏洞關閉)。**餘**:實際執行合規(正式跑後驗) |
| H1 | ✅ MET(Checker 12-02 獨立重算) | **提交上界 = aggregate p95 US$5.85**(Jimmy 2026-12-02 校正口徑;point 5.59 / all-cached 4.29)。5A10 從原始 200-claim CSV 自算:3-run point all-uncached **$5.587(≈5.59)** / all-cached **$4.295(≈4.29)** / 按 207 放大 **$5.782**,逐位對上 Jimmy;**$5.78 是 5A10 的 207-scaled 點估計、非提交上界,勿與 p95 $5.85 混用**。全部 < $8,H1 MET 不變。calls/claim=2.000 實測、reasoning 85%⊆completion、avg 808tok/attempt≪4096。**Caveat**(非阻斷):①p95 $5.85 的 CV 借 Inkling 跨模型代理 → **不列為 5A10 獨立驗證結果**(但點估計/上界均 <$8,結論不依賴它) ②guard-ceiling 理論最壞 $22(重 reasoning 長尾→partial 不超支) ③成本數字 Jimmy-sourced,Emma 尚未獨立再驗。詳 `muse-c1-S4-H1-checker-recompute-2026-12-02.md` |
> **註(Emma):E1、F1 的 MET 有明確範圍,不代表所有底層資料與未來執行條件均已獨立驗證。**

## Emma 最終裁定(2026-12-02,權威)

### D1 拆兩命題
- **D1-a** reasoning ⊆ completion_tokens → **成立**(5A10 另從 merged cost_guard.py 驗:cost 只算 completion、I5 鎖 reasoning⊆completion,無重複計)。
- **D1-b** Fireworks 帳單 output 計費量 ↔ completion 合計相符 → **待確認**(免 API)。步驟:①取 Phase 1 Muse 原始 usage ②取相同時間區間 Fireworks 帳單明細 ③比對 Muse completion token 合計 vs 帳單 output 計費量 ④排除其他模型/執行/帳單調整 ⑤若帳單用不同計量單位須先說明換算;**⑥若無法精確對應→明確記錄差異及限制,不得推定已通過**。**不能只看總金額相近就判通過。**

### H1 依賴鏈(D1 必要非充分)
`D1-a 成立 → D1-b 待 → H1 待 → Emma 核准財務風險 待`。D1-b 通過只消除 reasoning 漏算疑慮,**不自動解 H1**。H1 另需 6 檢查:①input/output pricing 與執行環境凍結表一致 ②cached/uncached input 正確計算 ③三 run 成本按 **600 有效 claim**(3×200)計 ④失敗 attempt/transport failure/重試全納入 ⑤p95 須為 **aggregate、非單筆×600**(**已結 2026-12-02:$7.41=單筆×600 之誤,Jimmy 撤回;aggregate p95=$5.85,因 CV 借 Inkling 跨模型代理 → 不列為獨立驗證結果**) ⑥budget_ledger 停止機制與估算假設一致。

### G1 三層(原則已核准,勿再列待裁定)
- **原則(6 條,正式採用)**:①halt→C1 INCOMPLETE/HOLD ②已完成 run 僅描述性、須標 partial/incomplete、不進正式排名 ③ClaimFailed=error,不得當零分或有效評分 ④resume 前須審 halt 原因/ledger/已完成結果/剩餘預算 ⑤Jimmy 不得自行清 halt 或自動恢復,**只有 Emma 能批准 `--clear-halt`** ⑥**不覆寫既有 partial outputs,保留完整執行與追溯紀錄**。
- **文件/runbook 更新**:✅ **完成**(PR#16,head `b59dd504`;6 條落實 + 封存指令 fail-closed)。Checker 重驗 **D+F PASS**（靜態 8/8 + 獨立 dry-run 6/6，V1+V2 關閉；見 `muse-c1-S4-G1-checker-acceptance-2026-12-02.md`）。**Emma 2026-12-02 裁定 G1 → MET。** ✅ **PR#16 已 merge**（Jimmy 2026-12-02 併入 `feat/judge-pilot`,merge commit `c43e9e2`,parents `59d61eb`+`b59dd504`,merge tree==`b59dd504` tree `9af490bc`,僅 runbook +57/−2,`main` `a4ddad09` 未動);**5A10 post-merge 獨立複查 PASS**。**G1 完全閉合。**
- **實際執行合規**:正式跑後再驗。

### 修訂工作序(除 B1 外全程無 API)
| # | 工作 | 負責 | 需 API |
|---|---|---|---|
| 1 | A1 Billing 帳號狀態查證 | Jimmy | 否 |
| 2 | D1-b Phase 1 帳單對帳 | Jimmy 提供·Checker 核對 | 否 |
| 3 | H1 成本模型獨立重算 | Jimmy 提供原始數據·Checker 重算 | 否 |
| 4 | E1 完整 SHA 凍結清單 | Jimmy | 否 |
| 5 | F1 歷史執行證據封存 | Jimmy | 否 |
| 6 | A2 credits 狀態與加值需求 | Emma/Jimmy | 否 |
| 7 | B1 probe 授權申請 | Jimmy 提案·Emma 核准 | **核准後才是** |
| 8 | G1 文件/runbook 更新 | Jimmy | 否 |

### 最終裁定(省錢優先序)
**先不要花錢做 B1 probe。** 優先完成 **A1 Billing 查證 + D1-b 歷史帳單對帳**(皆免 API)。D1-b 成立 → **Checker(5A10)獨立重算 H1**;**只有 H1 也成立,才有資格進入授權審查**。避免為驗證一個可能可從歷史帳單回答的計費問題,再額外消耗一次 API 費用。

## 判定
A1–H1 全綠 → 進 Emma 一次性書面雙重授權(API 執行權 + credits≤US$8,分開明文)。任一未綠 → **HOLD**,不啟動三次正式 API runs。目前(2026-12-02 晚,Emma 逐閘裁定後):**A1 MET · A2 🟠 PARTIAL(credits $3.15<$8) · B1 ✅ MET(probe PASS,body 回 cached 832)· C1 ✅ PASS/MET(重抓 0 差異,Emma 接受;附 S5 條件)· D1 D1-a✓/D1-b CONFIRMED · E1 MET · F1 MET · G1 ✅ MET · H1 MET** → **僅剩 A2(加值 = 財務,Emma 拍板;需到 ≥$8)未綠**。A2 綠後 A1–H1 全綠 → 才進 Emma 一次性書面雙重授權(API 執行權 + credits≤US$8)。在此之前整體維持 **HOLD / S4 NOT AUTHORIZED**。
