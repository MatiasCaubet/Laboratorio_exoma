"""Genera la banda sonora del video: música electrónica suave y efectos.

Todo se sintetiza acá (sin muestras de terceros). Los momentos de cada efecto
salen de src/tiempos.json, el mismo archivo que usa la animación, así el sonido
queda sincronizado fotograma a fotograma.

Salida: audio/musica.wav y audio/efectos.wav (44,1 kHz, estéreo). La mezcla y
la normalización a -16 LUFS las hace ffmpeg (ver mezclar() al final).
"""

import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

RAIZ = Path(__file__).resolve().parent.parent
T = json.loads((RAIZ / "src" / "tiempos.json").read_text(encoding="utf-8"))
SR = 44100
FPS = T["fps"]
DUR = T["total"] / FPS + 0.5
N = int(DUR * SR)
rng = np.random.default_rng(7)


def seg(frame):
    return frame / FPS


def filtro(x, tipo, corte, orden=2):
    sos = butter(orden, corte, btype=tipo, fs=SR, output="sos")
    return sosfilt(sos, x)


def env(n, ataque, caida):
    """Envolvente con ataque lineal y caída exponencial (en segundos)."""
    t = np.arange(n) / SR
    a = np.clip(t / max(ataque, 1e-4), 0, 1)
    return a * np.exp(-np.maximum(t - ataque, 0) / caida)


def pegar(pista, sonido, t, gan=1.0, pan=0.0):
    i = int(t * SR)
    if i >= len(pista):
        return
    s = sonido[: len(pista) - i] * gan
    pista[i : i + len(s), 0] += s * (1 - max(pan, 0))
    pista[i : i + len(s), 1] += s * (1 + min(pan, 0))


def nota(m):
    return 440.0 * 2 ** ((m - 69) / 12)


# ---------------- Música ----------------
BPM = 100
PULSO = 60 / BPM
# La menor - Fa - Do - Sol, dos compases cada uno
ACORDES = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
COMPAS = 4 * PULSO
INICIO_RITMO = seg(T["intro"]["capas"][0])
INICIO_ARPEGIO = seg(T["ejemplos"][0]["inicio"])
FIN = seg(T["total"])


def pad(freq, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for h, amp in [(1, 1.0), (2, 0.35), (3, 0.18), (4, 0.08)]:
        for det in (-0.12, 0.12):
            s += amp * np.sin(2 * np.pi * freq * h * (1 + det / 100) * t + rng.uniform(0, 6.28))
    ataque = np.clip(t / 0.9, 0, 1)
    caida = np.clip((dur - t) / 0.9, 0, 1)
    return s * ataque * caida / 6


def bombo():
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    f = 45 + 75 * np.exp(-t / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.11)


def platillo():
    n = int(0.08 * SR)
    return filtro(rng.standard_normal(n), "highpass", 7000) * env(n, 0.001, 0.02)


def pluck(freq, dur=0.32):
    n = int(dur * SR)
    t = np.arange(n) / SR
    tri = 2 / np.pi * np.arcsin(np.sin(2 * np.pi * freq * t))
    return tri * env(n, 0.003, 0.09)


def bajo(freq, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(4 * np.pi * freq * t)
    return s * env(n, 0.01, 0.35)


musica = np.zeros((N, 2))
t = 0.0
k = 0
while t < FIN:
    acorde = ACORDES[(k // 2) % 4]
    for m in acorde:
        pegar(musica, pad(nota(m), COMPAS + 0.4), t, 0.5, pan=rng.uniform(-0.3, 0.3))
    if t >= INICIO_RITMO - 0.01:
        for p in range(4):
            tp = t + p * PULSO
            pegar(musica, bombo(), tp, 0.55)
            pegar(musica, platillo(), tp + PULSO / 2, 0.12, pan=0.25)
            if p in (0, 2):
                pegar(musica, bajo(nota(acorde[0] - 24), PULSO * 1.8), tp, 0.38)
    if t >= INICIO_ARPEGIO - 0.01:
        orden = [0, 1, 2, 1, 2, 0, 1, 2]
        for p in range(16):
            m = acorde[orden[p % 8]] + 12
            pegar(musica, pluck(nota(m)), t + p * PULSO / 4, 0.10, pan=0.35 if p % 2 else -0.35)
    t += COMPAS
    k += 1

musica = filtro(musica.T, "lowpass", 9000).T
tt = np.arange(N) / SR
musica *= np.clip(tt / 2.0, 0, 1)[:, None]  # entrada
musica *= np.clip((FIN - tt) / 2.5, 0, 1)[:, None]  # salida


# ---------------- Efectos ----------------
def whoosh(dur=0.45, sube=True):
    n = int(dur * SR)
    ruido = rng.standard_normal(n)
    partes = 24
    out = np.zeros(n)
    for i in range(partes):
        a, b = i * n // partes, (i + 1) * n // partes
        x = i / (partes - 1)
        centro = 500 + 2500 * (np.sin(np.pi * x) if sube else 1 - x)
        bp = filtro(ruido, "bandpass", [centro * 0.6, centro * 1.6])
        out[a:b] = bp[a:b]
    forma = np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
    return out * forma


def tick():
    n = int(0.03 * SR)
    clic = filtro(rng.standard_normal(n), "bandpass", [2500, 6000]) * env(n, 0.0005, 0.006)
    t = np.arange(n) / SR
    return clic + 0.3 * np.sin(2 * np.pi * 1800 * t) * env(n, 0.0005, 0.004)


def ding():
    n = int(1.2 * SR)
    t = np.arange(n) / SR
    s = 0
    for f, a, d in [(nota(84), 1.0, 0.5), (nota(88), 0.6, 0.4), (nota(91), 0.45, 0.35), (nota(96), 0.2, 0.2)]:
        s = s + a * np.sin(2 * np.pi * f * t) * env(n, 0.002, d)
    return s / 2


def error():
    n = int(0.32 * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for inicio in (0.0, 0.14):
        m = (t >= inicio) & (t < inicio + 0.12)
        s[m] += np.sign(np.sin(2 * np.pi * 150 * t[m])) * np.exp(-(t[m] - inicio) / 0.05)
    return filtro(s, "lowpass", 1400) * 0.6


def escaneo(dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 600 + 500 * t / dur
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * t))
    return s * np.clip(t / 0.05, 0, 1) * np.clip((dur - t) / 0.08, 0, 1) * 0.18


def pop():
    n = int(0.18 * SR)
    t = np.arange(n) / SR
    f = 300 + 900 * np.exp(-t / 0.02)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.05)


def subida(dur):
    n = int(dur * SR)
    x = np.linspace(0, 1, n)
    r = filtro(rng.standard_normal(n), "highpass", 1500)
    return r * x**2 * 0.25


efectos = np.zeros((N, 2))
I = T["intro"]
pegar(efectos, pop(), seg(10), 0.5)
for j, f in enumerate(I["capas"]):
    pegar(efectos, whoosh(0.4), seg(f) - 0.08, 0.55, pan=-0.2 + 0.2 * j)
    pegar(efectos, pop(), seg(f) + 0.12, 0.35)
pegar(efectos, subida(1.2), seg(T["regla"]["inicio"]) - 1.2, 0.6)

for e in T["ejemplos"]:
    pegar(efectos, whoosh(0.35, sube=False), seg(e["inicio"]), 0.35)
    for i, letra in enumerate(e["q"]):
        if letra != " ":
            pegar(efectos, tick(), seg(e["tipeo"] + i * e["framesPorLetra"]), 0.45, pan=rng.uniform(-0.2, 0.2))
    pasos = e["pasos"]
    for i, p in enumerate(pasos):
        parte = e["lanzamiento"] if i == 0 else pasos[i - 1]["veredicto"] + 12
        pegar(efectos, whoosh(seg(p["llega"] - parte) + 0.15), seg(parte), 0.7)
        pegar(efectos, escaneo(seg(p["veredicto"] - p["llega"])), seg(p["llega"]), 1.0)
        if p["resuelve"]:
            pegar(efectos, ding(), seg(p["veredicto"]), 0.75)
        else:
            pegar(efectos, error(), seg(p["veredicto"]), 0.5)
    pegar(efectos, whoosh(0.5), seg(e["salida"]), 0.6, pan=0.3)
    pegar(efectos, pop(), seg(e["salida"] + 16), 0.5, pan=0.3)

Ci = T["cierre"]
pegar(efectos, whoosh(0.6, sube=False), seg(Ci["inicio"]), 0.6)
for j, f in enumerate(Ci["tarjetas"]):
    pegar(efectos, pop(), seg(f), 0.5, pan=-0.4 + 0.4 * j)
pegar(efectos, ding(), seg(Ci["frase"]), 0.6)


def guardar(nombre, x):
    x = x / max(1e-9, np.abs(x).max()) * 0.89
    datos = (x * 32767).astype("<i2")
    import wave

    with wave.open(str(RAIZ / "audio" / nombre), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(datos.tobytes())


def mezclar():
    """Música a -10 dB bajo los efectos; mezcla normalizada a -16 LUFS."""
    destino = RAIZ / "public" / "audio.wav"
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-i", str(RAIZ / "audio" / "musica.wav"),
            "-i", str(RAIZ / "audio" / "efectos.wav"),
            "-filter_complex",
            "[0]volume=-10dB[m];[1]volume=-1dB[e];[m][e]amix=inputs=2:normalize=0,"
            "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=44100",
            "-t", f"{T['total'] / FPS:.3f}",
            str(destino),
        ],
        check=True,
    )
    print("audio listo:", destino)


guardar("musica.wav", musica)
guardar("efectos.wav", efectos)
mezclar()
