#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12/4 deck — BILINGUAL (EN primary + 中文輔). 13 slides, CJK-safe (Heiti). Verified 2026-12-03 numbers."""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 900
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bilingual")
os.makedirs(OUT, exist_ok=True)
NAVY = (24, 32, 70); INK = (245, 247, 252); MUT = (150, 160, 190)
GREEN = (52, 199, 89); RED = (231, 66, 56); GOLD = (240, 196, 80)
HEITI = "/System/Library/Fonts/STHeiti Medium.ttc"
def F(s): return ImageFont.truetype(HEITI, s)

def slide(n):
    img = Image.new("RGB", (W, H), NAVY); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 14, H], fill=GREEN); d.rectangle([14, 0, 20, H], fill=RED)
    d.text((W-120, H-54), f"{n}/13", font=F(26), fill=MUT)
    return img, d

def wrap(d, t, f, mw):
    o, l = [], ""
    for ch in t:
        if d.textlength(l+ch, font=f) <= mw: l += ch
        else: o.append(l); l = ch
    if l: o.append(l)
    return o

def title(d, en, zh):
    d.text((70, 52), en, font=F(46), fill=INK)
    d.text((70, 110), zh, font=F(30), fill=MUT)
    d.line([70, 156, 1530, 156], fill=(60, 72, 120), width=2)
    return 190

def pairs(d, items, x=70, y=190, enc=INK):
    """items = [(en, zh), ...]; en primary line, zh muted sub-line."""
    for en, zh in items:
        for i, ln in enumerate(wrap(d, "•  "+en, F(32), 1420)):
            d.text((x, y), ln if i == 0 else "   "+ln, font=F(32), fill=enc); y += 40
        if zh:
            for ln in wrap(d, zh, F(26), 1400):
                d.text((x+34, y), ln, font=F(26), fill=MUT); y += 34
        y += 16
    return y

S = []

# S1
img, d = slide(1)
d.text((70, 250), "Evaluating Published Faithfulness-", font=F(50), fill=INK)
d.text((70, 312), "Verification Techniques for RAG", font=F(50), fill=INK)
d.text((70, 392), "An LLM-Judge Bake-off with Reproducible Governance", font=F(30), fill=GOLD)
d.text((70, 446), "評估已發表的 RAG faithfulness 驗證技術 — 判官 bake-off 與可重現治理", font=F(27), fill=MUT)
d.text((70, 560), "Group 3 · 535106 · 2026-12-04", font=F(30), fill=MUT)
d.text((70, 606), "吳美真  /  曾俊耀  /  許伯宇  /  Noa", font=F(28), fill=MUT)
d.text((70, 730), "An evaluation, not a new method  ·  評估研究，不提新方法", font=F(26), fill=GREEN)
S.append(img)

# S2
img, d = slide(2); y = title(d, "The Problem", "問題")
pairs(d, [
 ("A citation being present ≠ the claim is actually supported by it.", "有引用 ≠ 那句話真的被證據支持。"),
 ("The course RAG checks citation presence, not per-claim faithfulness.", "課程 RAG 只驗引用在不在，不驗每句忠實度。"),
 ("Which published technique should serve as the RAG verifier?", "哪個已發表技術值得當 RAG 的驗證層？"),
 ("And: are these judges stable? expensive? — no one has measured.", "而且：這些判官穩不穩、貴不貴，沒人系統量過。"),
], y=y+6)
S.append(img)

# S3
img, d = slide(3); y = title(d, "What This Study Is", "研究定位")
pairs(d, [
 ("An evaluation study — we do NOT propose a new method.", "這是評估研究，不提新方法（守公開版聲明）。"),
 ("Deliverables: fair comparison in one harness + reproducible advice.", "交付：同 harness 公平比較 + 可重現採用建議。"),
 ("Gap (our axis): no prior work reports run-to-run verdict stability", "缺口（我們的軸）：無人把判官 run-to-run 穩定度"),
 ("as a metric alongside accuracy; only VeriScore reports verifier cost.", "當與 accuracy 並列的指標；只有 VeriScore 報成本。"),
], y=y+6)
S.append(img)

# S4
img, d = slide(4); y = title(d, "Techniques Evaluated", "被評測的技術")
pairs(d, [
 ("Scorers: Presence-only · RAGAS · NLI-TRUE · embedding bge-m3 · HW1 self-attn", "評分器：Presence / RAGAS / NLI / embedding / HW1 自注意力"),
 ("LLM-judge bake-off: three serving judges, anonymized as System A / B / C.", "判官 bake-off：三個 serving judge，匿名呈現為 System A / B / C。"),
 ("All share one interface (claim + cited docs -> score) for fairness.", "全走同一 interface（claim+來源→分數）才能公平比。"),
], y=y+6)
S.append(img)

# S5
img, d = slide(5); y = title(d, "Evaluation Harness", "評測框架")
pairs(d, [
 ("Pipeline: answer -> claim split -> citation align -> score -> verdict.", "流程：答案→切 claim→對齊引用→打分→判定。"),
 ("Four verdicts: PASS / WARN / FAIL / UNSOURCED.", "四類判定：PASS / WARN / FAIL / UNSOURCED。"),
 ("WARN = honest uncertainty band (cosine != entailment -> human).", "WARN = 誠實不確定帶（相似≠蘊含，交人工）。"),
], y=y+6)
S.append(img)

# S6
img, d = slide(6); y = title(d, "Three Measurement Axes", "三個評測軸")
pairs(d, [
 ("Accuracy: claim-level P/R/F1 + Gold Agreement vs human gold.", "準確度：claim 級 P/R/F1 + 對人工 gold 的一致率。"),
 ("Determinism: 3-run F1 sample variance (ddof=1) — our added axis.", "穩定度：3-run F1 樣本變異數（ddof=1）= 我們加的軸。"),
 ("Cost: token x frozen price table + actual ledger.", "成本：token × 凍結定價表 + 實際帳本。"),
], y=y+6)
S.append(img)

# S7
img, d = slide(7); y = title(d, "Result 1 — Pre-registered Gate", "結果①：預註冊 Gate")
pairs(d, [
 ("Gate/Rank frozen before data (v1 anchor) -> no fitting to results.", "Gate/Rank 開跑前凍結 → 防看到結果才調門檻。"),
 ("Gate = per-run invalid <= 1% of 200 valid claims (skipped excluded).", "Gate = 每 run invalid ≤1%／200 valid（skipped 排除）。"),
 ("All three judges PASS.", "三個判官全部 PASS。"),
], y=y+6)
d.text((70, 620), "Basis pre-registered: n=200 valid/run; skipped_no_source not scored 0.", font=F(26), fill=GOLD)
d.text((70, 654), "口徑預註冊：n=200 valid；skipped 不計為 0。", font=F(24), fill=MUT)
S.append(img)

# S8 table
img, d = slide(8); y = title(d, "Result 2 — Common-valid Rank", "結果②：三模型 common-valid 排名")
d.text((70, 170), "597 = 199 claims x 3 runs", font=F(26), fill=MUT)
for c, x in [("model", 90), ("FE (lower)", 520), ("GA (higher)", 900), ("F1 var ddof1", 1250)]:
    d.text((x, 220), c, font=F(28), fill=MUT)
rows = [("System A", ".229167", ".710218", ".000215", GREEN),
        ("System B", ".215278", ".690117", ".000690", INK),
        ("System C", ".222222", ".680067", ".000978", INK)]
yy = 268
for nm, fe, ga, fv, col in rows:
    d.text((90, yy), nm, font=F(32), fill=col)
    d.text((520, yy), fe, font=F(32), fill=INK)
    d.text((900, yy), ga, font=F(32), fill=(col if nm == "System A" else INK))
    d.text((1250, yy), fv, font=F(32), fill=INK); yy += 60
d.text((70, yy+20), "Lexicographic: FE ties -> GA separates -> System A #1 > System B #2 > System C #3.", font=F(28), fill=INK)
d.text((70, yy+58), "字典序：FE 平手 → GA 分出 System A 第一 > System B 第二 > System C 第三。", font=F(25), fill=MUT)
d.text((70, yy+108), "* Rank #1 != Final Judge winner. Final Judge = team consensus, UNDECIDED.", font=F(28), fill=RED)
d.text((70, yy+146), "* 排名第一 ≠ Winner；Final Judge = 團隊共決、尚未選定。", font=F(25), fill=RED)
S.append(img)

# S9
img, d = slide(9); y = title(d, "Result 3 — Determinism + Cost", "結果③：穩定度 + 成本")
pairs(d, [
 ("All three LLM-judges show measurable F1 variance > 0 (.0002-.001).", "三個判官 F1 variance 都 >0 且可量（.0002–.001）。"),
 ("Embedding / NLI are expected to be 0 -> the stability axis is real.", "embedding/NLI 預期 0 → 穩定度軸有實證。"),
 ("Cost: System C 3-run ledger US$4.553594 exact (upper bound US$5.71).", "成本：System C 3-run 實測 US$4.553594（上界 US$5.71）。"),
 ("Only VeriScore in the literature reports verifier cost.", "文獻中只有 VeriScore 報 verifier 成本。"),
], y=y+6)
S.append(img)

# S10
img, d = slide(10); y = title(d, "The Moat — Reproducible Governance", "護城河：可重現的治理")
pairs(d, [
 ("Independent reproduction: Maker / Checker / 5A10 converge on every number.", "獨立重現：Maker/Checker/5A10 每個數字收斂。"),
 ("Raw SHA verified; original tool reproduces the baseline bit-for-bit.", "raw SHA 全驗；原工具逐位重現 baseline。"),
 ("Provenance closed: PR#16 git-verified, doc-only, no code drift.", "Provenance 閉環：PR#16 git 複驗、doc-only、無碼漂移。"),
 ("IP discipline: raw stays local; FaithBench (CC BY-NC-SA) cite-only.", "IP 紀律：raw 只本機；FaithBench 僅引用不 vendor。"),
], y=y+6, enc=GREEN)
S.append(img)

# S11
img, d = slide(11); y = title(d, "Limitations (honest)", "限制（誠實欄）")
pairs(d, [
 ("No robust winner: GA gap 0.020101 barely clears the 0.02 tolerance.", "無穩健贏家：GA 差 0.020101 僅略過 0.02 門檻。"),
 ("Cost is an upper bound, not an invoice (month-end reconciliation).", "成本是上界非帳單（月底對帳）。"),
 ("Heuristic claim splitting; cosine != entailment (WARN absorbs it).", "句切啟發式；相似≠蘊含（WARN 承接）。"),
], y=y+6)
S.append(img)

# S12
img, d = slide(12); y = title(d, "Future Work (marked pending)", "未來工作（誠實標 pending）")
pairs(d, [
 ("5-scorer main table (F1/kappa/det/cost) = not yet run -> future work.", "5-scorer 主表 = 未實跑 → future work，不假裝有數據。"),
 ("Frozen this round: no additional model experiments.", "本輪凍結：不追加模型實驗。"),
 ("Chinese / cross-lingual descoped; held-out eval after selection.", "中文/跨語言 descope；held-out 評估待選定後另批。"),
], y=y+6)
S.append(img)

# S13
img, d = slide(13); y = title(d, "Contributions & Team", "貢獻與分工")
pairs(d, [
 ("1) Fair comparison of published judges on one RAG system.", "① 同一 RAG 上公平比較已發表判官。"),
 ("2) Adds determinism + cost axes the literature omits.", "② 加入文獻缺的 determinism + cost 軸。"),
 ("3) Reproducible evaluation governance (pre-reg + reproduction + provenance).", "③ 可重現的評估治理（預註冊+重現+provenance）。"),
], y=y+6)
d.text((70, 560), "Emma=verification/Gate · 曾俊耀=baselines/exec/Checker · 許伯宇=charts/E7 · Noa=survey", font=F(25), fill=MUT)
d.text((70, 636), "An evaluation, not a new method · Final Judge UNDECIDED (team consensus)", font=F(30), fill=GREEN)
d.text((70, 678), "評估研究，不提新方法 · Final Judge 尚未選定（團隊共決）", font=F(25), fill=MUT)
S.append(img)

for i, im in enumerate(S, 1):
    im.save(os.path.join(OUT, f"slide-{i:02d}.png"))
S[0].save(os.path.join(OUT, "deck_bilingual.pdf"), save_all=True, append_images=S[1:])
print(f"wrote {len(S)} bilingual slides + deck_bilingual.pdf to {OUT}")
