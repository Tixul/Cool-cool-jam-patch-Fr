"""Extrait les textes de VOTRE ROM japonaise (ils ne sont pas distribués) :

    python tools/lots.py "Cool Cool Jam (Japan).ngc" [TAILLE=250]

-> out/lots/lot_NN.tsv (dialogues : ADR <TAB> locuteur <TAB> texte japonais),
   out/noms.tsv (clé du locuteur pour lang/<code>/noms.tsv <TAB> nom japonais),
   out/hors.tsv (autres textes : ADR <TAB> texte japonais ; leurs adresses servent dans hors_*.tsv).
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import textes  # noqa: E402
import forme   # noqa: E402
import build   # noqa: E402

a = open(sys.argv[1], 'rb').read()
N = int(sys.argv[2]) if len(sys.argv) > 2 else 250
OUT = os.path.join(build.ICI, 'out')
os.makedirs(os.path.join(OUT, 'lots'), exist_ok=True)
dial = []
hors = []
noms = {}
for s, e in textes.textes(a):
    t = textes.rendu(a, s + 2, e)
    nom, corps, fin = forme.decoupe_jp(t)
    if nom is not None:
        dial.append('%06X\t%s\t%s%s' % (s, nom, corps, fin))
        noms[build.cle_nom(nom)] = nom
    else:
        hors.append('%06X\t%s' % (s, t))
for i in range(0, len(dial), N):
    k = i // N + 1
    open(os.path.join(OUT, 'lots', 'lot_%02d.tsv' % k), 'w', encoding='utf8').write('\n'.join(dial[i:i + N]) + '\n')
open(os.path.join(OUT, 'noms.tsv'), 'w', encoding='utf8').write(''.join('%s\t%s\n' % kv for kv in sorted(noms.items())))
open(os.path.join(OUT, 'hors.tsv'), 'w', encoding='utf8').write('\n'.join(hors) + '\n')
print(len(dial), 'dialogues,', (len(dial) + N - 1) // N, 'lots')
