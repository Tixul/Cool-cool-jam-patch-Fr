"""Contrôle lang/<code>/hors_*.tsv :
    python tools/controle_hors.py --rom "Cool Cool Jam (Japan).ngc" [--lang fr] [-v]"""
import glob
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8')
import build   # noqa: E402
import textes  # noqa: E402

import argparse  # noqa: E402
ap = argparse.ArgumentParser()
ap.add_argument('--rom', required=True)
ap.add_argument('--lang', default='fr')
ap.add_argument('-v', action='store_true')
A = ap.parse_args()
build.LANGUE[0] = A.lang
jp = open(A.rom, 'rb').read()
pos = dict(textes.textes(jp))
err = 0
for f in sorted(glob.glob(os.path.join(build.dossier(), 'hors_*.tsv'))):
    for n, c in build.lit_tsv(f):
        try:
            s = int(c[0], 16)
            j = textes.rendu(jp, s + 2, pos[s])
            r = build.hors(j, c[1], c[2] if len(c) > 2 else '')
            build.code(r, False)
            if A.v:
                print(c[0], repr(j), '\n      ', repr(r))
        except Exception as e:
            err += 1
            print(os.path.basename(f), n, c[0], e)
print(err, 'erreur(s)')
