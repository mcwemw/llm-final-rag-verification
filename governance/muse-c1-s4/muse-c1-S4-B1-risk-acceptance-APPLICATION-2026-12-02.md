# B1 probe — call-1 殘留風險接受申請（提交 Emma 裁定，2026-12-02）

> 提交者:5A10(Checker)。**本文件是「申請」,不是授權;其存在不改變任何閘門狀態。**
> Emma 裁定:一句「Go」+ 5A10 自標 ledger ACCEPTED 不構成有效授權。須(i)Fireworks 帳號硬上限證據,或(ii)本申請由 Emma 裁定。此為 (ii)。

## 1. 風險陳述（請 Emma 對此明確裁定）
> **接受「單次 call-1 的實際費用可能超過 `$0.01` 的送出前估算額,且該費用無法由腳本事前硬性限制」。**
- `CAP_USD=$0.01` 是 v2 腳本**送出前的估計檢查**,非 Fireworks 端硬性消費上限。
- muse-spark-open 為推理模型,reasoning token 以 output 費率計(D1)。**未知** Fireworks `max_tokens=32` 是否連 reasoning 一起限制。
- 若否,**第 1 次呼叫**實際成本可能 > 估計、甚至 > $0.01;v2 只能**事後偵測並擋第 2 次**,無法事前防第 1 次(錢於呼叫完成即花)。v1/v2 皆然(provider 行為,非腳本缺陷)。

## 2. 量級界定（事實,供裁定參考）
- prompt 極簡(「reply with the single word OK」)→ 觸發大量 reasoning 機率低。
- 僅**單次**曝險(v2 異常即停,不連鎖)。
- 正常 ~$0.0074;病態最壞為**單次幾美分**(2000 tok≈$0.0085、4000≈$0.017);**不透支 $3.15 餘額、非失控**。
- 成本數字 Jimmy-sourced / 費率引自凍結 S2 表;Emma 未獨立再驗。

## 3. v2 既有緩解（已獨立驗證,見 §verification 文件）
- 送出前 `$0.01` 估計 cap;max_tokens=32;回應後檢查 completion≤max/prompt≤bytes/實際≤估計,任一超標即停、不送第 2 次;型別硬化(排 bool/負);非 200 遮 key 不存原文。
- 5A10 獨立跑離線 mock:v2 15/15、v1 5/15(SHA `1a94c396` byte-verified)。

## 4. 無法由 5A10 提供之項目
- **Fireworks 帳號硬性消費上限證據**:屬 Emma 的 Fireworks 帳號後台設定,5A10 無存取權、無法代查/代設。若採路徑 (i),須由 Emma 於 Fireworks dashboard 查核/設定並留證。

## 5. 請 Emma 裁定（擇一,填日期＋簽註）
- [x] **(ii)/(a) 接受殘留風險 + GO** ✅ — Emma 2026-12-02 正式書面裁定。
  - **修正風險邊界**:接受的最大值 = 最高可能消耗現有 **$3.15 prepaid credits**(非「最壞一定只有幾美分」;幾美分=預期情境、非已證明最大值)。Tier1 無法設 <$25 硬上限;以 prepaid $3.15(餘額耗盡暫停,依官方 prepaid+AutoReload OFF 通則)+ $25 spend limit 為兜底,兩者不混計。
  - **執行授權**:B1 v2 GO,版本 `tools/b1_probe.py` SHA `1a94c396`;限此 probe、≤2 呼叫、$0.01 preflight cap、只用現有 $3.15、不加值/不開 AutoReload/不提 spend limit;Emma 本機執行;5A10 不跑(無 key)。
  - **執行前 Emma 5 檢查**:①本機 SHA==1a94c396 ②.env 有效 key(不貼對話)③帳號仍 prepaid、餘額足、AutoReload OFF ④--out 全新資料夾 ⑤任一不符即停、不改用 v1。
  - **GO≠B1 MET**:完成後提交 `b1_probe_result.json`→Checker 判 PASS/BLOCKER/INCONCLUSIVE。
- [ ] ~~(i) 要求硬上限~~(不可行:Tier1 最低 $25)　- [ ] ~~(iii) 維持 HOLD~~

> **裁定人**:Emma　**日期**:2026-12-02　**裁定**:(a) 接受 + B1 v2 GO

## 6. 現況（Emma 2026-12-02 裁定後更新）
B1 v2 probe **已獲書面執行授權(GO)**,但**尚未執行、尚未 MET**;ledger B1 → **APPROVED**(綁 v2 `1a94c396`);call-1 風險 **ACCEPTED**(邊界=最高 $3.15 prepaid)· A2 **HOLD** · Muse C1 **INCOMPLETE/HOLD** · **S4 NOT AUTHORIZED** · 本 session API/付款 **0/0**。
**5A10 不執行 probe、不判 B1 PASS、不轉 SPENT**;Emma 本機執行→提交 `b1_probe_result.json`→Checker 判定。


## 7. 帳號前提閉合（Jimmy 2026-12-02）✅
- **prepaid CONFIRMED**(非 post-paid 合約);Payment Method 警示=「spend limit 最低 $25」通知,非付款/透支問題。
- → 「餘額耗盡暫停、最大曝險 $3.15 prepaid」帳號特定前提**已閉合**(官方通則 + 帳號確認)。A2 加值仍另案 HOLD。
