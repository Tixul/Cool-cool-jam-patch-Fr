"""Étiquettes graphiques (ressources d'écran) : détection, alphabet, re-rendu en français.

Image d'une ressource (ressource.Ressource.pixels) : couleurs 0-3, None = case vide.
- detecte(img) : groupes de pixels non-fond (fond = couleur la plus fréquente), regroupés en
  étiquettes (composantes 8-connexes fusionnées si elles se chevauchent verticalement et sont à
  moins de ECART px horizontalement). Triées haut->bas, gauche->droite.
- Une étiquette « bulle » = plaque (anneau couleur 2, intérieur 3) + lettres couleur 1.
- glyphes(img, boite, texte) : découpe des lettres (colonnes contenant la couleur LETTRE dans les
  rangées du corps) associées au texte anglais connu (sans espaces).
"""
from collections import Counter

ECART = 3


def fond(img):
    """Couleur de fond = couleur majoritaire des 4 coins (hors des plaques arrondies)."""
    H, W = len(img), len(img[0])
    coins = [img[0][0], img[0][W - 1], img[H - 1][0], img[H - 1][W - 1]]
    c = Counter(p for p in coins if p is not None)
    if not c:
        c = Counter(p for row in img for p in row if p is not None)
    return c.most_common(1)[0][0]


def composantes(img, bg):
    H, W = len(img), len(img[0])
    vu = [[False] * W for _ in range(H)]
    comps = []
    for y in range(H):
        for x in range(W):
            if vu[y][x] or img[y][x] in (None, bg):
                continue
            pile = [(x, y)]
            vu[y][x] = True
            px = []
            while pile:
                cx, cy = pile.pop()
                px.append((cx, cy))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < W and 0 <= ny < H and not vu[ny][nx] and img[ny][nx] not in (None, bg):
                            vu[ny][nx] = True
                            pile.append((nx, ny))
            xs = [p[0] for p in px]
            ys = [p[1] for p in px]
            comps.append([min(xs), min(ys), max(xs) + 1, max(ys) + 1, len(px)])
    return comps


def detecte(img, ecart=ECART, bg=None):
    if bg is None:
        bg = fond(img)
    cs = composantes(img, bg)
    groupes = []
    for c in sorted(cs, key=lambda c: (c[1], c[0])):
        fait = False
        for g in groupes:
            vy = min(g[3], c[3]) - max(g[1], c[1])
            dx = max(c[0] - g[2], g[0] - c[2])
            if vy > 0 and dx <= ecart:
                g[0], g[1] = min(g[0], c[0]), min(g[1], c[1])
                g[2], g[3] = max(g[2], c[2]), max(g[3], c[3])
                g[4] += c[4]
                fait = True
                break
        if not fait:
            groupes.append(list(c))
    # fusions en cascade
    change = True
    while change:
        change = False
        for i in range(len(groupes)):
            for j in range(i + 1, len(groupes)):
                a, b = groupes[i], groupes[j]
                vy = min(a[3], b[3]) - max(a[1], b[1])
                dx = max(b[0] - a[2], a[0] - b[2])
                if vy > 0 and dx <= ecart:
                    groupes[i] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]), a[4] + b[4]]
                    del groupes[j]
                    change = True
                    break
            if change:
                break
    groupes.sort(key=lambda g: (g[1] // 4, g[0]))
    return bg, groupes


def glyphes(img, boite, texte, lettre=1):
    """Lettres de l'étiquette : [(car, motif)], motif = rangées (valeurs 0-3) du corps,
    bornées aux colonnes de la lettre (couleur `lettre`), avec 1 colonne de marge."""
    x0, y0, x1, y1 = boite
    rows = [y for y in range(y0, y1) if sum(1 for x in range(x0, x1) if img[y][x] == lettre) >= 1]
    # corps = plus longue suite continue de rangées contenant la couleur lettre
    if not rows:
        return None
    seqs = []
    for y in rows:
        if seqs and y == seqs[-1][1]:
            seqs[-1][1] = y + 1
        else:
            seqs.append([y, y + 1])
    ry0, ry1 = max(seqs, key=lambda s: s[1] - s[0])
    cols = [x for x in range(x0, x1) if any(img[y][x] == lettre for y in range(ry0, ry1))]
    spans = []
    for x in cols:
        if spans and x == spans[-1][1]:
            spans[-1][1] = x + 1
        else:
            spans.append([x, x + 1])
    t = texte.replace(' ', '')
    if len(spans) != len(t):
        return None
    out = []
    for ch, (a, b) in zip(t, spans):
        motif = [[img[y][x] for x in range(a, b)] for y in range(ry0, ry1)]
        out.append((ch, motif))
    return out, (ry0, ry1)


def lignes(img, ecart=ECART):
    """Étiquettes regroupées en lignes (chevauchement vertical) : [(boite_ligne, [boites mots])]."""
    bg, gs = detecte(img, ecart)
    ls = []
    for g in sorted(gs, key=lambda g: (g[1], g[0])):
        for l in ls:
            b = l[0]
            if min(b[3], g[3]) - max(b[1], g[1]) > (min(b[3] - b[1], g[3] - g[1]) // 2):
                l[1].append(g[:4])
                l[0] = [min(b[0], g[0]), min(b[1], g[1]), max(b[2], g[2]), max(b[3], g[3])]
                break
        else:
            ls.append([g[:4], [g[:4]]])
    for l in ls:
        l[1].sort()
    ls.sort(key=lambda l: (l[0][1], l[0][0]))
    return bg, ls
