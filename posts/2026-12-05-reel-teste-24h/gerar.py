"""Reel de teste (para não seguidores): divulga o resumo diário "As últimas 24h no triathlon"."""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "templates"))
sys.path.insert(0, str(ROOT / "agente"))
import render as r  # noqa: E402
from reel import music, FPS  # noqa: E402

CAPAS = [("02/12", "posts/2026-12-02-04-ultimas24h/imagens/01.jpg"),
         ("03/12", "posts/2026-12-03-04-ultimas24h/imagens/01.jpg"),
         ("04/12", "posts/2026-12-04-04-ultimas24h/imagens/01.jpg")]


def pg(estilo, inner, cls=""):
    r.ESTILO = estilo
    return r.page(inner, cls)


def big(txt, size=200, color=None):
    c = f";color:{color}" if color else ""
    return f'<span class="closing fit-h" style="font-size:{size}px;line-height:.95{c}">{txt}</span>'


cenas = [
    (2.0, pg("lava", r.top("Para quem treina") + f'<div class="main">{big("Triatleta não tem tempo<b>.</b>", 210)}</div>')),
    (2.4, pg("lava", r.top("Para quem treina") + '<div class="main" style="gap:40px">'
             '<p class="text">Treino às 5h.<br>Trabalho o dia todo.<br>Notícia do triathlon?</p>'
             f'{big("Fica pra depois<b>.</b>", 150)}</div>')),
    (2.6, pg("split", r.top("A solução") + '<div class="main" style="gap:36px"><span class="kicker">Todo dia, um único post</span>'
             f'{big("As últimas 24h do triathlon<b>.</b>", 170)}'
             '<p class="note">Provas, resultados, inscrições, bastidores e treino. Tudo com fonte.</p></div>')),
]
for data, img in CAPAS:
    cenas.append((1.1, pg("split", r.top(f"Edição de {data}")
                          + f'<div class="main" style="align-items:center"><img src="{(ROOT / img).as_uri()}" '
                            'style="width:820px;box-shadow:0 30px 80px rgba(0,0,0,.35);border:2px solid #101114"></div>')))
cenas += [
    (2.2, pg("split", r.top("Todo dia") + '<div class="main" style="gap:24px"><span class="kicker">Publicado às</span>'
             '<span class="hero-num" style="font-size:420px">20h</span>'
             '<p class="text">1 minuto pra ficar por dentro.</p></div>')),
    (2.8, pg("lava", r.top("Siga") + f'<div class="main" style="gap:48px">{big("Fique por dentro todo dia<b>.</b>", 170)}'
             '<div class="actions"><span class="btn" style="font-size:40px;padding:26px 36px">Siga @allabouttri.ai</span></div></div>')),
]

XF = 0.3
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    r.render([c[1] for c in cenas], t / "f", "vertical")
    frames = sorted((t / "f").glob("*.jpg"))
    durs = [c[0] for c in cenas]
    inputs, filt = [], []
    for i, (f, d) in enumerate(zip(frames, durs)):
        inputs += ["-framerate", str(FPS), "-i", str(f)]
        filt.append(f"[{i}:v]format=yuv420p,loop=-1:1,trim=duration={d:.2f},setpts=PTS-STARTPTS,fps={FPS}[v{i}]")
    last, off = "v0", durs[0] - XF
    for i in range(1, len(frames)):
        tr = "fade" if i in (4, 5) else "slideleft"
        filt.append(f"[{last}][v{i}]xfade=transition={tr}:duration={XF}:offset={off:.2f}[x{i}]")
        last = f"x{i}"
        off += durs[i] - XF
    total = sum(durs) - XF * (len(frames) - 1)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filt), "-map", f"[{last}]",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), str(t / "v.mp4")], check=True)
    music(total, t / "a.wav", seed=7)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(t / "v.mp4"), "-i", str(t / "a.wav"), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(HERE / "reel.tmp.mp4")], check=True)
    (HERE / "reel.tmp.mp4").rename(HERE / "reel.mp4")
    import shutil
    shutil.copy(frames[0], HERE / "reel_capa.jpg")
    for i in (0, 2, 3, 6, 7):
        shutil.copy(frames[i], HERE / f"cena_{i+1:02d}.jpg")
print(f"reel.mp4 ({total:.1f}s)")
