"""Menu TUNING : valeurs de MESSAGE (vitesse) en sprites japonais ふつう / おそい / はやい.

Mesuré à l'émulateur : chaque valeur = sprites 8x8 sur 4 colonnes (x 120..144)
et 2 rangées (y 80 / 88). Tuiles 2 bpp dans le bloc 0x164B88.. (couleurs : 1 jaune, 2 orange,
3 rouge foncé, 0 transparent). Les tuiles du HAUT sont propres à chaque mot (sauf la 4e colonne
propres aussi : 0x164BE8 おそい, 0x164CB8 はやい) ; en bas, des tuiles vides partagées
(0x15B608 sous la 1re colonne de はやい : trait orange d'origine, partagé, laissé).
=> mot français en petites lettres 4x6 sur la rangée du haut ; tuiles du bas vidées.
  ふつう -> MOYEN, おそい -> LENT, はやい -> VITE.
"""
HAUT = {'MOYEN': (0x164BF8, 0x164C18, 0x164C38, 0x164C58),
        'LENT': (0x164B88, 0x164BA8, 0x164BC8, 0x164BE8),
        'VITE': (0x164C68, 0x164C88, 0x164CA8, 0x164CB8)}
A_VIDER = (0x164C08, 0x164C48, 0x164B98, 0x164BB8, 0x164BD8, 0x164C98)

L4 = {  # lettres 4x6
    'L': ['1000', '1000', '1000', '1000', '1000', '1111'],
    'E': ['1111', '1000', '1110', '1000', '1000', '1111'],
    'N': ['1001', '1101', '1101', '1011', '1011', '1001'],
    'T': ['1111', '0110', '0110', '0110', '0110', '0110'],
    'M': ['1001', '1111', '1111', '1001', '1001', '1001'],
    'O': ['0110', '1001', '1001', '1001', '1001', '0110'],
    'Y': ['1001', '1001', '0110', '0110', '0110', '0110'],
    'V': ['1001', '1001', '1001', '1001', '0110', '0110'],
    'I': ['0110', '0110', '0110', '0110', '0110', '0110'],
}


def bande(mot, larg):
    """Mot -> bande larg x 8 de couleurs (0 transparent, 1 remplissage, 2 contour)."""
    g = [[0] * larg for _ in range(8)]
    pas = 6
    x0 = (larg - pas * len(mot)) // 2 + 1
    for i, ch in enumerate(mot):
        for r, ligne in enumerate(L4[ch]):
            for c, v in enumerate(ligne):
                if v == '1':
                    g[1 + r][x0 + pas * i + c] = 1
    # contour orange autour du remplissage
    out = [row[:] for row in g]
    for y in range(8):
        for x in range(larg):
            if g[y][x] == 0 and any(0 <= y + dy < 8 and 0 <= x + dx < larg and g[y + dy][x + dx] == 1
                                    for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
                out[y][x] = 2
    return out


def tuile(px):
    b = bytearray()
    for r in range(8):
        w = 0
        for c in range(8):
            w |= px[r][c] << (14 - 2 * c)
        b += bytes([w & 0xFF, w >> 8])
    return bytes(b)


def applique(rom):
    for o in A_VIDER:
        rom[o:o + 16] = bytes(16)
    for mot, tuiles in HAUT.items():
        g = bande(mot, 8 * len(tuiles))
        for k, o in enumerate(tuiles):
            rom[o:o + 16] = tuile([row[8 * k:8 * k + 8] for row in g])
