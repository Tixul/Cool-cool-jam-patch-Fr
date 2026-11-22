"""Clavier de saisie des noms : pages « hiragana » / « katakana » remplacées par du latin.

Mesuré le 22/11 :
- Tables de saisie (pointeurs 0x204990/0x204994) : page 1 en 0x4998, page 2 en 0x4A1C,
  12 colonnes × 11 cases. Colonne c de la table = colonne visuelle 11-c ; cases 0-4 = zone haute,
  5-10 = zone basse. Colonnes 0-5 basses = grille ABC (droite, gardée). 00 = case vide.
- Image : carte 12×12 mots (colonne par colonne, x = 1..12, y = 6..17 de SCR1, tuile = 0x60 + n)
  page 1 en 0x14680E, page 2 en 0x146942 ; tuiles 2 bpp page 1 en 0x1DF7B8 (122 max),
  page 2 en 0x1DFF58 (121 max). Couleurs : 2 = fond, 3 = encre.
- Boutons (SCR2) : 4 boutons × 4 tuiles, tuile du bouton b colonne k = 0x4B + b + 4k,
  données en 0x1DF208 + 16 × tuile.
La zone basse gauche (kana sonores) est vidée ; la ligne 4 de la zone haute aussi.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build   # noqa: E402
import police  # noqa: E402

TABLES = (0x4998, 0x4A1C)
CARTES = (0x14680E, 0x146942)
TUILES = (0x1DF7B8, 0x1DFF58)
MAXT = (122, 121)
BOUTONS = 0x1DF208
FONTE = 0x1E1758

HAUT = (['abcdefghijkl',
         'mnopqrstuvwx',
         'yzéèêëàâîïôû',
         'ùçœ.,\'-!?&()',
         '············'],
        ['ABCDEFGHIJKL',
         'MNOPQRSTUVWX',
         'YZÉÈÊÀÔÇ.,\'-',
         '!?&()+:;····',
         '············'])
ABC = ['ABCDEF', 'GHIJKL', 'MNOPQR', 'STUVWX', 'YZ0123', '456789']
LIBELLES = ('abc', 'ABC', 'Eff.', 'OK')


def octet(ch):
    return 0 if ch == '·' else build.INV[ch]


def pixels_glyphe(rom, code):
    """Glyphe de la police (déjà retouchée) -> 8 lignes de 8 valeurs 0/1 (encre)."""
    out = []
    for r in range(8):
        w = rom[FONTE + 16 * code + 2 * r] | rom[FONTE + 16 * code + 2 * r + 1] << 8
        out.append([1 if ((w >> (14 - 2 * c)) & 3) == 2 else 0 for c in range(8)])
    return out


def tuile(pix):
    out = bytearray()
    for r in range(8):
        w = 0
        for c in range(8):
            w |= (3 if pix[r][c] else 2) << (14 - 2 * c)
        out += bytes([w & 0xFF, w >> 8])
    return bytes(out)


def grille(p):
    """-> dict (colonne visuelle 0..11, ligne 0..11) -> caractère ('·' = vide)."""
    g = {}
    for x in range(12):
        for y in range(12):
            ch = '·'
            if y < 5:
                ch = HAUT[p][y][x]
            elif y >= 6 and x >= 6:
                ch = ABC[y - 6][x - 6]
            g[(x, y)] = ch
    return g


def applique(rom):
    for p in range(2):
        g = grille(p)
        # table de saisie
        for c in range(12):
            vis = 11 - c
            for r in range(5):
                rom[TABLES[p] + c * 11 + r] = octet(g[(vis, r)])
            for r in range(6):
                rom[TABLES[p] + c * 11 + 5 + r] = octet(g[(vis, 6 + r)]) if vis >= 6 else 0
        # tuiles + carte
        idx = {'·': 0}
        tuiles = [tuile([[0] * 8 for _ in range(8)])]
        for x in range(12):
            for y in range(12):
                ch = g[(x, y)]
                if ch not in idx:
                    idx[ch] = len(tuiles)
                    tuiles.append(tuile(pixels_glyphe(rom, build.INV[ch])))
                n = idx[ch]
                o = CARTES[p] + 2 * (x * 12 + y)
                rom[o:o + 2] = bytes([n, 0])
        assert len(tuiles) <= MAXT[p], len(tuiles)
        for i, t in enumerate(tuiles):
            rom[TUILES[p] + 16 * i:TUILES[p] + 16 * i + 16] = t
    # boutons : libellé centré sur 32 pixels
    for b, lib in enumerate(LIBELLES):
        larg = 8 * len(lib)
        x0 = (32 - larg) // 2
        bande = [[0] * 32 for _ in range(8)]
        for i, ch in enumerate(lib):
            pix = pixels_glyphe(rom, build.INV[ch])
            for r in range(8):
                for c in range(8):
                    if pix[r][c]:
                        bande[r][x0 + 8 * i + c] = 1
        for k in range(4):
            t = tuile([row[8 * k:8 * k + 8] for row in bande])
            n = 0x4B + b + 4 * k
            rom[BOUTONS + 16 * n:BOUTONS + 16 * n + 16] = t
