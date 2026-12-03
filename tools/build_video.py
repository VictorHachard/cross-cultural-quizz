"""Fabrique video/cours.mp4 : slides (HTML -> PNG via Edge headless) + voix (edge-tts) + ffmpeg.

    pip install edge-tts
    python tools/build_video.py <dossier_de_travail> [voix]

Le contenu est dans tools/slides.py. Chaque slide a une liste `say` : la premiere phrase est dite
sur le titre seul, puis chaque phrase suivante fait apparaitre un element de plus a l'ecran.
Une slide peut porter `art` : un emoji geant ou le nom d'un schema de ART (iceberg, lewis, ...).
Sorties dans le depot : video/cours.mp4 et video/chapitres.js (pour video.html).
"""
import asyncio, hashlib, html, json, subprocess, sys
from pathlib import Path

import edge_tts

sys.path.insert(0, str(Path(__file__).resolve().parent))
from slides import S  # noqa: E402

VOICE = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else "en-US-AndrewMultilingualNeural"
RATE = "+4%"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
ROOT = Path(__file__).resolve().parent.parent
WORK = Path(sys.argv[1]).resolve()
WORK.mkdir(parents=True, exist_ok=True)
FPS = 25

# une couleur par chapitre, pour se reperer d'un coup d'oeil
PALETTE = ["#4f8cff", "#f0883e", "#3fb950", "#a371f7", "#39c5cf", "#e5534b", "#d4a72c", "#f778ba"]
COLS = ["#4f8cff", "#f0883e", "#3fb950"]          # colonnes opposees
CHAPTERS = []
for _s in S:
    if _s["ch"] not in CHAPTERS:
        CHAPTERS.append(_s["ch"])


def bars(rows, top, unit=""):
    """Barres horizontales : rows = [(label, valeur, mis_en_avant)]."""
    h = 600 / len(rows)
    out = []
    for k, (lab, val, hi) in enumerate(rows):
        y = k * h + 8
        w = 330 * val / top
        col = "var(--acc)" if hi else "#3b4656"
        out.append('<text x="190" y="%.0f" text-anchor="end" class="tl">%s</text>'
                   '<rect x="206" y="%.0f" width="%.0f" height="%.0f" rx="8" fill="%s"/>'
                   '<text x="%.0f" y="%.0f" class="tv">%s%s</text>'
                   % (y + h * .5 + 2, lab, y, w, h - 22, col, 220 + w, y + h * .5 + 2, val, unit))
    return '<svg viewBox="0 0 640 600">%s</svg>' % "".join(out)


ART = {
 "iceberg": """<svg viewBox="0 0 640 600">
   <rect x="0" y="190" width="640" height="410" rx="24" fill="#12304f"/>
   <path d="M320 40 L430 190 L210 190 Z" fill="#e6edf3"/>
   <path d="M210 190 L430 190 L520 380 L120 380 Z" fill="#9cc4ee"/>
   <path d="M120 380 L520 380 L400 570 L240 570 Z" fill="#5b8fc7"/>
   <path d="M0 190 H640" stroke="#4f8cff" stroke-width="4" stroke-dasharray="14 10"/>
   <text x="320" y="150" text-anchor="middle" class="ta" style="fill:#0e1116">Visible</text>
   <text x="320" y="300" text-anchor="middle" class="ta" style="fill:#0e1116">Valeurs</text>
   <text x="320" y="470" text-anchor="middle" class="ta" style="fill:#0e1116">Hypothèses</text>
   <text x="320" y="512" text-anchor="middle" class="ta" style="fill:#0e1116">de base</text></svg>""",
 "lewis": """<svg viewBox="0 0 640 600">
   <path d="M320 90 L540 480 L100 480 Z" fill="#161b22" stroke="#2a323d" stroke-width="4"/>
   <circle cx="320" cy="90" r="52" fill="#f0883e"/><circle cx="100" cy="480" r="52" fill="#4f8cff"/>
   <circle cx="540" cy="480" r="52" fill="#3fb950"/>
   <text x="320" y="186" text-anchor="middle" class="ta">Multi-active</text>
   <text x="320" y="220" text-anchor="middle" class="ts">Sud, Arabes, Afrique</text>
   <text x="100" y="566" text-anchor="middle" class="ta">Linear</text>
   <text x="320" y="420" text-anchor="middle" class="ts">Nord et anglo-saxons — Asie</text>
   <text x="540" y="566" text-anchor="middle" class="ta">Reactive</text></svg>""",
 "donut": """<svg viewBox="0 0 640 600">
   <g transform="translate(320 300) rotate(-90)" fill="none" stroke-width="90">
     <circle r="190" stroke="#4f8cff" stroke-dasharray="656.6 1193.8"/>
     <circle r="190" stroke="#f0883e" stroke-dasharray="453.6 1193.8" stroke-dashoffset="-656.6"/>
     <circle r="190" stroke="#3fb950" stroke-dasharray="83.6 1193.8" stroke-dashoffset="-1110.2"/></g>
   <text x="320" y="285" text-anchor="middle" class="tb" fill="#4f8cff">55 % corps</text>
   <text x="320" y="335" text-anchor="middle" class="tb" fill="#f0883e">38 % voix</text>
   <text x="320" y="385" text-anchor="middle" class="tb" fill="#3fb950">7 % mots</text></svg>""",
 "pies": """<svg viewBox="0 0 640 600">
   <circle cx="150" cy="230" r="110" fill="#e5534b"/><path d="M150 230 L150 120 A110 110 0 0 1 260 230 Z" fill="#161b22"/>
   <text x="150" y="400" text-anchor="middle" class="ta">Distributive</text>
   <text x="150" y="440" text-anchor="middle" class="ts">slicing · win-lose</text>
   <circle cx="450" cy="210" r="170" fill="#3fb950"/><path d="M450 40 V380 M280 210 H620" stroke="#0e1116" stroke-width="6"/>
   <text x="450" y="460" text-anchor="middle" class="ta">Integrative</text>
   <text x="450" y="500" text-anchor="middle" class="ts">expanding · win-win</text></svg>""",
 "pdi": bars([("Malaisie", 104, 1), ("France", 68, 0), ("Belgique", 65, 1), ("Allemagne", 35, 0),
              ("Danemark", 18, 0), ("Autriche", 11, 1)], 104),
 "univ": bars([("Suisse", 97, 1), ("USA", 93, 0), ("Allemagne", 87, 0), ("France", 73, 0), ("Japon", 68, 0),
               ("Chine", 47, 0), ("Russie", 44, 0), ("Corée", 37, 0), ("Népal", 36, 1)], 97),
 "belgique": bars([("Power distance", 65, 0), ("Individualism", 75, 0), ("Masculinity", 54, 0),
                   ("Uncertainty", 94, 1)], 100),
 "uai": bars([("Russie", 95, 0), ("Belgique", 94, 1), ("France", 86, 0), ("Allemagne", 65, 0),
              ("USA", 35, 0), ("Chine", 30, 1)], 95),
}

CSS = """
*{box-sizing:border-box}html,body{margin:0;width:1920px;height:1080px;overflow:hidden}
body{background:radial-gradient(1200px 700px at 88% -8%,color-mix(in srgb,var(--acc) 26%,#0e1116),#0e1116 62%);
     color:#e6edf3;font-family:"Segoe UI","Segoe UI Emoji",sans-serif;padding:64px 96px 54px;
     display:flex;flex-direction:column}
.ch{display:inline-flex;align-self:flex-start;font-size:28px;letter-spacing:.08em;text-transform:uppercase;
    color:#0e1116;background:var(--acc);font-weight:700;padding:6px 20px;border-radius:99px}
h1{font-size:78px;margin:20px 0 0;line-height:1.08;letter-spacing:-.01em}
.body{flex:1;display:flex;flex-direction:column;justify-content:center;gap:20px;min-height:0}
.split{flex:1;display:grid;grid-template-columns:1.45fr 1fr;gap:48px;align-items:center;min-height:0}
.list{display:flex;flex-direction:column;gap:20px}
.it{display:flex;align-items:center;gap:28px;background:#161b22;border:2px solid #2a323d;border-radius:20px;
    padding:20px 30px;font-size:42px;line-height:1.25}
.split .it{font-size:38px}
.it .e{flex:0 0 76px;height:76px;border-radius:18px;background:color-mix(in srgb,var(--acc) 22%,#161b22);
       display:grid;place-items:center;font-size:44px;color:var(--acc);font-weight:800}
.art{display:grid;place-items:center;height:640px;border-radius:32px;background:#12161d;border:2px solid #2a323d}
.art .emo{font-size:300px;line-height:1;filter:drop-shadow(0 18px 40px rgba(0,0,0,.5))}
.art svg{width:92%;height:92%}
.cols .art{height:auto;align-self:stretch}
.ta{font:700 30px "Segoe UI";fill:#e6edf3}.ts{font:400 23px "Segoe UI";fill:#96a3b3}
.tb{font:800 40px "Segoe UI"}.tl{font:600 27px "Segoe UI";fill:#e6edf3;dominant-baseline:middle}
.tv{font:800 30px "Segoe UI";fill:#e6edf3;dominant-baseline:middle}
.cols{display:grid;gap:28px;min-height:550px}
.col{background:#161b22;border:2px solid #2a323d;border-top:12px solid var(--c);border-radius:22px;
     padding:30px 34px;display:flex;flex-direction:column}
.col h2{margin:0 0 24px;font-size:56px;color:var(--c);line-height:1.1}
.col p{margin:0;font-size:44px;line-height:1.45;flex:1}
.col .c{margin-top:24px;padding-top:20px;border-top:2px solid #2a323d;font-size:36px;color:#9fe0ae;line-height:1.35}
.off{visibility:hidden}
.it.new{border-color:var(--acc);background:color-mix(in srgb,var(--acc) 14%,#161b22)}
.col.new{background:color-mix(in srgb,var(--c) 13%,#161b22);border-color:var(--c)}
.big{font-size:180px;font-weight:800;line-height:1;text-align:center;color:var(--acc)}
.sub{font-size:38px;color:#96a3b3;text-align:center;line-height:1.4}
.foot{display:flex;align-items:center;gap:24px;font-size:24px;color:#96a3b3;margin-top:18px}
.bar{flex:1;height:8px;border-radius:9px;background:#1c232d;overflow:hidden}
.bar i{display:block;height:100%;background:var(--acc)}
"""


def elements(s):
    return s.get("cols") or s.get("items") or []


def page(i, s, j):
    """Slide i pendant la phrase j : j elements visibles, le dernier apparu est surligne."""
    e = html.escape
    n = len(elements(s))
    shown = min(j, n)
    cls = lambda k: " off" if k >= shown else (" new" if k == shown - 1 and j <= n else "")
    art = s.get("art")
    art_html = ""
    if art:
        art_html = '<div class="art">%s</div>' % (ART[art] if art in ART else '<div class="emo">%s</div>' % e(art))
    if "cols" in s:
        body = '<div class="cols" style="grid-template-columns:repeat(%d,1fr)%s">' % (n, " .95fr" if art else "") + "".join(
            '<div class="col%s" style="--c:%s"><h2>%s</h2><p>%s</p>%s</div>' % (
                cls(k), COLS[k % 3], e(h), e(p).replace(" · ", "<br>"), '<div class="c">%s</div>' % e(c) if c else "")
            for k, (h, p, c) in enumerate(s["cols"])) + art_html + "</div>"
        if s.get("sub"):
            body += '<div class="sub%s">%s</div>' % ("" if shown >= n else " off", e(s["sub"]))
    elif "items" in s:
        body = '<div class="list">' + "".join(
            '<div class="it%s"><span class="e">%s</span><span>%s</span></div>' % (cls(k), e(a), e(b))
            for k, (a, b) in enumerate(s["items"])) + "</div>"
        if art_html:
            body = '<div class="split">%s%s</div>' % (body, art_html)
    else:
        body = '<div class="big">%s</div><div class="sub">%s</div>' % (e(s["big"]), e(s.get("sub", "")))
    acc = PALETTE[CHAPTERS.index(s["ch"]) % len(PALETTE)]
    return ('<!doctype html><meta charset="utf-8"><style>:root{--acc:%s}%s</style><div class="ch">%s</div><h1>%s</h1>'
            '<div class="body">%s</div><div class="foot"><span>Cross-cultural negotiation</span>'
            '<div class="bar"><i style="width:%.1f%%"></i></div><span>%d / %d</span></div>') % (
        acc, CSS, e(s["ch"]), e(s["t"]), body, 100 * (i + 1) / len(S), i + 1, len(S))


def run(*a):
    subprocess.run(a, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "0", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(p)]).strip())


def audio_path(text):
    # nom derive du texte et de la voix : on ne regenere que ce qui a change
    return WORK / ("a_" + hashlib.md5((VOICE + RATE + text).encode()).hexdigest()[:12] + ".mp3")


async def tts(text, sem):
    out = audio_path(text)
    if out.exists() and out.stat().st_size > 1000:
        return
    async with sem:
        for attempt in range(6):
            try:
                await edge_tts.Communicate(text, VOICE, rate=RATE).save(str(out))
                if out.stat().st_size > 1000:
                    return
            except Exception:
                if attempt == 5:
                    raise
            await asyncio.sleep(2 + attempt)
        raise RuntimeError("voix vide : " + text[:60])


async def main():
    segs = [(i, j, text) for i, s in enumerate(S) for j, text in enumerate(s["say"])]
    png = lambda i, j: WORK / ("s%02d_%d.png" % (i, j))
    for i, j, _ in segs:
        h = WORK / ("s%02d_%d.html" % (i, j))
        h.write_text(page(i, S[i], j), encoding="utf-8")
        run(EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
            "--window-size=1920,1080", "--screenshot=" + str(png(i, j)), h.as_uri())
    if "--slides" in sys.argv:
        return
    sem = asyncio.Semaphore(3)
    await asyncio.gather(*(tts(text, sem) for _, _, text in segs))

    t, chapters, lst, prev = 0.0, [], [], None
    for i, j, text in segs:
        last = j == len(S[i]["say"]) - 1
        d = dur(audio_path(text)) + (0.8 if last else 0.3)   # respiration, plus longue en fin de slide
        seg = WORK / ("v%02d_%d.mp4" % (i, j))
        cur = png(i, j)
        fade = 0.5 if j == 0 else 0.35                        # fondu depuis l'image precedente
        run("ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-t", "%.2f" % d, "-i", str(prev or cur),
            "-loop", "1", "-framerate", str(FPS), "-t", "%.2f" % d, "-i", str(cur), "-i", str(audio_path(text)),
            "-filter_complex", "[0][1]xfade=transition=fade:duration=%.2f:offset=0,format=yuv420p[v];[2:a]apad[a]" % fade,
            "-map", "[v]", "-map", "[a]", "-t", "%.2f" % d,
            "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "96k", "-ar", "44100", "-ac", "1", str(seg))
        prev = cur
        if j == 0 and (not chapters or chapters[-1]["title"] != S[i]["ch"]):
            chapters.append({"title": S[i]["ch"], "t": round(t, 1)})
        lst.append("file '%s'" % seg.as_posix())
        t += dur(seg)
    (WORK / "list.txt").write_text("\n".join(lst), encoding="utf-8")
    meta = ";FFMETADATA1\ntitle=Cross-cultural negotiation - tout le cours\n"
    for k, c in enumerate(chapters):
        end = chapters[k + 1]["t"] if k + 1 < len(chapters) else t
        meta += "[CHAPTER]\nTIMEBASE=1/1000\nSTART=%d\nEND=%d\ntitle=%s\n" % (c["t"] * 1000, end * 1000, c["title"])
    (WORK / "meta.txt").write_text(meta, encoding="utf-8")
    (ROOT / "video").mkdir(exist_ok=True)
    run("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(WORK / "list.txt"), "-i", str(WORK / "meta.txt"),
        "-map_metadata", "1", "-c", "copy", "-movflags", "+faststart", str(ROOT / "video" / "cours.mp4"))
    (ROOT / "video" / "chapitres.js").write_text(
        "const CHAPITRES = " + json.dumps(chapters, ensure_ascii=False) + ";\n", encoding="utf-8")
    print("duree %.0f s, %d slides, %d segments, %d chapitres, voix %s" % (t, len(S), len(segs), len(chapters), VOICE))


asyncio.run(main())
