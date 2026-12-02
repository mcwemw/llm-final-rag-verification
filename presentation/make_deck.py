#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12/4 Final Presentation deck — 13 slides, 1600x900, dark brand theme, CJK-safe (Heiti).
Content = 2026-12-03 verified numbers only. No fabricated credits. Run: python3 make_deck.py"""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 900
OUT = os.path.dirname(os.path.abspath(__file__))
NAVY = (24, 32, 70); INK = (245, 247, 252); MUT = (150, 160, 190)
GREEN = (52, 199, 89); RED = (231, 66, 56); GOLD = (240, 196, 80); CARD = (34, 44, 88)
HEITI = "/System/Library/Fonts/STHeiti Medium.ttc"

def F(sz): return ImageFont.truetype(HEITI, sz)  # Heiti renders CJK+Latin+→·

def slide(n):
    img = Image.new("RGB", (W, H), NAVY); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 14, H], fill=GREEN); d.rectangle([14, 0, 20, H], fill=RED)
    d.text((W-120, H-54), f"{n}/13", font=F(26), fill=MUT)
    return img, d

def wrap(d, text, font, maxw):
    out, line = [], ""
    for ch in text:
        if d.textlength(line+ch, font=font) <= maxw: line += ch
        else: out.append(line); line = ch
    if line: out.append(line)
    return out

def bullets(d, items, x, y, fs=34, gap=20, color=INK, maxw=1360):
    for it in items:
        mark = "•  ";
        for i, ln in enumerate(wrap(d, it, F(fs), maxw-40)):
            d.text((x if i else x, y), (mark+ln) if i == 0 else ("   "+ln), font=F(fs), fill=color)
            y += fs+gap
    return y

def title(d, t, sub=None):
    d.text((70, 60), t, font=F(52), fill=INK)
    if sub: d.text((70, 128), sub, font=F(30), fill=MUT)
    d.line([70, 118, 1530, 118], fill=(60, 72, 120), width=2)
    return 190

S = []

# S1 cover
img, d = slide(1)
d.text((70, 300), "Evaluating Published Faithfulness-", font=F(58), fill=INK)
d.text((70, 370), "Verification Techniques for RAG", font=F(58), fill=INK)
d.text((70, 450), "— an LLM-Judge Bake-off with Reproducible Governance", font=F(34), fill=GOLD)
d.text((70, 560), "第三組  ·  535106  ·  2026-12-04", font=F(32), fill=MUT)
d.text((70, 610), "吳美真  /  曾俊耀  /  許伯宇  /  Noa", font=F(30), fill=MUT)
d.text((70, 760), "評估已發表技術 + 可重現治理 · 不提新方法", font=F(28), fill=GREEN)
S.append(img)

# S2 problem
img, d = slide(2); y = title(d, "問題（Why）")
bullets(d, [
 "RAG 把 LLM 答案接地到檢索來源，但 grounded citation ≠ grounded claim：",
 "   有引用，不代表那句話真的被證據支持（課程 RAG 自承：不驗每句）。",
 "缺口：哪個「已發表」faithfulness 技術值得當 RAG 的驗證層？",
 "更少人問：這些判官 穩不穩、貴不貴 — 沒人系統量過。",
], 70, y+10)
S.append(img)

# S3 positioning
img, d = slide(3); y = title(d, "研究定位（What this is）")
bullets(d, [
 "這是 evaluation study，不提新方法（守公開版聲明）。",
 "兩交付：① 同 harness 公平比較已發表技術  ② 可重現採用建議 + 治理可追溯。",
 "關鍵缺口 = 我們的軸（Noa 七篇逐篇查證）：",
 "   related work 無一篇把 verdict run-to-run 穩定度當與 accuracy 並列的指標，",
 "   只有 VeriScore 報 verifier 成本。",
], 70, y+10)
S.append(img)

# S4 techniques
img, d = slide(4); y = title(d, "被評測的技術（Published）")
bullets(d, [
 "Presence-only（course baseline）· RAGAS（LLM-judge）· NLI-TRUE（cross-encoder）",
 "embedding bge-m3 · course HW1 self-attention",
 "LLM-judge bake-off：三個 serving judge，匿名呈現為 System A / B / C。",
 "全部走同一 interface（claim + cited docs → score）才能公平比較。",
], 70, y+10)
S.append(img)

# S5 harness
img, d = slide(5); y = title(d, "評測框架（How）")
bullets(d, [
 "Pipeline：RAG 答案 → claim 切分 → citation 對齊 → scorer 打分 →",
 "   四類判定 PASS / WARN / FAIL / UNSOURCED。",
 "WARN = 誠實的不確定帶（cosine ≠ entailment，低信心交人工）。",
 "這是評測框架，不是我們發明的方法。",
], 70, y+10)
S.append(img)

# S6 axes
img, d = slide(6); y = title(d, "評測軸（Metrics）— 本研究三軸")
bullets(d, [
 "Accuracy：claim-level P/R/F1 + Gold Agreement（對 RAGTruth 人工 gold）。",
 "Determinism：同輸入重跑的 3-run F1 sample variance（ddof=1）",
 "   — 我們量測、related work 不報的軸。",
 "Cost：token × 凍結定價表 + 實際 ledger。",
], 70, y+10)
S.append(img)

# S7 gate
img, d = slide(7); y = title(d, "結果①：預註冊 Gate")
bullets(d, [
 "預註冊 Gate/Rank（v1 pre-data 錨點凍結）→ 防「看到結果才調門檻」。",
 "Gate = per-run invalid ≤ 1% of 200 valid claims（skipped 排除、不計 0）。",
 "三模型 全部 PASS。",
], 70, y+10)
d.text((70, 560), "口徑預註冊：n=200 valid / run，skipped_no_source 不計為 score 0。", font=F(28), fill=GOLD)
S.append(img)

# S8 rank table
img, d = slide(8); y = title(d, "結果②：三模型 common-valid Rank", "597 = 199 claims × 3 runs")
cols = [("model", 90), ("FE ↓ (±.03)", 520), ("GA ↑ (±.02)", 900), ("F1 var ddof1 ↓", 1240)]
for c, x in cols: d.text((x, y+10), c, font=F(30), fill=MUT)
rows = [("System A", ".229167", ".710218", ".000215", GREEN),
        ("System B", ".215278", ".690117", ".000690", INK),
        ("System C", ".222222", ".680067", ".000978", INK)]
yy = y+70
for name, fe, ga, fv, col in rows:
    d.text((90, yy), name, font=F(34), fill=col)
    d.text((520, yy), fe, font=F(34), fill=INK)
    d.text((900, yy), ga, font=F(34), fill=(col if name == "System A" else INK))
    d.text((1240, yy), fv, font=F(34), fill=INK); yy += 66
d.text((70, yy+30), "Lexicographic：FE 三方平手 → GA 分出 System A #1（獨自清 ±.02）→ System B #2 / System C #3。", font=F(28), fill=INK)
d.text((70, yy+80), "※ Rank #1 ≠ Final Judge winner。Final Judge = 團隊共決、UNDECIDED。", font=F(30), fill=RED)
S.append(img)

# S9 det+cost
img, d = slide(9); y = title(d, "結果③：determinism + cost 軸")
bullets(d, [
 "determinism：三個 LLM-judge 的 F1 variance 都 > 0 且可量（.0002–.001）；",
 "   embedding / NLI 預期 0 → 這就是「判官穩定度」軸的實證。",
 "cost：System C 3-run 實測 ledger US$4.553594（exact，含 cached split；上界 US$5.71）。",
 "   related work 只有 VeriScore 報 verifier 成本。",
], 70, y+10)
S.append(img)

# S10 governance moat
img, d = slide(10); y = title(d, "護城河：可重現的治理（本輪最強點）")
bullets(d, [
 "獨立重現：Maker（runner）/ Checker（Jimmy）/ 5A10 三方每個數字收斂。",
 "   raw SHA 全驗、原版工具逐位重現 baseline。",
 "provenance 閉環：PR#16 git 獨立複驗（doc-only、無碼漂移）；harness 凍結版跑實驗。",
 "IP 紀律：raw 只本機、不進公開 repo/雲端；FaithBench（CC BY-NC-SA）cite-only。",
], 70, y+10, color=GREEN)
d.text((70, 620), "「不只排名，而是可追溯、可重現、交叉驗證。」", font=F(34), fill=GOLD)
S.append(img)

# S11 limits
img, d = slide(11); y = title(d, "限制（誠實欄，單一 home §3）")
bullets(d, [
 "無 robust winner：GA gap 0.020101 僅略過 ±.02 門檻（多 0.06 claim）→ 不稱穩健。",
 "System C 曾 INCOMPLETE（本輪補滿）。",
 "成本 = upper-bound 非 invoice（月底對帳）。",
 "句切啟發式；cosine ≠ entailment（WARN 承接）。",
], 70, y+10)
S.append(img)

# S12 future work
img, d = slide(12); y = title(d, "Future work（誠實標 pending）")
bullets(d, [
 "5-scorer 主表（Presence / RAGAS / NLI / embedding / HW1 的 F1/κ/det/cost）",
 "   = 未實跑 → future work（凍結：本輪不追加模型實驗）。不假裝有數據。",
 "中文 / 跨語言 descope（repo 無中文 gold）。",
 "held-out eval_40pos 正式確認性評估（選定後另批）。",
], 70, y+10)
S.append(img)

# S13 contribution
img, d = slide(13); y = title(d, "貢獻 & 分工")
bullets(d, [
 "① 同一 RAG 上公平比較已發表判官。",
 "② 加入 determinism + cost 軸（related work 缺）。",
 "③ 可重現的評估治理（預註冊 + 獨立重現 + provenance）。",
], 70, y+10)
d.text((70, 480), "分工：Emma=verification-layer/Gate·裁決 · 曾俊耀=RAG baselines/執行·Checker", font=F(28), fill=MUT)
d.text((70, 524), "許伯宇=圖表/E7 · Noa=文獻 survey", font=F(28), fill=MUT)
d.text((70, 640), "evaluation, not a new method  ·  Final Judge UNDECIDED（團隊共決）", font=F(32), fill=GREEN)
S.append(img)

for i, im in enumerate(S, 1):
    im.save(os.path.join(OUT, f"slide-{i:02d}.png"))
S[0].save(os.path.join(OUT, "deck.pdf"), save_all=True, append_images=S[1:])
print(f"wrote {len(S)} slides + deck.pdf to {OUT}")
