"""Contrôle les dialogues traduits :
    python tools/controle.py --rom "Cool Cool Jam (Japan).ngc" [--lang fr] [-v] [lot_NN_fr.tsv ...]

Vérifie : adresses du lot présentes, variables {V…} identiques au japonais, caractères connus,
mise en forme possible (16 colonnes, 3 lignes, 47 tuiles). -v affiche le rendu boîte par boîte.
"""
import os
import re
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8')
import build   # noqa: E402
import forme   # noqa: E402
import textes  # noqa: E402

import argparse  # noqa: E402
import glob      # noqa: E402
ap = argparse.ArgumentParser()
ap.add_argument('--rom', required=True)
ap.add_argument('--lang', default='fr')
ap.add_argument('-v', action='store_true')
ap.add_argument('lots', nargs='*')
A = ap.parse_args()
build.LANGUE[0] = A.lang
v = A.v
jp = open(A.rom, 'rb').read()
pos = dict(textes.textes(jp))
N = build.noms()
fichiers = A.lots or sorted(glob.glob(os.path.join(build.dossier(), 'lot_*_%s.tsv' % A.lang)))
total = 0
for f in fichiers:
  if not os.path.dirname(f):
    f = os.path.join(build.dossier(), f)
  # lot japonais extrait par tools/lots.py (out/lots/lot_NN.tsv) : liste des adresses attendues
  src = os.path.join(build.ICI, 'out', 'lots', os.path.basename(f).replace('_%s.tsv' % A.lang, '.tsv'))
  attendu = [l.split('\t')[0] for l in open(src, encoding='utf8') if l.strip()] if os.path.exists(src) else []
  vus = set()
  err = 0
  nb = 0
  for n, c in build.lit_tsv(f):
      try:
          if len(c) != 2:
              raise ValueError('il faut 2 colonnes (ADR, texte)')
          s = int(c[0], 16)
          vus.add(c[0])
          t = textes.rendu(jp, s + 2, pos[s])
          nom, corps, fin = forme.decoupe_jp(t)
          if sorted(re.findall(r'\{V[0-9A-F]+\}', corps)) != sorted(re.findall(r'\{V[0-9A-F]+\}', c[1])):
              raise ValueError('variables différentes du japonais')
          if re.search(r'\{W\d\}', c[1]):
              raise ValueError('ne pas écrire {W1}/{W2} : remis automatiquement')
          b = forme.boites(N[build.cle_nom(nom)], c[1], fin)
          for x in b:
              build.code(x)
          nb += len(b)
          if v:
              print(c[0], '\n  ' + '\n  '.join(x.replace('/', '\n  ') for x in b))
      except Exception as e:
          err += 1
          print('ERREUR ligne %d (%s) : %s' % (n, c[0], e))
  manque = [a for a in attendu if a not in vus]
  if manque:
      err += 1
      print('MANQUENT :', ' '.join(manque))
  print('%s : %d erreur(s), %d textes, %d boîtes' % (os.path.basename(f), err, len(vus), nb))
  total += err
print('TOTAL :', total, 'erreur(s)')
sys.exit(1 if total else 0)
