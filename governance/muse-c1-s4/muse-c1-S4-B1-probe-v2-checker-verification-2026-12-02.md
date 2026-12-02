# B1 probe v2 — 5A10 Checker 獨立驗證（2026-12-02）

> 對 Jimmy 交付的 `B1_probe_review.zip` 做獨立覆核。**全程 0 API / 0 付款 / 不執行 probe**;只跑**離線 mock**(httpx.post 被替換、fake key、沙箱亦擋 fireworks)。

## 1. 完整性(SHA 全自驗)
- zip SHA-256 = `a589b654…` ✅(與 Jimmy 聲稱相同)
- `SHA256SUMS` `shasum -c` → 6/6 **OK**
- `b1_probe.py`(v1)= `c7fdac78…` ✅(即先前 canonical)
- `b1_probe_v2_candidate.py`(v2)= `1a94c396…` ✅
- `b1_probe_mock_test.py` = `57001bca…`

## 2. 安全審查 mock 腳本(跑之前)
docstring 聲明離線;`fake_post` 取代 `m.httpx.post`(第 50 行);TRANSPORT 以 `httpx.ConnectTimeout` 模擬(第 48 行);fake key 寫入 temp `.env`;無 os.system/subprocess/urllib/socket/真網路。→ 安全,可跑。

## 3. 獨立重跑 mock（5A10 自跑,非採信回報）
| 版本 | 結果 | 對 Jimmy 聲稱 |
|---|---|---|
| **v2 `1a94c396`** | **15/15 PASS** | 吻合 ✅ |
| **v1 `c7fdac78`** | **5/15**(10 FAIL) | 吻合 ✅ |
- v1 的 10 FAIL 重現:cached 為 str/bool/負/>prompt 仍送第 2 次、prompt_tokens=bool 仍送、completion>max 仍送(charged $0.006)、service_tier=priority 仍送、**412 error body 把 key 寫進檔案**、200 非 JSON 存回應文字、200 缺 usage 停但無停止原因。
- v2 全部正確處置:malformed→停於第 1 次、412→`http_412`(key 遮罩)、非 JSON→`http200_non_json` 停、pre-send cap(max_tokens 3000→est>$0.01)擋於第 0 次。

## 4. 程式碼層核實 v2 三修（非僅過測試）
- **③ fail-closed**:第 30 行 `nn_int(x)=type(x) is int and x>=0` → `type(True) is bool` 故**排除 bool**,也排負數;cached_tokens 分類無效即停。
- **② 非 200 不存原文**:第 35 行 `redact()` 以 `<REDACTED>` 遮 key;非 200 只存 `error.message` 前 300 字(第 84–87 行),不存 raw body;200 非 JSON 也不存回應文字。
- **① 回應後上界檢查**:第 136–142 行 completion≤max_tokens、prompt≤request bytes、observed cost≤pre-send est、service_tier∈{None,default},任一不符→停、不送第 2 次。
- **scope 不變**:MODEL=muse-spark-open、max_tokens=32、CAP=0.01、URL/body 皆同;diff +80 行純安全檢查,無改題/改模型/改量。

## 5. 仍存在的殘留風險（Jimmy 誠實列出,5A10 確認）
🟠 **第 1 次呼叫的實際成本無法事前封死**:$0.01 是**送出前估計**檢查,非 provider 端硬性消費上限。若 Fireworks 未把 **reasoning tokens** 限制在 `max_tokens=32` 內,第 1 次呼叫實際成本可能 > 估計;v2 只能**事後偵測並停第 2 次**,無法事前防止第 1 次。
- muse-spark-open **會產 reasoning token**(見 D1:reasoning 85%⊆completion)→ 風險非零。
- 但本 probe prompt 極簡(「reply with OK」)→ 觸發重 reasoning 的可能性低;且僅**單次**呼叫。
- 最壞單次成本 = Muse 對此 prompt 產生多少 reasoning(output 費率 $4.25e-6/tok)。**Emma 風險接受事項**。

## 6. Checker 裁定(建議,非授權)
- v2(`1a94c396`)**獨立驗證通過**:SHA + mock 15/15(v1 5/15 重現)+ 程式碼層三修皆屬實 + scope 不變。
- **三項尾項:v2 已解 ①(事後偵測停)②(不存原文/遮 key)③(排 bool/負/異常)**;① 的殘留(call-1 reasoning 事前無法封)為 provider 行為,v1/v2 皆無法根除,屬**風險接受**範疇。
- **建議**:以 **v2 取代 v1 為執行版本**;執行與否、是否接受 call-1 殘留風險,由 **Emma 裁定**。
- 授權現況不變:**B1 NOT MET / NOT AUTHORIZED**(待 Emma GO)· A2 HOLD · 兩筆帳本 PENDING · **S4 NOT AUTHORIZED** · 0 API/0 付款。
