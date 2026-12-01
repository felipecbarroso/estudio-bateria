"""Remove do bumbo as batidas que exigem pedal duplo.

Regra: quando há duas batidas de bumbo (notas 35/36) separadas por uma
semicolcheia, apaga a que cai fora da colcheia (posição ímpar no grid de 16).
Todo o resto do MIDI fica intacto.

Uso:
    python tools/remover_pedal_duplo.py entrada.mid saida.mid [--track N]

Sem --track, usa a primeira faixa que tem notas no canal 10 (índice 9).
Requer: pip install mido
"""
import argparse, collections
import mido

ap = argparse.ArgumentParser()
ap.add_argument("entrada"); ap.add_argument("saida")
ap.add_argument("--track", type=int, default=None)
a = ap.parse_args()

m = mido.MidiFile(a.entrada)
tpb = m.ticks_per_beat; S16 = tpb // 4; BAR = 4 * tpb  # assume 4/4
ti = a.track
if ti is None:
    ti = next(i for i, t in enumerate(m.tracks)
              if any(x.type == "note_on" and x.channel == 9 for x in t))
tr = m.tracks[ti]

ab = 0; evs = []
for x in tr:
    ab += x.time; evs.append((ab, x))
kicks = sorted({t for t, x in evs if x.type == "note_on" and x.velocity > 0 and x.note in (35, 36)})
ks = set(kicks)
remove = {t for t in kicks if (t - S16 in ks or t + S16 in ks) and ((t % BAR) // S16) % 2 == 1}

por_compasso = collections.defaultdict(list)
for t in sorted(remove):
    por_compasso[t // BAR + 1].append((t % BAR) // S16)
print(f"faixa {ti}: {len(remove)} batidas removidas", dict(por_compasso))

out = mido.MidiTrack(); pend = collections.Counter(); last = 0
for t, x in evs:
    if x.type in ("note_on", "note_off") and x.note in (35, 36):
        if x.type == "note_on" and x.velocity > 0 and t in remove:
            pend[x.note] += 1; continue
        if (x.type == "note_off" or x.velocity == 0) and pend[x.note] > 0:
            pend[x.note] -= 1; continue
    out.append(x.copy(time=t - last)); last = t
m.tracks[ti] = out
m.save(a.saida)
