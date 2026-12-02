# C1 — muse-spark-open 價格重抓核對清單（5A10 提供,給 Jimmy 執行;2026-12-02）

> 目的:關閉 C1(PARTIAL → MET)。**唯讀 / 0 API / 0 付款**——只抓公開 pricing 頁 + 比對凍結表,不呼叫推論 API。
> 規則(PREFLIGHT):**S5 前必重抓價格頁;單價若變動 → 退回 S3**。

## 1. 凍結基準(現用值,須被重抓的頁面確認)
- 模型:`accounts/fireworks/models/muse-spark-open`,**Standard** serverless。
- 現用單價(probe v2 `PRICE_IN/PRICE_OUT`、H1 成本模型皆用此):
  - **input(uncached):US$1.25 / 1M tokens**(`1.25e-6` /tok)
  - **output:US$4.25 / 1M tokens**(`4.25e-6` /tok)
  - cached input:若有折扣費率,一併記(H1/probe 採 all-uncached 保守,不靠折扣)。
- S2 凍結證據:`cost_pricing_table.json`,SHA **`3de23cd5…7345`**(Jimmy-attested,待執行環境 + 檔案核對)。

## 2. 重抓步驟(Jimmy,唯讀)
1. 抓 Fireworks 官方 pricing 頁(serverless / per-token),定位 **muse-spark-open Standard** 的 input / output(及 cached,如有)單價。來源建議:`https://fireworks.ai/pricing` 或 `https://app.fireworks.ai/pricing` 或 `firectl`/docs 的 model pricing。
2. **存來源**:抓取當下的 URL + 擷取時間(UTC)+ 頁面快照(HTML 或截圖)+ 該快照 SHA-256。
3. **比對**:重抓單價 vs §1 凍結值($1.25 / $4.25 per 1M)。
4. **核對 S2 檔**:在執行環境確認 `cost_pricing_table.json` 實際 SHA == `3de23cd5…`,且其內單價 == §1。

## 3. 判定
- ✅ **C1 MET**:重抓單價 == 凍結值,且 S2 檔 SHA 核對一致 → 記「價格頁重抓一致,來源+SHA+時間已存」。
- 🔴 **退 S3**:任一單價(input/output/cached)與凍結值**不同** → 依 PREFLIGHT 規則**退回 S3**,重算 H1 成本模型與 `cost_pricing_table.json`,再重跑凍結流程;**不得**用舊價硬跑。
- 🟠 **SHA 不符**:S2 檔 SHA ≠ `3de23cd5` → 先釐清檔案版本(非單純價格變動),查明是否誤換檔。

## 4. 交付(回給 Checker 核)
- 重抓快照 + URL + UTC 時間 + 快照 SHA-256
- 比對表:凍結值 vs 重抓值(input / output / cached)
- S2 `cost_pricing_table.json` 的實測 SHA
- 結論:C1 MET / 退 S3 / SHA 待釐清

## 5. 邊界
- 本步驟唯讀,**不**啟動 Muse C1 三-run、不加值、不動 $8。C1 關閉**不**等於 S4 授權(S4 另需 A2 + Emma 一次性書面雙重授權)。
- 5A10 可代核對「重抓值 vs 凍結值」與「S2 SHA」一致性,但**抓取與執行環境檔案存取由 Jimmy 執行**(5A10 workspace 無該凍結檔/執行環境)。
