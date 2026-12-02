#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Team Progress Update — BILINGUAL slide deck (sections ①-⑦). CJK-safe (Heiti).
Judges anonymized System A/B/C. Verified 2026-12-03 figures. No emoji glyphs."""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 900
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report")
os.makedirs(OUT, exist_ok=True)
NAVY = (24, 32, 70); INK = (245, 247, 252); MUT = (150, 160, 190)
GREEN = (52, 199, 89); RED = (231, 66, 56); GOLD = (240, 196, 80); CARD = (34, 44, 88)
HEITI = "/System/Library/Fonts/STHeiti Medium.ttc"
def F(s): return ImageFont.truetype(HEITI, s)

def slide(n):
    img = Image.new("RGB", (W, H), NAVY); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 14, H], fill=GREEN); d.rectangle([14, 0, 20, H], fill=RED)
    d.text((W-130, H-52), f"{n}/10", font=F(24), fill=MUT)
    return img, d

def wrap(d, t, f, mw):
    o, l = [], ""
    for ch in t:
        if d.textlength(l+ch, font=f) <= mw: l += ch
        else: o.append(l); l = ch
    if l: o.append(l)
    return o

STATUS = {"COMPLETE": GREEN, "CLOSED": GREEN, "READY": GREEN, "DELIVERED": GREEN,
          "PENDING": GOLD, "CONDITIONAL": GOLD, "BLOCKED": RED, "UNDECIDED": RED}

def pill(d, x, y, label):
    col = STATUS.get(label.split("/")[0].strip(), MUT)
    w = d.textlength(label, font=F(24)) + 36
    d.rounded_rectangle([x, y, x+w, y+42], radius=21, fill=None, outline=col, width=2)
    d.text((x+18, y+7), label, font=F(24), fill=col)
    return x+w

def title(d, en, zh, status=None):
    d.text((70, 48), en, font=F(44), fill=INK)
    d.text((70, 104), zh, font=F(28), fill=MUT)
    if status:
        pill(d, 70, 150, status)
    d.line([70, 150 if not status else 210, 1530, 150 if not status else 210], fill=(60, 72, 120), width=2)
    return 230 if status else 170

def pairs(d, items, x=70, y=230, enc=INK):
    for en, zh in items:
        for i, ln in enumerate(wrap(d, "•  "+en, F(30), 1420)):
            d.text((x, y), ln if i == 0 else "   "+ln, font=F(30), fill=enc); y += 38
        if zh:
            for ln in wrap(d, zh, F(25), 1400):
                d.text((x+34, y), ln, font=F(25), fill=MUT); y += 32
        y += 14
    return y

S = []

# S1 cover
img, d = slide(1)
d.text((70, 300), "Team Progress Update", font=F(66), fill=INK)
d.text((70, 384), "團隊進度更新", font=F(44), fill=GOLD)
d.text((70, 520), "December 3, 2026  ·  Group 3  ·  535106", font=F(30), fill=MUT)
d.text((70, 690), "Research Complete · Reproduction Verified · Provenance Closed · Presentation Ready",
       font=F(24), fill=GREEN)
d.text((70, 726), "研究完成 · 重現已驗 · Provenance 閉環 · 簡報就緒", font=F(23), fill=MUT)
S.append(img)

# S2 ① research repro
img, d = slide(2); y = title(d, "1. Research Reproduction", "研究重現與模型評估", "COMPLETE")
pairs(d, [
 ("Muse C1 three-run pilot complete; 5A10 independently reproduced raw evidence.", "Muse C1 三次 run 完成；5A10 獨立重現 raw evidence。"),
 ("All SHA values verified; baseline reproduced bit-for-bit with original tooling.", "SHA 全驗；原工具逐位重現 baseline。"),
 ("Zero contamination; original research artifacts not rewritten.", "零污染；未改寫原始研究結果。"),
 ("Maker / Checker / 5A10 converged on every verified figure.", "Maker / Checker / 5A10 三方數字收斂。"),
], y=y)
S.append(img)

# S3 gate + rank table
img, d = slide(3); y = title(d, "Gate & Research Ranking", "三模型 Gate 與研究排名", "COMPLETE")
d.text((70, 240), "All three judges PASS Gate · common-valid = 597 (199 x 3) · n=200, ddof=1",
       font=F(26), fill=INK)
d.text((70, 276), "三模型 Gate 全過 · common-valid 597 · n=200、ddof=1", font=F(23), fill=MUT)
for c, x in [("System", 90), ("Research Rank", 440), ("Determinism var", 950)]:
    d.text((x, 340), c, font=F(28), fill=MUT)
rows = [("System A", "#1", "0.000215", GREEN),
        ("System B", "#2", "0.000690", INK),
        ("System C", "#3", "0.000978", INK)]
yy = 392
for nm, rk, dv, col in rows:
    d.text((90, yy), nm, font=F(32), fill=col)
    d.text((440, yy), rk, font=F(32), fill=col)
    d.text((950, yy), dv, font=F(32), fill=INK); yy += 58
d.text((70, yy+24), "Research Rank #1 is NOT the Final Judge Winner (see slide 7).", font=F(28), fill=RED)
d.text((70, yy+60), "研究排名第一 ≠ Final Judge；Final Judge 仍 UNDECIDED（見第 7 張）。", font=F(24), fill=RED)
d.text((70, yy+118), "Note: judge identities anonymized as System A/B/C; mapping kept private.", font=F(22), fill=MUT)
S.append(img)

# S4 provenance
img, d = slide(4); y = title(d, "PR#16 Provenance", "PR#16 Provenance 與獨立核對", "CLOSED")
pairs(d, [
 ("PR#16 git-verified: merge, parents, and diff independently checked.", "PR#16 git 複驗：merge / parents / diff 獨立核對。"),
 ("Documentation-only change; no harness code drift.", "僅文件變更；harness 碼無漂移。"),
 ("Not merged into main.", "未進入 main。"),
 ("Verified judge figures converged across Maker, Checker, and 5A10.", "判官數字三方收斂。"),
], y=y)
S.append(img)

# S5 presentation decks
img, d = slide(5); y = title(d, "2. Presentation Decks", "12/4 報告簡報", "READY")
pairs(d, [
 ("Two 13-slide decks complete: Chinese and bilingual.", "兩套 13 張簡報：中文版 + 中英雙語版。"),
 ("Anonymized System A/B/C labels; verified research figures only.", "匿名 System A/B/C；僅用已驗證數字。"),
 ("CJK rendering checked; de-anon mapping private and gitignored.", "CJK 已查核；去匿名對照表本機私有、gitignore。"),
 ("Independent of PR#17 merge or Live TeX manuscript completion.", "不依賴 PR#17 合併或 Live TeX 合稿。"),
], y=y)
S.append(img)

# S6 governance + lit
img, d = slide(6); y = title(d, "3. Governance & Lit Review", "團隊治理與文獻審查", "DELIVERED / CONDITIONAL")
pairs(d, [
 ("E8/E9 Merge-Gate Checklist completed and approved.", "E8/E9 Merge-Gate Checklist 完成並核准。"),
 ("HEGAO assembly sheet + updated PERT staleness assessment delivered.", "HEGAO 合稿執行單 + 更新版 PERT 盤點已交付。"),
 ("Noa E6: round-1 PASS, all 5 gaps closed, authorizations 7/7 match.", "Noa E6：round-1 PASS、五缺口全閉、授權 7/7 相符。"),
 ("Recommended for inclusion — subject to FaithBench cite-only.", "建議納入 — 條件：FaithBench 僅 cite-only。"),
], y=y)
S.append(img)

# S7 final judge
img, d = slide(7); y = title(d, "4. Final Judge", "Final Judge 狀態", "UNDECIDED")
pairs(d, [
 ("Research Rank #1 (System A) is NOT a Final Judge designation.", "研究排名第一（System A）不等於已選定 Final Judge。"),
 ("Selection requires an explicit collective team decision.", "最終選定須全組明確共決。"),
 ("No single member, Maker, Checker, or 5A10 may substitute the team.", "不得由單一成員 / Maker / Checker / 5A10 替代團隊決策。"),
 ("Until then, no model may be declared the selected Final Judge.", "共決前，不得宣稱任何模型為已選定 Final Judge。"),
], y=y, enc=INK)
d.text((70, 690), "Rank is not Winner. Research Evaluation is not Final Selection.", font=F(28), fill=GOLD)
S.append(img)

# S8 pending items
img, d = slide(8); y = title(d, "5. Pending Items & Ownership", "待辦事項與責任分工")
rows = [("PR#17 wording", "Gate A — first prerequisite", "Jimmy", "PENDING"),
        ("Live TeX assembly", "J2 clearance + figures + 3 decisions", "Team", "BLOCKED"),
        ("Fireworks reconciliation", "awaiting month-end records", "Team", "PENDING"),
        ("Final Judge selection", "collective team decision", "Team", "UNDECIDED")]
d.text((70, 196), "Item", font=F(24), fill=MUT); d.text((520, 196), "Blocker / Gate", font=F(24), fill=MUT)
d.text((1120, 196), "Owner", font=F(24), fill=MUT); d.text((1320, 196), "Status", font=F(24), fill=MUT)
yy = 246
for it, bl, ow, st in rows:
    d.text((70, yy), it, font=F(26), fill=INK)
    d.text((520, yy), bl, font=F(23), fill=MUT)
    d.text((1120, yy), ow, font=F(26), fill=INK)
    d.text((1320, yy), st, font=F(26), fill=STATUS.get(st, MUT)); yy += 70
d.text((70, yy+24), "Presentation completion does NOT complete Live TeX or skip Gate B.", font=F(26), fill=RED)
d.text((70, yy+60), "簡報完成 ≠ 合稿完成，也不得跳過 Gate B。", font=F(23), fill=MUT)
S.append(img)

# S9 authorization boundaries
img, d = slide(9); y = title(d, "6. Authorization Boundaries", "明確授權界線")
pairs(d, [
 ("Completion / PASS / recommendation grants NO automatic authorization for:", "完成 / Checker PASS / 建議，皆不自動授權以下："),
 ("API execution · credits · push · merge · manuscript integration · protocol changes.", "額外 API · credits · push · merge · 合稿 · 改研究協定。"),
 ("No retrospective change to locked Gate / Rank / statistics / rules.", "不得事後調整已鎖定的 Gate / Rank / 統計口徑 / 判定規則。"),
], y=y, enc=INK)
d.text((70, 560), "No implicit authorization.", font=F(32), fill=GOLD)
d.text((70, 610), "No automatic gate unlocking.", font=F(32), fill=GOLD)
d.text((70, 660), "No scope expansion by implication.", font=F(32), fill=GOLD)
S.append(img)

# S10 overall
img, d = slide(10); y = title(d, "7. Overall Status", "最終總結")
pairs(d, [
 ("COMPLETE: reproduction, gate & ranking, independent verification.", "COMPLETE：重現、Gate & 排名、獨立驗證。"),
 ("CLOSED: PR#16 provenance.  READY: both presentation decks.", "CLOSED：PR#16 provenance。READY：兩套簡報。"),
 ("DELIVERED: governance artifacts.  CONDITIONAL: E6 literature review.", "DELIVERED：治理產出。CONDITIONAL：E6 文獻。"),
 ("GATED: PR#17 (A), Live TeX (B), accounting, Final Judge.", "GATED：PR#17(A)、Live TeX(B)、帳務、Final Judge。"),
], y=y)
d.text((70, 648), "Rank is not Winner · Recommendation is not Authorization · Completion is not Permission to Merge.",
       font=F(24), fill=GREEN)
d.text((70, 686), "排名 ≠ Winner · 建議 ≠ 授權 · 完成 ≠ 可合併。", font=F(24), fill=MUT)
S.append(img)

for i, im in enumerate(S, 1):
    im.save(os.path.join(OUT, f"slide-{i:02d}.png"))
S[0].save(os.path.join(OUT, "team_report_bilingual.pdf"), save_all=True, append_images=S[1:])
print(f"wrote {len(S)} report slides + team_report_bilingual.pdf to {OUT}")
