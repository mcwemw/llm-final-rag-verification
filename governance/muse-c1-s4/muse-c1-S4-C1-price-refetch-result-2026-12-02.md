# C1 價格重抓結果（Jimmy 報告 + 5A10 Checker 立場,2026-12-02）

> Jimmy 執行唯讀重抓(0 API/0 付款)並提交結果。5A10 **收到文字報告,但未收到證據 zip** → 依「報告≠已獨立驗證」紀律,**不蓋 C1 MET 橡皮圖章**;記錄 + 標待驗。

## 1. Jimmy 報告（2026-12-02 15:24 UTC 重抓）
- S2 使用的 **6 個來源全部重抓,皆 HTTP 200**;沿用 S2 驗收過的 `validate_s2.py` 價格抽取規則(原樣,未改寫)。
- **4 個有價來源**(pricing 總表 / 模型頁 / 模型頁 .md / app skuInfos serverlessModes·default)= Standard **1.25 / 0.15 / 4.25**(uncached / cached / output,USD per 1M)→ **與凍結表 `cost_pricing_table.json`(SHA-256 `3de23cd506d6f3aae494afc4010ae7607eec82c1cee38b9452066bf019c57345`)完全一致,差異 0 項**。
- Priority 參考價 1.875/0.225/6.375 亦一致(不使用)。
- 模型頁 .md snapshot 與 S2 版本**逐位元相同**(`d935dba5…`);HTML 頁 SHA 因動態內容不同 → 以抽出的價格為準。
- API 文件仍載 `usage.prompt_tokens_details.cached_tokens` 與 `reasoning_tokens`;prompt caching 仍預設開。
- **結論(Jimmy)**:價格未變 → 凍結表不需退 S3。
- 附件:`C1_price_refetch_20261202T152414Z.zip`(SHA-256 `b1d8f353fd4b58b8f268969c6653cdef95568ef4dfe59f72967a742f7c8bc4f1`),含 6 份 snapshot、抓取紀錄、比對腳本+輸出、SHA256SUMS。

## 2. 5A10 Checker 立場
- ⚠️ **證據 zip 未送達 5A10**(本次訊息無附檔);凍結表 `cost_pricing_table.json` 也在 Jimmy 執行環境、不在 5A10 workspace。→ **5A10 無法獨立做檔案級核對**(6 snapshot / 比對輸出 / 檔案 SHA / 凍結表 SHA)。
- 可核的對照:Jimmy 引用的凍結表 SHA `3de23cd5…c57345` 與正典記載 `3de23cd5…7345` 前後綴一致(非全碼比對)。
- **方法合理**(重抓 6 源、沿用已驗收 validate_s2.py、以抽出價格比對、0 差異),報告可信;但**「可信」≠「5A10 已獨立驗證」**。

## 3. 建議裁定（Emma）
- **(a)** Emma 接受 Jimmy 報告 → **C1 MET**(價格未變,凍結表有效);或
- **(b)** 將 `C1_price_refetch_20261202T152414Z.zip` 送 5A10 → 5A10 驗 zip SHA + SHA256SUMS + 比對輸出 + 抽出價格 == 1.25/0.15/4.25 → 再判 C1 MET。
- 殘留(Jimmy 提):凍結規則要「S5 前重抓」;本次證明**今日**價未變。**若 S5 距今較久,Emma 裁定執行前是否再抓一次**。

## 4. Emma 裁定（2026-12-02,權威)→ C1 PASS
- **選 (a):接受 Jimmy 報告 → C1 price refresh = PASS/MET**(6/6 HTTP 200、4 有價源一致 Standard 1.25/0.15/4.25、凍結表 `3de23cd5…c57345` 0 差異、model .md snapshot 逐位元同)。未退 S3、凍結表不改。
- **S5 再抓條件化裁定**:①本次=2026-12-02 15:24Z C1 價格核驗;②S5 若短時間內執行且無變動通知 → 沿用本次;③S5 延後/跨較長時間/收 Fireworks 變動通知 → S5 前重抓 Standard pricing;④**S5 執行前必確認實際價仍 == 凍結表,不一致 → 停並退 S3**。
- 註:API 文件仍載 cached_tokens/reasoning_tokens、caching 預設開 → 與 B1 實測互相支持,**但屬不同證據,分別保存**。

## 5. 稽核界線（Emma 2026-12-02,重要)
- **C1 PASS = 「依 Jimmy 提交之重抓摘要作出的裁定」,非「Emma/Checker 已親自讀取 ZIP 內部檔案」。**
- Emma **未**直接讀 ZIP → **不**把 ZIP SHA `b1d8f353`、6 份 snapshot、比對輸出描述為「已親驗」。
- **第二方證據稽核仍待完成**:需讓 **5A10 Checker 對附件獨立驗證**(zip SHA + SHA256SUMS + 比對輸出 + 抽出價 == 1.25/0.15/4.25)。**5A10 待收 zip 即可執行;目前 zip 未送達 5A10。**

## 6. 常設要求（Emma 2026-12-02)
1. **Jimmy 保留** C1 ZIP + 6 份來源 snapshot + 抓取紀錄 + 比對腳本 + 輸出 + SHA256SUMS,維持**唯讀**。
2. 下次查 **A1 Payment Method** 時,同時記錄**最新 prepaid balance + Auto Reload 狀態**(並截最新餘額/畫面,閉合 A1 警示核對)。
3. **B1 帳本保留 upper-bound 與 exact estimate 兩個欄位**,月底再對帳(不覆蓋歷史)。
4. **不因 B1、C1 通過而啟動 Muse C1 三-run**。

## 6.5 第二方證據稽核 — 5A10 Checker zip 獨立驗證（2026-12-02,Emma 送 zip 後）
- **zip SHA** = `b1d8f353fd4b58b8f268969c6653cdef95568ef4dfe59f72967a742f7c8bc4f1` ✅(與聲稱相同)
- **SHA256SUMS** `shasum -c` → **10/10 OK**(6 sources + c1_compare.py + output + fetch_log + 自身)✅
- **fetch_log**:6 源皆 **HTTP 200**(2026-12-02T15:24:14–18Z),各帶 URL + 位元組數 + SHA-256 ✅
- **c1_compare_output.txt**:4 有價源(S-PRICING/S-MODEL/S-MODEL-MD/S-APP-SKU)new=(1.25,0.15,4.25) **MATCH**;2 doc 頁無費率;**RATE SOURCES DIFFERENT: 0**;引用 frozen SHA `3de23cd506…c57345`=正典一致;S-MODEL-MD `bytes_identical_to_S2=True`;Priority 1.875/0.225/6.375 MATCH;API 文件載 cached_tokens+reasoning_tokens=True、caching 預設開=True ✅
- **原始 source 親驗(非只信 output)**:5A10 grep `sources/fireworks_pricing.html` → `1.25`/`0.15`/`4.25` 確與「Muse Spark Open / Standard」同現 ✅
- 🔴 **結構限制(不阻斷)**:凍結檔 `cost_pricing_table.json` 本體在 Jimmy 執行環境、**非 5A10 持有**;compare 聲稱其 SHA=`3de23cd5…`(對上正典)+ 值=(1.25,0.15,4.25)。5A10 驗到「重抓源含該價 + 0 差異 + 引用 frozen SHA 對上正典」,但**凍結檔本身未由 5A10 直接 hash**。
- **判定**:C1 第二方證據稽核 **PASS**(可得證據全核);殘留僅凍結檔本體不在 5A10(與 C1 一貫限制相同,非新問題)。

## 7. 狀態
**C1 PASS(Emma 裁定 + 5A10 zip 第二方稽核 PASS;凍結檔本體仍在 Jimmy 環境)** · B1 MET · A2 HOLD · A1 警示待最新餘額/畫面核對 · Muse C1 三-run HOLD·INTENTIONAL · $8 未動用 · S4 NOT AUTHORIZED · 0 API/0 付款。
