"""Aperçu avant/après des étiquettes graphiques (lang/<code>/graphismes.tsv) : out/graph/ENTETE.png
    python tools/apercu_graph.py --rom "Cool Cool Jam (Japan).ngc" [--lang fr]
Nécessite Pillow (pip install pillow)."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8')
import graphismes  # noqa: E402
import ressource   # noqa: E402
from PIL import Image  # noqa: E402

import argparse  # noqa: E402
import police    # noqa: E402
ap = argparse.ArgumentParser()
ap.add_argument('--rom', required=True)
ap.add_argument('--lang', default='fr')
A = ap.parse_args()
jp = open(A.rom, 'rb').read()
ent = graphismes.lit_table(os.path.join(graphismes.ICI, 'lang', A.lang, 'graphismes.tsv'))
rom = bytearray(jp) + bytearray(b'\xff' * (0x400000 - len(jp)))
police.applique(rom)
pos = [0x240008]


def alloue(n, align=16):
    p = pos[0]
    if align == 16:
        while (p + 0x600000 - 0x347558) % 16:
            p += 1
    pos[0] = p + n + 1
    return p


bilan = graphismes.construit(rom, ent, alloue)
os.makedirs(os.path.join(graphismes.ICI, 'out', 'graph'), exist_ok=True)
for h, (a, b, c) in bilan.items():
    r0 = ressource.Ressource(jp, h)
    import struct
    q = graphismes.pointeurs(jp, h)
    v = struct.unpack_from('<I', rom, q[0])[0] if q else 0x200000 + h
    h1 = v - 0x600000 if v >= 0x800000 else v - 0x200000
    r1 = ressource.Ressource(rom, h1)
    t0 = os.path.join(graphismes.ICI, 'out', 'graph', '_a.png')
    t1 = os.path.join(graphismes.ICI, 'out', 'graph', '_b.png')
    ressource.png(r0, t0, 2)
    ressource.png(r1, t1, 2)
    i0, i1 = Image.open(t0), Image.open(t1)
    sh = Image.new('RGB', (i0.width + i1.width + 8, max(i0.height, i1.height)), (0, 0, 0))
    sh.paste(i0, (0, 0))
    sh.paste(i1, (i0.width + 8, 0))
    sh.save(os.path.join(graphismes.ICI, 'out', 'graph', '%06X.png' % h))
    print('%06X tuiles %d -> %d, %d col.' % (h, a, b, c))

for x in graphismes.ERREURS:
    print('ERREUR', x)
for k, v in graphismes.MANQUES.items():
    print('secours', k, v)
