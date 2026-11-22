"""Traduction des étiquettes graphiques (ressources d'écran).

Table lang/<code>/graphismes.tsv, une ligne par ligne de texte :
  ENTETE <TAB> x0,y0,x1,y1 <TAB> anglais <TAB> français <TAB> options
  - boîte en pixels de la ressource (zone effacée puis redessinée) ;
  - anglais : texte d'origine (mots séparés par espaces = plaques séparées) : sert à extraire
    l'alphabet du style (tranches de plaque complètes par lettre) ;
  - options : g/c/d (alignement, défaut c), rot=90|180|270 (ressource tournée : le texte est
    rendu à plat puis tourné), src=ENTETE:x0,y0,x1,y1 (prendre le style ailleurs), lettre=N.
Un style = (hauteur de plaque, rangées du corps) ; alphabet = toutes les lettres vues dans ce
style dans la table. Lettre absente -> lettre de secours dessinée (masques.M) sur une tranche
de plaque « vide ».
Écriture : la ressource est redécoupée (tuiles dédoublonnées, miroirs H/V), tuiles placées sur la
puce 2 (index 32 bits : mots 14 = poids fort, 16 = poids faible de l'en-tête, adresse =
0x347558 + 16 × index), nombre de tuiles mis à jour, carte réécrite sur place.
"""
import os
import sys
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ressource   # noqa: E402

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ACCENTS = str.maketrans('ÉÈÊËÀÂÎÏÔÛÙÇŒ', 'EEEEAAIIOUUCE')


def lit_table(chemin=None):
    chemin = chemin or os.path.join(ICI, 'lang', 'fr', 'graphismes.tsv')
    out = []
    for n, l in enumerate(open(chemin, encoding='utf8'), 1):
        l = l.rstrip('\n')
        if not l.strip() or l.startswith('#'):
            continue
        c = l.split('\t')
        while len(c) < 5:
            c.append('')
        out.append(dict(n=n, entete=int(c[0], 16), boite=tuple(int(v) for v in c[1].split(',')),
                        en=c[2], fr=c[3], opt=c[4]))
    return out


def opt(o, cle, defaut=None):
    for t in o.split():
        if t.startswith(cle + '='):
            return t.split('=', 1)[1]
        if t == cle:
            return True
    return defaut


def tourne(img, deg):
    """Rotation d'une image (liste de rangées) de deg degrés dans le sens horaire."""
    if deg == 0:
        return [r[:] for r in img]
    if deg == 180:
        return [r[::-1] for r in img[::-1]]
    H, W = len(img), len(img[0])
    if deg == 90:      # horaire
        return [[img[H - 1 - y][x] for y in range(H)] for x in range(W)]
    if deg == 270:
        return [[img[y][W - 1 - x] for y in range(H)] for x in range(W)]
    raise ValueError(deg)


def oriente(img, o):
    """Image à plat -> orientation de la ressource (o = '0', '90', '180', '270', suffixe 'm' =
    miroir horizontal appliqué après la rotation)."""
    o = str(o)
    z = tourne(img, int(o.rstrip('m')))
    return [r[::-1] for r in z] if o.endswith('m') else z


def desoriente(img, o):
    o = str(o)
    z = [r[::-1] for r in img] if o.endswith('m') else img
    return tourne(z, (360 - int(o.rstrip('m'))) % 360)


def extrait(img, boite, o):
    x0, y0, x1, y1 = boite
    zone = [row[x0:x1] for row in img[y0:y1]]
    return desoriente(zone, o)


# ---------------------------------------------------------------- alphabets
class Style:
    def __init__(self, cle):
        self.cle = cle
        self.lettres = defaultdict(list)
        self.gauche = []
        self.droite = []
        self.bords = {}          # ressource -> (gauche, droite) : bords de plaque propres à chaque étiquette
        self.vide = []

    def choix(self, ch, hr=None):
        """Variante la plus fréquente de la lettre (hr : hauteur réelle exigée)."""
        tout = self.lettres.get(ch, [])
        v = [t for t, h, src in tout if src == SRC[0] and (hr is None or abs(h - hr) <= 1)]
        if not v:
            v = [t for t, h, src in tout if hr is None or h == hr]
        if not v and hr is not None:
            v = [t for t, h, src in tout if abs(h - hr) <= 1]
        if not v:
            return None
        c = Counter(tuple(tuple(col) for col in b) for b in v)
        return [list(col) for col in c.most_common(1)[0][0]]


def plaques(zone, bg, lettre=1):
    """Plaques (mots) d'une zone horizontale : composantes de pixels non-fond regroupées."""
    import etiquettes
    _, gs = etiquettes.detecte(zone, 1, bg)
    gs = [g for g in gs if g[3] - g[1] >= 5 and g[2] - g[0] >= 3]     # miettes (coins de cadre)
    return [g[:4] for g in sorted(gs, key=lambda g: g[0])]


def fond_zone(zone, e, defaut):
    """Fond d'une zone : option fond=N, sinon couleur majoritaire des coins de la zone."""
    if opt(e['opt'], 'fond'):
        return int(opt(e['opt'], 'fond'))
    import etiquettes
    try:
        return etiquettes.fond(zone)
    except Exception:
        return defaut


def decoupe_mot(zone, pl, mot, lettre=1):
    """Tranches (colonnes complètes de la plaque) par lettre ; None si incohérent."""
    x0, y0, x1, y1 = pl
    m = 2 if (x1 - x0) > 8 and (y1 - y0) > 10 else 0     # intérieur de la plaque
    ix0, ix1 = x0 + m, x1 - m
    rows = [y for y in range(y0 + m, y1 - m) if any(zone[y][x] == lettre for x in range(ix0, ix1))]
    if not rows:
        return None
    # corps = plus longue suite continue
    seqs = []
    for y in rows:
        if seqs and y == seqs[-1][1]:
            seqs[-1][1] = y + 1
        else:
            seqs.append([y, y + 1])
    ry0, ry1 = max(seqs, key=lambda s: s[1] - s[0])
    cols = [x for x in range(ix0, ix1) if any(zone[y][x] == lettre for y in range(ry0, ry1))]
    spans = []
    for x in cols:
        if spans and x == spans[-1][1]:
            spans[-1][1] = x + 1
        else:
            spans.append([x, x + 1])
    if len(spans) != len(mot):
        return None

    W = len(zone[0])

    def col(x):
        x = max(0, min(W - 1, x))
        return [zone[y][x] for y in range(y0, y1)]
    gauche = [col(x) for x in range(x0, spans[0][0] - 1)]
    tr = []
    for i, (a, b) in enumerate(spans):
        fin = spans[i + 1][0] - 1 if i + 1 < len(spans) else b + 1
        tr.append([col(x) for x in range(a - 1, fin)])
    droite = [col(x) for x in range(spans[-1][1] + 1, x1)]
    # hauteur réelle des lettres (rangées contenant la couleur des lettres) : distingue deux
    # étiquettes de même plaque mais de lettres de tailles différentes
    hs = [haut_lettre(t, lettre, ry0 - y0, ry1 - y0) for t, ch in zip(tr, mot) if ch.isalpha()]
    hr = Counter(hs).most_common(1)[0][0] if hs else None
    return (y1 - y0, ry0 - y0, ry1 - y0, hr), gauche, tr, droite


def haut_lettre(t, lettre=1, b0=None, b1=None):
    """Hauteur d'une lettre : rangées de sa tranche contenant la couleur des lettres (autour du
    corps b0..b1 de la plaque : les coins de plaque sur fond de même couleur ne comptent pas)."""
    y0 = 0 if b0 is None else max(0, b0 - 2)
    y1 = len(t[0]) if b1 is None else min(len(t[0]), b1 + 2)
    return sum(1 for y in range(y0, y1) if any(c[y] == lettre for c in t[1:-1] or t))


STYLES = {}


ALPHA = {}       # alpha=NOM : {nom: {lettre: colonnes}} (polices à lettres séparées, ex. générique)


def tranches_alpha(zone, bg):
    """Lettres séparées par des colonnes de fond : [(x0, x1)]."""
    H, W = len(zone), len(zone[0])
    occ = [any(zone[y][x] != bg for y in range(H)) for x in range(W)]
    sp = []
    for x in range(W):
        if occ[x]:
            if sp and sp[-1][1] == x:
                sp[-1][1] = x + 1
            else:
                sp.append([x, x + 1])
    return sp


def apprend_alpha(rom, entrees):
    import etiquettes
    for e in entrees:
        a = opt(e['opt'], 'alpha')
        if not a or not e['en']:
            continue
        img = ressource.Ressource(rom, e['entete']).pixels()
        bg = fond_zone(img, e, etiquettes.fond(img))
        zone = [[bg if p is None else p for p in row] for row in extrait(img, e['boite'], '0')]
        sp = tranches_alpha(zone, bg)
        mot = e['en'].replace(' ', '')
        if len(sp) != len(mot):
            continue
        d = ALPHA.setdefault(a, {})
        for (x0, x1), ch in zip(sp, mot):
            d.setdefault(ch, [[zone[y][x] for y in range(len(zone))] for x in range(x0, x1)])


def rend_alpha(e, bg, H):
    """Mot FR en colonnes (pas de 2 colonnes, espace = 6) dans la police apprise."""
    d = ALPHA[opt(e['opt'], 'alpha')]
    pas = int(opt(e['opt'], 'pas', 2))
    cols = []
    for ch in e['fr'].upper().translate(ACCENTS):
        if ch == ' ':
            cols += [[bg] * H for _ in range(6)]
            continue
        if ch not in d:
            raise ValueError('lettre %r absente de la police %s' % (ch, opt(e['opt'], 'alpha')))
        if cols:
            cols += [[bg] * H for _ in range(pas)]
        cols += [c[:] for c in d[ch]]
    return cols


PILE = {}        # texte vertical (lettres droites empilées) : {lettre: [bloc de rangées]}, + 'vide' / 'haut' / 'bas'


def coupe_pile(zone, pl, mot, lettre=1):
    """Plaque verticale de lettres droites empilées -> (haut, [blocs], bas) ; blocs = rangées
    complètes de la plaque, coupées à mi-chemin entre deux lettres. None si incohérent."""
    x0, y0, x1, y1 = pl
    ys = [y for y in range(y0, y1) if any(zone[y][x] == lettre for x in range(x0, x1))]
    runs = []
    for y in ys:
        if runs and y == runs[-1][1]:
            runs[-1][1] = y + 1
        else:
            runs.append([y, y + 1])
    if len(runs) != len(mot):
        return None
    cuts = [y0]
    for (a, b), (c, d) in zip(runs, runs[1:]):
        cuts.append((b + c) // 2)
    cuts.append(y1)
    rang = lambda y: [zone[y][x] for x in range(x0, x1)]     # noqa: E731
    haut = [rang(y) for y in range(y0, runs[0][0] - 1)]
    bas = [rang(y) for y in range(runs[-1][1] + 1, y1)]
    blocs = []
    for i, (a, b) in enumerate(runs):
        lo = max(cuts[i], a - 1) if i == 0 else cuts[i]
        hi = min(cuts[i + 1], b + 1) if i == len(runs) - 1 else cuts[i + 1]
        blocs.append([rang(y) for y in range(lo, hi)])
    return haut, blocs, bas


def apprend_pile(rom, entrees):
    import etiquettes
    for e in entrees:
        if not opt(e['opt'], 'pile') or not e['en'] or opt(e['opt'], 'nolearn'):
            continue
        img = ressource.Ressource(rom, e['entete']).pixels()
        bg = fond_zone(img, e, etiquettes.fond(img))
        zone = [[bg if p is None else p for p in row] for row in extrait(img, e['boite'], opt(e['opt'], 'rot', '0'))]
        pls = plaques(zone, bg)
        mots = e['en'].split()
        if len(pls) != len(mots):
            continue
        pls = sorted(pls, key=lambda p: p[1])
        for pl, mot in zip(pls, mots):
            d = coupe_pile(zone, pl, mot)
            if not d:
                continue
            haut, blocs, bas = d
            W = pl[2] - pl[0]
            PILE.setdefault(('haut', W), haut)
            PILE.setdefault(('bas', W), bas)
            # bouts de plaque propres à la 1re / dernière lettre (la plaque épouse la lettre)
            PILE.setdefault(('haut', mot[0], W), haut)
            PILE.setdefault(('bas', mot[-1], W), bas)
            for ch, b in zip(mot, blocs):
                PILE.setdefault((ch, W), b)
                # rangée « vide » (intérieur de plaque sans lettre) pour les lettres de secours
                for r in b:
                    if 1 not in r and r.count(r[len(r) // 2]) > W // 2:
                        PILE.setdefault(('vide', W), r)


def bloc_pile(ch, W):
    """Bloc d'une lettre pour une plaque verticale de largeur W : appris, sinon lettre droite du
    petit alphabet (16,4,12) peinte sur des rangées vides."""
    if (ch, W) in PILE:
        return [r[:] for r in PILE[(ch, W)]]
    st = STYLES.get((16, 4, 12))
    t = st.choix(ch) if st else None
    vide = PILE.get(('vide', W))
    if t is None or vide is None:
        raise ValueError('lettre %r absente (texte vertical, largeur %d)' % (ch, W))
    b0, b1 = st.cle[1], st.cle[2]
    xs = [x for x in range(len(t)) if any(t[x][y] in (1, 2) for y in range(b0, b1))]
    lw = xs[-1] - xs[0] + 1
    ox = (W - lw) // 2
    rows = []
    for y in range(b0 - 1, b1 + 1):
        r = vide[:]
        for i, x in enumerate(range(xs[0], xs[-1] + 1)):
            v = t[x][y]
            if v in (1, 2) or (v == 3 and any(t[xx][yy] == 1 for xx in range(max(0, x - 1), min(len(t), x + 2))
                                                for yy in range(max(0, y - 1), min(len(t[0]), y + 2)))):
                if 0 <= ox + i < W:
                    r[ox + i] = v
        rows.append(r)
    return [vide[:]] + rows + [vide[:]]


def apprend(rom, entrees):
    """Construit les alphabets à partir des textes anglais de la table."""
    for e in entrees:
        if not e['en'] or opt(e['opt'], 'nolearn'):
            continue
        r = ressource.Ressource(rom, e['entete'])
        img = r.pixels()
        import etiquettes
        bg = etiquettes.fond(img)
        deg = opt(e['opt'], 'rot', '0')
        zone = extrait(img, e['boite'], deg)
        bg = fond_zone(zone, e, bg)
        zone = [[bg if p is None else p for p in row] for row in zone]
        mots = e['en'].split()
        pls = plaques(zone, bg)
        if len(pls) != len(mots):
            continue
        for pl, mot in zip(pls, mots):
            d = decoupe_mot(zone, pl, mot.replace('_', ' '), int(opt(e['opt'], 'lettre', 1)))
            if not d:
                continue
            cle, g, tr, dr = d
            st = STYLES.setdefault(cle[:3], Style(cle[:3]))
            if not st.gauche:
                st.gauche, st.droite = g, dr
            # fin de plaque tronquée (plaque qui épouse la dernière lettre, ex. « L ») : bord gauche en miroir
            def couvre(cs):
                return max([sum(1 for v in c if v != bg) for c in cs] or [0])
            if g and couvre(dr) < 0.8 * couvre(g):
                dr = [c[:] for c in reversed(g)]
            st.bords.setdefault(e['entete'], (g, dr))
            for ch, t in zip(mot, tr):
                st.lettres[ch].append((t, haut_lettre(t, int(opt(e['opt'], 'lettre', 1)), cle[1], cle[2]),
                                       e['entete']))
                if not st.vide:
                    st.vide = [t[0]]          # colonne séparatrice = tranche « vide »


HR = [None]          # hauteur réelle des lettres de l'étiquette en cours
SRC = [None]         # ressource en cours (ses propres lettres sont préférées)


def rend_mot(st, mot, bg):
    gauche, droite = st.bords.get(SRC[0], (st.gauche, st.droite))
    cols = [c[:] for c in gauche]
    for ch in mot.upper().translate(ACCENTS):
        t = st.choix(ch, HR[0])
        if t is None:
            t = secours(st, ch, bg)
        # rangées hors plaque (fond dans la colonne vide de l'étiquette) : fond imposé, pour ne pas
        # importer le fond d'une autre étiquette avec une lettre empruntée
        vide = vide_de(st)
        for c in t:
            c = c[:]
            for y in range(min(len(c), len(vide))):
                if vide[y] == bg:
                    c[y] = bg
            cols.append(c)
    cols += [c[:] for c in droite]
    return cols


MANQUES = Counter()
ERREURS = []


def emprunte(st, ch):
    """Lettre absente (à la hauteur réelle HR) : même lettre d'un autre style au corps identique,
    sinon n'importe quelle variante mise à l'échelle sur le vrai corps du style cible."""
    H, b0, b1 = st.cle[:3]
    for cle, autre in STYLES.items():
        if autre is st or cle[1:] != st.cle[1:]:
            continue
        t = autre.choix(ch, HR[0])
        if t is None:
            continue
        vide = vide_de(st)
        out = []
        for col in t:
            c = vide[:]
            for y in range(b1 - b0):
                c[b0 + y] = col[cle[1] + y]
            out.append(c)
        return out
    # autre hauteur : vrai corps de la lettre source (rangées/colonnes contenant la couleur 1)
    # mis à l'échelle sur le vrai corps des lettres du style cible
    cands = []
    for cle, autre in STYLES.items():
        for t, h, _src in autre.lettres.get(ch, []):
            cands.append((0, cle, t, vide_de(autre, _src)))
    if not cands:
        return None
    ty0, ty1 = corps_reel(st)
    vide = vide_de(st)

    def hr_(t, cle):
        rs = rangs(t, cle)
        return (rs[0], rs[-1] + 1) if rs else (0, 0)
    # même hauteur de lettre ailleurs : copie telle quelle (contour compris), alignée sur le corps ;
    # les pixels égaux au fond de plaque source deviennent le fond de plaque cible
    memes = [c for c in cands if hr_(c[2], c[1])[1] - hr_(c[2], c[1])[0] == ty1 - ty0]
    if memes:
        # source préférée : fond de plaque identique au nôtre autour de la lettre, puis la plus fréquente
        def accord(c):
            a0, a1 = hr_(c[2], c[1])
            dd = ty0 - a0
            return sum(1 for y in range(max(0, a0 - 2), min(len(c[3]), a1 + 2))
                       if 0 <= y + dd < len(vide) and c[3][y] == vide[y + dd])
        best = max(accord(c) for c in memes)
        memes = [c for c in memes if accord(c) == best]
        k = Counter((tuple(map(tuple, c[2])), tuple(c[3]), c[1]) for c in memes).most_common(1)[0][0]
        t, vs = [list(x) for x in k[0]], list(k[1])
        sy0, sy1 = hr_(t, k[2])
        d = ty0 - sy0
        out = []
        # on garde le corps (couleur 1) et ses reflets (couleur 2 touchant le corps) ; le reste
        # prend le fond de plaque cible
        def corps(x, y):
            return any(0 <= x + i < len(t) and 0 <= y + j < len(t[0]) and t[x + i][y + j] == 1
                       for i in (-1, 0, 1) for j in (-1, 0, 1))
        for x, col in enumerate(t):
            c = vide[:]
            for y in range(max(0, sy0 - 2), min(len(col), sy1 + 2)):
                Y = y + d
                if 0 <= Y < len(c) and (col[y] == 1 or (col[y] != vs[y] and corps(x, y))):
                    c[Y] = col[y]
            out.append(c)
        return out
    cands = [c[:3] for c in cands]
    # on préfère la source dont le vrai corps a la hauteur la plus proche
    def hreel(t, cle):
        rs = rangs(t, cle)
        return (rs[-1] - rs[0] + 1) if rs else 0
    _, cle, t = min(cands, key=lambda c: abs(hreel(c[2], c[1]) - (ty1 - ty0)))
    rs = rangs(t, cle)
    xs = [x for x in range(len(t)) if any(v == 1 for v in t[x])]
    sy0, sy1 = rs[0], rs[-1] + 1
    sx0, sx1 = xs[0], xs[-1] + 1
    hs, ht = sy1 - sy0, ty1 - ty0
    ws = sx1 - sx0
    wt = max(1, round(ws * ht / hs))
    vide = vide_de(st)
    out = [vide[:]]
    for x in range(wt):
        sx = sx0 + min(ws - 1, x * ws // wt)
        c = vide[:]
        for y in range(ht):
            sy = sy0 + min(hs - 1, y * hs // ht)
            v = t[sx][sy]
            c[ty0 + y] = v if v in (1, 2) else vide[ty0 + y]
        out.append(c)
    out.append(vide[:])
    return out


def vide_de(st, src=None):
    """Colonne « vide » (plaque sans lettre) propre à l'étiquette src (défaut : ressource en cours) :
    rangée par rangée, couleur la plus fréquente des pixels éloignés (> 2 px) de toute lettre."""
    src = SRC[0] if src is None else src
    cle = (src, id(st))
    if cle in _VIDES:
        return _VIDES[cle][:]
    ts = [t for v in st.lettres.values() for t, h, s_ in v if s_ == src]
    base = st.vide[0][:] if st.vide else None
    if not ts:
        return base[:]
    H = len(ts[0][0])
    out = base[:]
    b0, b1 = st.cle[1], st.cle[2]
    for y in range(H):
        if b0 <= y < b1:
            # rangées du corps : fond de plaque = couleur la plus fréquente hors lettre et reflet
            c = Counter(t[x][y] for t in ts for x in range(len(t)) if t[x][y] not in (1, 2))
            if c:
                out[y] = c.most_common(1)[0][0]
                continue
        c = Counter(t[x][y] for t in ts for x in range(len(t)) if t[x][y] != 1)
        if c:
            out[y] = c.most_common(1)[0][0]
    _VIDES[cle] = out
    return out[:]


_VIDES = {}


def rangs(t, cle, tous=False):
    """Rangées de la tranche contenant la couleur des lettres, limitées autour du corps de la
    plaque (les coins de plaque posés sur un fond jaune ne comptent pas) ; tous=True : une entrée
    par pixel (pour des statistiques)."""
    y0, y1 = max(0, cle[1] - 2), min(len(t[0]), cle[2] + 2)
    cols = t[1:-1] or t
    if tous:
        return [y for c in cols for y in range(y0, y1) if c[y] == 1]
    return [y for y in range(y0, y1) if any(c[y] == 1 for c in cols)]


def corps_reel(st):
    """Rangées réellement occupées par la couleur 1 dans les lettres du style (hauteur HR)."""
    ys = []
    for v in st.lettres.values():
        for t, h, _ in v:
            if HR[0] is not None and h != HR[0]:
                continue
            ys += rangs(t, st.cle, tous=True)
    if not ys:
        return st.cle[1], st.cle[2]
    from collections import Counter
    c = Counter(ys)
    # rangées présentes dans au moins 5 % des pixels -> bornes robustes
    seuil = max(1, len(ys) // 200)
    ok = sorted(y for y, n in c.items() if n >= seuil)
    return ok[0], ok[-1] + 1


def secours(st, ch, bg):
    """Lettre absente : empruntée à un style voisin, sinon masque gras (masques.M) dessiné
    sur des tranches vides du style (lettre couleur 1, bord couleur 2)."""
    t = emprunte(st, ch)
    if t is not None:
        return t
    import masques
    MANQUES[(st.cle, ch)] += 1
    H, b0, b1 = st.cle[:3]
    m = masques.masque(ch, b1 - b0)
    if m is None:
        raise ValueError('lettre %r absente du style %s' % (ch, st.cle))
    w = len(m[0]) + 1                       # trait épaissi d'un pixel vers la droite
    g = [[0] * w for _ in range(b1 - b0)]
    for y in range(b1 - b0):
        for x in range(w - 1):
            if m[y][x]:
                g[y][x] = g[y][x + 1] = 1
    vide = vide_de(st)
    cols = [vide[:] for _ in range(w + 1)]
    for x in range(w):
        for y in range(b1 - b0):
            if g[y][x]:
                cols[x + 1][b0 + y] = 1
    return cols


def rend_ligne(fr, cle, bg, ecart=6, copies=None):
    HR[0] = cle[3] if len(cle) > 3 else None
    cle = cle[:3]
    """copies : {mot anglais: (colonnes de la plaque d'origine, décalage vertical)} -> mot recopié
    tel quel (ex. plaque « ! » ou « ? » plus haute que les mots)."""
    st = STYLES[cle]
    H = cle[0]
    morceaux = []
    for i, mot in enumerate(fr.split(' ')):
        if copies and mot in copies:
            morceaux.append(copies[mot])
        elif copies and len(mot) > 1 and ('*' + mot[-1]) in copies:
            # ponctuation finale débordant de la plaque (« ? » d'origine) : mot rendu sans sa fin de
            # plaque + queue de la plaque anglaise recopiée (ponctuation et fin de plaque)
            queue, dyq = copies['*' + mot[-1]]
            corps = rend_mot(st, mot[:-1].replace('_', ' '), bg)
            dr_ = st.bords.get(SRC[0], (st.gauche, st.droite))[1]
            corps = corps[:len(corps) - len(dr_)] if dr_ else corps
            haut_q = max(0, -dyq)
            Hc = max(H + haut_q, len(queue[0]) + dyq + haut_q)
            cols_m = []
            for col in corps:
                c = [bg] * Hc
                for y, v in enumerate(col):
                    c[y + haut_q] = v
                cols_m.append(c)
            for col in queue:
                c = [bg] * Hc
                for y, v in enumerate(col):
                    if 0 <= y + dyq + haut_q < Hc:
                        c[y + dyq + haut_q] = v
                cols_m.append(c)
            morceaux.append((cols_m, -haut_q))
        else:
            morceaux.append((rend_mot(st, mot.replace('_', ' '), bg), 0))
    haut = max([0] + [-dy for c, dy in morceaux])
    Ht = max(H + haut, max(len(c[0]) - dy + haut for c, dy in morceaux if c))
    cols = []
    for i, (c, dy) in enumerate(morceaux):
        if i:
            cols += [[bg] * Ht for _ in range(ecart)]
        for col in c:
            colonne = [bg] * Ht
            for y, v in enumerate(col):
                Y = y + dy + haut
                if 0 <= Y < Ht:
                    colonne[Y] = v
            cols.append(colonne)
    return [[cols[x][y] for x in range(len(cols))] for y in range(Ht)], haut


# ---------------------------------------------------------------- application
def style_de(img, e, bg):
    deg = opt(e['opt'], 'rot', '0')
    zone = extrait(img, e['boite'], deg)
    bg = fond_zone(zone, e, bg)
    zone_n = [[bg if p is None else p for p in row] for row in zone]
    mots = e['en'].split()
    pls = plaques(zone_n, bg)
    if len(pls) == len(mots):
        for pl, mot in zip(pls, mots):
            d = decoupe_mot(zone_n, pl, mot, int(opt(e['opt'], 'lettre', 1)))
            if d:
                return d[0]
    raise ValueError('style introuvable (ligne %d)' % e['n'])


def rend_masque(fr, h, fond_c, rempli, contour, gras=True, chasse=0):
    """Texte en police dessinée (masques.M) grasse, contour 1 px : rangées h+2."""
    import masques
    cols = []
    for ch in fr.upper().translate(ACCENTS):
        if ch == ' ':
            cols += [[0] * h for _ in range(chasse or 3)]
            continue
        n0 = len(cols)
        m = masques.masque(ch, h)
        if m is None:
            raise ValueError('lettre %r absente des masques' % ch)
        w = len(m[0])
        g = [[0] * (w + 1) for _ in range(h)]
        for y in range(h):
            for x in range(w):
                if m[y][x]:
                    g[y][x] = 1
                    if gras:
                        g[y][x + 1] = 1
        for x in range(w + (1 if gras else 0)):
            cols.append([g[y][x] for y in range(h)])
        cols.append([0] * h)
        while chasse and len(cols) - n0 < chasse:      # chasse fixe (police à pas constant)
            cols.append([0] * h)
    W = len(cols) + 2
    H = h + 2
    img = [[fond_c] * W for _ in range(H)]
    for x, col in enumerate(cols):
        for y, v in enumerate(col):
            if v:
                img[y + 1][x + 1] = rempli
    for y in range(H):
        for x in range(W):
            if img[y][x] == fond_c and any(0 <= y + dy < H and 0 <= x + dx < W and img[y + dy][x + dx] == rempli
                                          for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
                img[y][x] = contour
    return img


_POL = None


def glyphes8(txt):
    """Glyphes 8x8 (0/1) de la police du jeu retouchée (accents FR)."""
    global _POL
    import build
    import police
    if _POL is None:
        _POL = bytearray(ROM[0])          # ROM en construction : police française déjà appliquée
    out = []
    for ch in txt:
        code = 0 if ch == ' ' else build.INV[ch]
        g = []
        for r in range(8):
            w = _POL[police.BASE + 16 * code + 2 * r] | _POL[police.BASE + 16 * code + 2 * r + 1] << 8
            g.append([1 if ((w >> (14 - 2 * c)) & 3) == 2 else 0 for c in range(8)])
        out.append(g)
    return out


ROM = [None]     # ROM d'origine (colle= entre ressources)
PALREQ = {}      # (x, y) pixel de la ressource -> palette demandée pour sa case (barres d'aide)


def pal_touche(ch):
    return {'A': 1, 'B': 2}.get(ch, 3)


def rend_commande(fr, pad=0, fond=2, c_lib=1, c_touche=3):
    """Barre d'aide des instruments : « LIBELLÉ:TOUCHE » sur fond orange ; libellé en trait fin
    (couleur 1, palette 0), touche en gras (couleur 3) par cases de 8 colonnes, palette par lettre
    (A = 1 rouge, B = 2 vert, mot = 3) ; '/' entre deux touches = trait fin. 8 rangées.
    -> (rangées, palettes par colonne, indice de la 1re colonne de touche)."""
    import masques
    lib, _, touche = fr.partition(':')
    cols, pals = [[fond] * 8], [0]

    def glyphe(ch, coul, gras, larg=None):
        out = []
        if ch == ' ':
            return [[fond] * 8 for _ in range(larg or 3)]
        m = masques.masque(ch, 7)
        if m is None:
            raise ValueError('lettre %r absente des masques' % ch)
        w = len(m[0])
        for x in range(w + (1 if gras else 0)):
            c = [fond] * 8
            for y in range(7):
                on = (x < w and m[y][x]) or (gras and x > 0 and m[y][x - 1])
                if on:
                    c[y + 1] = coul
            out.append(c)
        if larg:
            while len(out) < larg:
                out.append([fond] * 8)
        else:
            out.append([fond] * 8)
        return out
    for ch in lib.upper().translate(ACCENTS) + (':' if touche else ''):
        g = glyphe(ch, c_lib, False)
        cols += g
        pals += [0] * len(g)
    cols += [[fond] * 8 for _ in range(pad)]
    pals += [0] * pad
    debut = len(cols)
    for ch in touche.upper().translate(ACCENTS):
        if ch == '/':
            g = glyphe(ch, c_lib, False, 8)
            pal = 0
        else:
            g = glyphe(ch, c_touche, True, 8)
            pal = pal_touche(ch)
        cols += g
        pals += [pal] * len(g)
    cols.append([fond] * 8)
    pals.append(pals[-1])
    return [[c[y] for c in cols] for y in range(8)], pals, debut


def place(zone, lig, x, y):
    Hz, Wz = len(zone), len(zone[0])
    for yy in range(len(lig)):
        for xx in range(len(lig[0])):
            X, Y = x + xx, y + yy
            if 0 <= X < Wz and 0 <= Y < Hz:
                zone[Y][X] = lig[yy][xx]


def position(e, W, Wz, xmin, xmax):
    al = opt(e['opt'], 'a', 'c')
    if al == 'g':
        x = xmin
    elif al == 'd':
        x = xmax - W
    elif al == 'z' or opt(e['opt'], 'larg'):
        x = Wz // 2 - W // 2
    else:
        x = (xmin + xmax) // 2 - W // 2
    if W > Wz and not opt(e['opt'], 'deborde'):
        raise ValueError('ligne %d : %d px > zone %d px' % (e['n'], W, Wz))
    return max(0, min(x, Wz - W)) if W <= Wz else (Wz - W) // 2


def applique_entree(img, e, bg):
    SRC[0] = e['entete']
    if opt(e['opt'], 'copie'):
        # retouche : la zone reprend les pixels décalés de (dx, dy) (ex. cadre réparé après effacement)
        dx, dy = (int(v) for v in opt(e['opt'], 'copie').split(','))
        x0, y0, x1, y1 = e['boite']
        for yy in range(y0, y1):
            for xx in range(x0, x1):
                img[yy][xx] = img[yy + dy][xx + dx]
        return
    deg = opt(e['opt'], 'rot', '0')
    zone = extrait(img, e['boite'], deg)
    zone_n = [[bg if p is None else p for p in row] for row in zone]
    Hz, Wz = len(zone), len(zone[0])
    mots = e['en'].split()
    lettre = int(opt(e['opt'], 'lettre', 1))
    bg = fond_zone(zone, e, bg)
    zone_n = [[bg if p is None else p for p in row] for row in zone]
    if opt(e['opt'], 'police8'):
        # paragraphe en police du jeu (8x8, glyphes FR) : lignes séparées par '/'
        f = int(opt(e['opt'], 'coul', '1').split(',')[0])
        x0z, y0z = [int(v) for v in opt(e['opt'], 'org', '0,0').split(',')]
        for yy in range(Hz):
            for xx in range(Wz):
                if zone[yy][xx] is not None and zone[yy][xx] != bg:
                    zone[yy][xx] = bg
        for k, ligne in enumerate(e['fr'].split('/')):
            gl = glyphes8(ligne)
            W = 8 * len(ligne)
            x = (Wz - W) // 2 if opt(e['opt'], 'a', 'c') == 'c' else x0z
            for i, g in enumerate(gl):
                for r in range(8):
                    for c in range(8):
                        if g[r][c]:
                            X, Y = x + 8 * i + c, y0z + 8 * k + r
                            if 0 <= X < Wz and 0 <= Y < Hz:
                                zone[Y][X] = f
    elif opt(e['opt'], 'pile'):
        # texte vertical : zone tournée (rot=) pour avoir les lettres droites empilées, mot FR
        # recomposé avec les blocs-lettres de l'image d'origine (plaque comprise), puis retourné
        pls = sorted(plaques(zone_n, bg), key=lambda p: p[1])
        W = pls[0][2] - pls[0][0]
        x = pls[0][0]
        gap = (pls[1][1] - pls[0][3]) if len(pls) > 1 else 6
        rows = []
        for i, mot in enumerate(e['fr'].split(' ')):
            if i:
                rows += [[bg] * W for _ in range(gap)]
            # minuscules gardées si apprises telles quelles (pastilles « Gt », « Bs »)
            lettres = ''.join(c if any(k[0] == c for k in PILE if len(k) == 2) else c.upper() for c in mot).translate(ACCENTS)
            rows += [r[:] for r in PILE.get(('haut', lettres[0], W), PILE[('haut', W)])]
            for ch in lettres:
                rows += bloc_pile(ch, W)
            rows += [r[:] for r in PILE.get(('bas', lettres[-1], W), PILE[('bas', W)])]
        # 1 ou 2 rangées de trop : on rogne les bouts de plaque (rangées de bord, sans lettre)
        while len(rows) > Hz and len(rows) - Hz <= 2 and PILE[('haut', W)]:
            rows.pop(0)
        y0 = pls[0][1]
        if opt(e['opt'], 'a') == 'd':                     # ancré en bas (lecture finissant en bas)
            y0 = pls[-1][3] - len(rows)
        y0 = max(0, min(y0, Hz - len(rows)))
        if y0 < 0 or y0 + len(rows) > Hz:
            raise ValueError('ligne %d : %d rangées > zone %d' % (e['n'], len(rows), Hz))
        for p_ in pls:
            for yy in range(p_[1], p_[3]):
                for xx in range(p_[0], p_[2]):
                    if zone[yy][xx] is not None:
                        zone[yy][xx] = bg
        place(zone, rows, x, y0)
    elif opt(e['opt'], 'empile'):
        # lettres tournées une à une (texte vertical vu console tournée) : empile=DEG (rotation de
        # chaque lettre), style=H,b0,b1 (alphabet droit d'où viennent les lettres). Plaque refaite
        # à partir de la 1re plaque d'origine (bord gauche, colonne vide, bord droit).
        deg_l = int(opt(e['opt'], 'empile'))
        st = STYLES[tuple(int(v) for v in opt(e['opt'], 'style').split(','))]
        b0, b1 = st.cle[1], st.cle[2]
        pls = plaques(zone_n, bg)
        pl = pls[0]
        H = pl[3] - pl[1]
        colz = [[zone_n[y][x] for y in range(pl[1], pl[3])] for x in range(pl[0], pl[2])]
        bord = int(opt(e['opt'], 'bord', 4))
        G_, D_ = colz[:bord], colz[-bord:]
        vides = [c for c in colz[bord:-bord] if 1 not in c]
        F = list(Counter(tuple(c) for c in vides).most_common(1)[0][0])
        ints = [y for y, v in enumerate(F) if v == F[H // 2]]
        yc = (ints[0] + ints[-1] + 1) // 2 if ints else H // 2
        mots = []
        inv = bool(opt(e['opt'], 'inverse'))      # lecture de droite à gauche (console tournée dans l'autre sens)
        lmots = e['fr'].split(' ')
        for mot in (lmots[::-1] if inv else lmots):
            cols = [c[:] for c in G_]
            lettres = mot.upper().translate(ACCENTS)
            for k, ch in enumerate(lettres[::-1] if inv else lettres):
                t = st.choix(ch)
                if t is None:
                    raise ValueError('lettre %r absente du style %s' % (ch, st.cle))
                xs = [x for x in range(len(t)) if any(t[x][y] == 1 for y in range(b0, b1))]
                bloc = [[t[x][y] for x in range(max(0, xs[0] - 1), min(len(t), xs[-1] + 2))]
                        for y in range(b0 - 1, b1 + 1)]
                bloc = tourne(bloc, deg_l)
                hh, ww = len(bloc), len(bloc[0])
                yo = yc - hh // 2
                if k:
                    cols.append(F[:])
                for x in range(ww):
                    c = F[:]
                    for y in range(hh):
                        if 0 <= yo + y < H:
                            c[yo + y] = bloc[y][x]
                    cols.append(c)
            cols += [c[:] for c in D_]
            mots.append(cols)
        tout = []
        for i, m in enumerate(mots):
            if i:
                tout += [[bg] * H for _ in range(6)]
            tout += m
        xmin = min(p[0] for p in pls)
        xmax = max(p[2] for p in pls)
        for p_ in pls:
            for yy in range(p_[1], p_[3]):
                for xx in range(p_[0], p_[2]):
                    if zone[yy][xx] is not None:
                        zone[yy][xx] = bg
        W = len(tout)
        place(zone, [[c[y] for c in tout] for y in range(H)], position(e, W, Wz, xmin, xmax), pl[1])
    elif opt(e['opt'], 'commande'):
        # barre d'aide (écrans d'instruments) : barre redessinée, ancrée sur un bord de l'ancienne
        pls = plaques(zone_n, bg)
        xmin = min(p[0] for p in pls)
        xmax = max(p[2] for p in pls)
        ymin = min(p[1] for p in pls)
        for yy in range(Hz):
            for xx in range(Wz):
                if zone[yy][xx] is not None:
                    zone[yy][xx] = bg
        # correspondance zone -> pixel de la ressource (selon l'orientation)
        X0, Y0 = e['boite'][0], e['boite'][1]
        G_ = oriente([[(xx, yy) for xx in range(Wz)] for yy in range(Hz)], deg)
        vers = {G_[iy][ix]: (X0 + ix, Y0 + iy) for iy in range(len(G_)) for ix in range(len(G_[0]))}

        def case(zx):
            px, py = vers[(zx, ymin + 4)]
            return (px // 8, py // 8)
        m = int(opt(e['opt'], 'marge', 0))      # début hors du cadre (barre qui le chevauchait)
        meilleur = None
        for pad in range(8):
            lig, pals, debut = rend_commande(e['fr'], pad)
            W = len(lig[0])
            x = position(e, W, Wz, xmin, xmax)
            x = max(m, min(x, Wz - m - W)) if m else x
            for dxx in sorted(range(-7, 8), key=abs):
                xx = x + dxx
                if xx < 0 or xx + W > Wz:
                    continue
                nk = (W - 1 - debut) // 8
                ok = all(len({case(xx + debut + 8 * k + t) for t in range(8)}) == 1 for k in range(nk))
                ok = ok and (debut == 0 or case(xx + debut - 1) != case(xx + debut))
                if ok:
                    cand = (abs(dxx) + pad, xx, lig, pals)
                    if meilleur is None or cand[0] < meilleur[0]:
                        meilleur = cand
                    break
        if meilleur is None:
            raise ValueError('ligne %d : touches impossibles à aligner sur les cases' % e['n'])
        _, x, lig, pals = meilleur
        place(zone, lig, x, ymin)
        for c, pal in enumerate(pals):
            for yy in range(8):
                PALREQ[vers[(x + c, ymin + yy)]] = pal
    elif opt(e['opt'], 'alpha'):
        cols = rend_alpha(e, bg, Hz)
        for yy in range(Hz):
            for xx in range(Wz):
                if zone[yy][xx] is not None:
                    zone[yy][xx] = bg
        W = len(cols)
        if W > Wz:
            raise ValueError('ligne %d : %d px > zone %d px' % (e['n'], W, Wz))
        place(zone, [[c[y] for c in cols] for y in range(Hz)], position(e, W, Wz, 0, Wz), 0)
    elif opt(e['opt'], 'colle'):
        # montage de colonnes de la zone d'origine : colle=a-b,c-d,_N (N colonnes de fond), centré
        cols = []
        for m in opt(e['opt'], 'colle').split(','):
            if m.startswith('_'):
                cols += [[bg] * Hz for _ in range(int(m[1:]))]
            elif ':' in m:
                # colonnes prises dans une AUTRE ressource (même boîte) : ENTETE:a-b
                src, r_ = m.split(':')
                im2 = ressource.Ressource(ROM[0], int(src, 16)).pixels()
                z2 = [[bg if p is None else p for p in row] for row in extrait(im2, e['boite'], deg)]
                a_, b_ = (int(v) for v in r_.split('-'))
                cols += [[z2[y][x] for y in range(Hz)] for x in range(a_, b_)]
            else:
                a_, b_ = (int(v) for v in m.split('-'))
                cols += [[zone_n[y][x] for y in range(Hz)] for x in range(a_, b_)]
        for yy in range(Hz):
            for xx in range(Wz):
                if zone[yy][xx] is not None:
                    zone[yy][xx] = bg
        x = (Wz - len(cols)) // 2 if opt(e['opt'], 'a', 'c') == 'c' else 0
        place(zone, [[c[y] for c in cols] for y in range(Hz)], x, 0)
    elif opt(e['opt'], 'plaque'):
        # petite plaque arrondie redessinée : plaque=REMPLI,BORD,TEXTE ; texte en police dessinée
        # (masques, trait fin, hauteur h = hauteur de plaque - 4), centrée sur la plaque d'origine
        rempli, bord, texte = [int(v) for v in opt(e['opt'], 'plaque').split(',')]
        pls = plaques(zone_n, bg)
        x0, y0 = min(p[0] for p in pls), min(p[1] for p in pls)
        x1, y1 = max(p[2] for p in pls), max(p[3] for p in pls)
        H = y1 - y0
        h = int(opt(e['opt'], 'h', H - 4))
        lig = rend_masque(e['fr'], h, rempli, texte, rempli, gras=not opt(e['opt'], 'fin'))
        lig = [row[1:-1] for row in lig[1:-1]]          # sans contour
        W = len(lig[0]) + 8
        for yy in range(y0, y1):
            for xx in range(x0, x1):
                if zone[yy][xx] is not None:
                    zone[yy][xx] = bg
        arr = {0: 3, 1: 2, 2: 1}                         # coins arrondis (rangées du haut / du bas)
        pq = []
        for yy in range(H):
            r = min(yy, H - 1 - yy)
            m = arr.get(r, 0)
            row = [bg] * W
            for xx in range(m, W - m):
                bordure = r == 0 or xx in (m, W - 1 - m)
                row[xx] = bord if bordure else rempli
            pq.append(row)
        oy = (H - h) // 2
        for yy, row in enumerate(lig):
            for xx, v in enumerate(row):
                if v == texte:
                    pq[oy + yy][4 + xx] = texte
        x = (x0 + x1) // 2 - W // 2
        place(zone, pq, max(0, min(x, Wz - W)), y0)
    elif opt(e['opt'], 'masque'):
        # police dessinée : efface les pixels non-fond de la zone, écrit le texte
        f, c = [int(v) for v in opt(e['opt'], 'coul', '1,2').split(',')]
        pls = plaques(zone_n, bg)
        ys = [p[1] for p in pls]
        ye = [p[3] for p in pls]
        h = (max(ye) - min(ys)) - (0 if opt(e['opt'], 'sanscontour') else 2)
        h = int(opt(e['opt'], 'h', h))
        lig = rend_masque(e['fr'], h, bg, f, c, gras=not opt(e['opt'], 'fin'),
                          chasse=int(opt(e['opt'], 'chasse', 0)))
        cadre = opt(e['opt'], 'cadre')
        if cadre:
            C = int(cadre)
            lig = [[C if v == bg else v for v in row] for row in lig]
            lig = [[C] * (len(lig[0]) + 2)] + [[C] + row + [C] for row in lig] + [[C] * (len(lig[0]) + 2)]
        xmin = min(p[0] for p in pls)
        xmax = max(p[2] for p in pls)
        if opt(e['opt'], 'efface'):             # toute la zone (lettres fines non vues comme plaques)
            pls = [[0, 0, Wz, Hz]]
        for pl in pls:
            for yy in range(pl[1], pl[3]):
                for xx in range(pl[0], pl[2]):
                    if zone[yy][xx] is not None:
                        zone[yy][xx] = bg
        x = position(e, len(lig[0]), Wz, xmin, xmax)
        dy = 0 if cadre else (0 if opt(e['opt'], 'sanscontour') else 1)
        y = min(ys) - (1 if opt(e['opt'], 'sanscontour') else 0)
        if cadre:
            y = (min(ys) + max(ye)) // 2 - len(lig) // 2
        place(zone, lig, x, y)
    else:
        pls = plaques(zone_n, bg)
        cle = None
        if len(pls) == len(mots):
            for pl, mot in zip(pls, mots):
                d = decoupe_mot(zone_n, pl, mot, lettre)
                if d:
                    cle = d[0]
                    break
        if cle is None:
            raise ValueError('style introuvable (ligne %d)' % e['n'])
        if opt(e['opt'], 'barre'):
            # texte dans une barre : lettres remplacées en place, barre conservée
            pl = pls[0]
            _, gauche, tr, droite = decoupe_mot(zone_n, pl, mots[0], lettre)
            st = STYLES[cle[:3]]
            xa = pl[0] + len(gauche)
            xb = pl[2] - len(droite)
            vide = vide_de(st)
            for xx in range(xa, xb):
                for yy in range(cle[0]):
                    zone[pl[1] + yy][xx] = vide[yy]
            cols = []
            for k, mot in enumerate(e['fr'].split(' ')):
                if k:
                    cols += [vide[:] for _ in range(4)]
                HR[0] = cle[3]
                for ch in mot.upper().translate(ACCENTS):
                    t = st.choix(ch, HR[0]) or secours(st, ch, bg)
                    cols += [c[:] for c in t]
            cols.append(vide[:])
            W = len(cols)
            if W > (pl[2] - pl[0]) - 8:
                raise ValueError('ligne %d : texte trop long pour la barre' % e['n'])
            x = (pl[0] + pl[2]) // 2 - W // 2
            for xx, col in enumerate(cols):
                for yy in range(cle[0]):
                    zone[pl[1] + yy][x + xx] = col[yy]
        else:
            hauts = [p for p in pls if p[3] - p[1] >= cle[0] - 1]
            y_haut = min(p[1] for p in hauts) if hauts else pls[0][1]
            # mots identiques (ponctuation sur plaque propre...) : plaque d'origine recopiée
            copies = {}
            for pl, mot in zip(pls, mots):
                if mot in e['fr'].split(' '):
                    cols = [[zone_n[y][x] for y in range(pl[1], pl[3])] for x in range(pl[0], pl[2])]
                    copies[mot] = (cols, pl[1] - y_haut)
                if mot[-1] in '?!' and len(mot) > 1:
                    d = decoupe_mot(zone_n, pl, mot, lettre)
                    if d:
                        xq = pl[0] + len(d[1]) + sum(len(t) for t in d[2][:-1])
                        cols = [[zone_n[y][x] for y in range(pl[1], pl[3])] for x in range(xq, pl[2])]
                        copies.setdefault('*' + mot[-1], (cols, pl[1] - y_haut))
            lig, haut = rend_ligne(e['fr'], cle, bg, copies=copies)
            y_haut -= haut
            W = len(lig[0])
            xmin = min(p[0] for p in pls)
            xmax = max(p[2] for p in pls)
            x = position(e, W, Wz, xmin, xmax)
            for pl in pls:
                for yy in range(pl[1], pl[3]):
                    for xx in range(pl[0], pl[2]):
                        if zone[yy][xx] is not None:
                            zone[yy][xx] = bg
            place(zone, lig, x, y_haut)
    zone = oriente(zone, deg)
    x0, y0, x1, y1 = e['boite']
    for yy in range(y1 - y0):
        for xx in range(x1 - x0):
            img[y0 + yy][x0 + xx] = zone[yy][xx]


def tuile_de(img, cx, cy):
    px = []
    for r in range(8):
        px.append(tuple(img[cy * 8 + r][cx * 8 + c] for c in range(8)))
    return tuple(px)


def encode(px):
    b = bytearray()
    for row in px:
        w = 0
        for c in range(8):
            w |= (row[c] or 0) << (14 - 2 * c)
        b += bytes([w & 0xFF, w >> 8])
    return bytes(b)


def retaille(res, img, bg, rangees, colonnes, carte0):
    """-> (tuiles [bytes], carte [mots]) ; dédoublonnage avec miroirs.
    carte0 = carte d'origine remise aux nouvelles dimensions (attributs de palette)."""
    tuiles = []
    index = {}
    carte = list(carte0)
    attrs = [w & 0x3E00 for w in carte0 if w != 0xFFFF]
    attr_def = Counter(attrs).most_common(1)[0][0] if attrs else 0
    for cx in range(colonnes):
        for cy in range(rangees):
            k = cx * rangees + cy
            px = tuile_de(img, cx, cy)
            if all(p is None for row in px for p in row):
                carte[k] = 0xFFFF
                continue
            px = tuple(tuple(bg if p is None else p for p in row) for row in px)
            att = carte0[k] & 0x3E00 if carte0[k] != 0xFFFF else attr_def
            for fl, v in ((0, px), (0x8000, tuple(r[::-1] for r in px)),
                          (0x4000, px[::-1]), (0xC000, tuple(r[::-1] for r in px[::-1]))):
                if v in index:
                    carte[k] = index[v] | att | fl
                    break
            else:
                index[px] = len(tuiles)
                tuiles.append(encode(px))
                carte[k] = index[px] | att
    return tuiles, carte


def pointeurs(rom, h):
    """Adresses (fichier) des pointeurs u32 vers l'en-tête h (table 0x109000-0x10A000)."""
    import struct
    v = struct.pack('<I', 0x200000 + h)
    out = []
    i = rom.find(v, 0x100000, 0x110000)
    while i >= 0:
        out.append(i)
        i = rom.find(v, i + 1, 0x110000)
    return out


def objets(rom, q, C, R):
    """Enregistrements de script affichant la ressource dont le pointeur est en q, avec largeur
    C et hauteur R écrites en dur (motif constaté dans le bytecode des écrans, 0x91000-0x9B000)."""
    import re
    import struct
    i = (q - 0x1092A8) // 4
    motif = re.escape(struct.pack('<H', i) + bytes(8)) + b'.\x00.\x00' + re.escape(struct.pack('<HH', C, R))
    return [m.start() for m in re.finditer(motif, bytes(rom[:0x200000]), re.S)]


def construit(rom, entrees, alloue):
    """Applique la table ; `alloue(octets)` -> adresse fichier (puce 2, ≡ 8 mod 16).
    Renvoie {entete: (ancien nb, nouveau nb, colonnes)}."""
    import struct
    import etiquettes
    ROM[0] = bytes(rom)
    apprend(rom, entrees)
    apprend_alpha(rom, entrees)
    apprend_pile(rom, entrees)
    par = defaultdict(list)
    for e in entrees:
        if e['fr']:
            par[e['entete']].append(e)
    bilan = {}
    for h, es in par.items():
        res = ressource.Ressource(rom, h)
        img = res.pixels()
        bg = etiquettes.fond(img)
        SRC[0] = h
        larg = None
        dx = 0
        ok = []
        for e in es:
            try:
                if not (opt(e['opt'], 'masque') or opt(e['opt'], 'police8') or opt(e['opt'], 'plaque')
                        or opt(e['opt'], 'colle') or opt(e['opt'], 'alpha') or opt(e['opt'], 'commande')
                        or opt(e['opt'], 'copie') or opt(e['opt'], 'empile') or opt(e['opt'], 'pile')):
                    style_de(img, e, bg)
                ok.append(e)
            except Exception as ex:
                ERREURS.append('ligne %d (%06X %s) : %s' % (e['n'], h, e['en'], ex))
        es = ok
        if not es:
            continue
        for e in es:
            if opt(e['opt'], 'larg'):
                v = opt(e['opt'], 'larg')
                if v == 'auto':
                    if opt(e['opt'], 'alpha'):
                        w = len(rend_alpha(e, bg, 1)) + 2
                    else:
                        cle = style_de(img, e, bg)
                        w = len(rend_ligne(e['fr'], cle, bg)[0][0])
                    larg = max(res.colonnes, (w + 7) // 8)
                else:
                    larg = int(v)
                dx = int(opt(e['opt'], 'dx', 0))
        R, C = res.rangees, res.colonnes
        carte0 = list(res.carte)
        if larg and larg != C:
            vide = [None] * (larg * 8)
            img2 = []
            for row in img:
                r2 = list(vide)
                for x, p in enumerate(row):
                    if 0 <= x + 8 * dx < larg * 8:
                        r2[x + 8 * dx] = p
                img2.append(r2)
            # cases nouvelles : fond de l'image (étiquette en bandeau)
            for row in img2:
                for x in range(len(row)):
                    if row[x] is None:
                        row[x] = bg
            img = img2
            c2 = []
            for cx in range(larg):
                for cy in range(R):
                    ox = cx - dx
                    c2.append(res.carte[ox * R + cy] if 0 <= ox < C else res.carte[0])
            carte0 = c2
            # boîtes couvrant toute l'ancienne largeur -> toute la nouvelle
            for e in es:
                x0, y0, x1, y1 = e['boite']
                if x0 == 0 and x1 == res.colonnes * 8:
                    e['boite'] = (0, y0, larg * 8, y1)
                else:
                    e['boite'] = (x0 + 8 * dx, y0, x1 + 8 * dx, y1)
            C = larg
        for e in list(es):
            try:
                applique_entree(img, e, bg)
            except Exception as ex:
                ERREURS.append('ligne %d (%06X %s) : %s' % (e['n'], h, e['en'], ex))
        # palettes demandées (barres d'aide) : attribut de la case remplacé
        if PALREQ:
            attrs = [w & 0x3E00 for w in carte0 if w != 0xFFFF]
            att0 = Counter(attrs).most_common(1)[0][0] if attrs else 0
            for (px, py), pal in PALREQ.items():
                k = (px // 8) * R + py // 8
                w = carte0[k] if carte0[k] != 0xFFFF else att0
                carte0[k] = (w & ~0x1E00) | (pal << 9)
            PALREQ.clear()
        tuiles, carte = retaille(res, img, bg, R, C, carte0)
        data = b''.join(tuiles)
        f = alloue(len(data))
        cpu = f + 0x600000
        assert (cpu - 0x347558) % 16 == 0
        idx = (cpu - 0x347558) // 16
        rom[f:f + len(data)] = data
        hdr = bytearray(rom[h:h + 18])
        struct.pack_into('<H', hdr, 2, C)
        struct.pack_into('<H', hdr, 4, len(tuiles))
        struct.pack_into('<H', hdr, 14, idx >> 16)
        struct.pack_into('<H', hdr, 16, idx & 0xFFFF)
        carte_b = struct.pack('<%dH' % len(carte), *carte)
        if C == res.colonnes:
            rom[h:h + 18] = hdr
            rom[h + 18:h + 18 + len(carte_b)] = carte_b
        else:
            # en-tête + carte relogés sur la puce 2, pointeurs de la table réécrits
            g = alloue(18 + len(carte_b), align=2)
            rom[g:g + 18] = hdr
            rom[g + 18:g + 18 + len(carte_b)] = carte_b
            ps = pointeurs(rom, h)
            assert ps, 'aucun pointeur vers %X' % h
            for q in ps:
                struct.pack_into('<I', rom, q, 0x600000 + g)
            # objets de script qui fixent eux-mêmes la largeur (ex. intro « IS », « WONDERFUL ») :
            # enregistrement  id(u16) 0*8 x(u16, cases) y(u16) colonnes(u16) rangées(u16)
            # -> colonnes mises à jour et x recentré
            for o in objets(rom, ps[0], res.colonnes, R):
                x = struct.unpack_from('<H', rom, o + 10)[0]
                c0 = res.colonnes
                if x in ((20 - c0) // 2, (21 - c0) // 2):       # centré : on recentre
                    x = max(0, x - (C - c0 + 1) // 2)
                x = max(0, min(x, 20 - C))                      # sinon même x, sans sortir de l'écran
                struct.pack_into('<H', rom, o + 10, x)
                struct.pack_into('<H', rom, o + 14, C)
        bilan[h] = (res.nb, len(tuiles), C)
    return bilan
