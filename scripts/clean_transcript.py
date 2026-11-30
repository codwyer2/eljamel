#!/usr/bin/env python3
"""Convert an official Inquiry transcript PDF (4 transcript pages per A4
sheet: TL=n, BL=n+1, TR=n+2, BR=n+3) to clean plain text with [p.N] markers.
Drops line numbers, headers/footers and the trailing word index.

Usage: clean_transcript.py <in.pdf> <out.txt>
"""
import re
import subprocess
import sys

src, dst = sys.argv[1], sys.argv[2]
info = subprocess.run(["pdfinfo", src], capture_output=True, text=True).stdout
npages = int(re.search(r"Pages:\s+(\d+)", info).group(1))

# Footer ("Page N") positions vary between transcripts, so derive the
# quadrant boundaries per sheet from the footer bounding boxes.
bbox = subprocess.run(["pdftotext", "-bbox", src, "-"], capture_output=True, text=True).stdout
FOOT = []
for pg in bbox.split("<page ")[1:]:
    ys = sorted({round(float(m)) for m in re.findall(r'yMax="([0-9.]+)">Page<', pg)})
    FOOT.append(ys)


def quads(p):
    ys = FOOT[p - 1] if p - 1 < len(FOOT) else []
    top, bot = (ys[0], ys[-1]) if len(ys) >= 2 else (410, 760)
    return [(60, 55, 245, top + 1 - 55), (60, top + 2, 245, bot + 1 - top - 2),
            (300, 55, 270, top + 1 - 55), (300, top + 2, 270, bot + 1 - top - 2)]


def crop(page, q):
    x, y, w, h = q
    return subprocess.run(
        ["pdftotext", "-layout", "-f", str(page), "-l", str(page),
         "-x", str(x), "-y", str(y), "-W", str(w), "-H", str(h), src, "-"],
        capture_output=True, text=True).stdout


out = []
for p in range(1, npages + 1):
    FIXED = [(60, 55, 245, 355), (60, 410, 245, 350), (300, 55, 270, 355), (300, 410, 270, 350)]
    for qf, qa in zip(FIXED, quads(p)):
        t = crop(p, qf)
        m = (re.findall(r"(?m)^\s*Page (\d+)\s*$", t) or [None])[-1]
        if not m or (out and out[-1].startswith(f"[p.{m}] ")):
            t = crop(p, qa)
            m = (re.findall(r"(?m)^\s*Page (\d+)\s*$", t) or [None])[-1]
        if not m:
            continue
        pg = m
        lines = []
        for ln in t.split("\n"):
            if re.search(r"Page \d+", ln) or "Epiq" in ln or "Eljamel Inquiry" in ln:
                continue
            ln = re.sub(r"^\s*\d{1,2}(\s+|$)", "", ln).strip()
            if ln:
                lines.append(ln)
        body = " ".join(lines)
        if (len(re.findall(r"\d+:\d+", body)) > 10 or body.startswith("INDEX")
                or len(re.findall(r"[A-Za-z]", body)) < 0.4 * len(body)):
            continue  # word-index page
        if body:
            out.append(f"[p.{pg}] {body}")

txt = re.sub(r"[ \t]+", " ", "\n".join(out))
open(dst, "w").write(txt.strip() + "\n")
print(f"{dst}: {len(txt)} chars, {len(out)} pages")
