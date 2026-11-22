"""Mise en forme des dialogues français (boîte : nom + 3 lignes de 16 colonnes, 47 tuiles).

Le traducteur écrit le corps de la réplique en phrases naturelles :
  '/' = retour à la ligne voulu, '|' = nouvelle boîte voulue, {V551F}… = variables gardées.
La mise en forme coupe à 16 colonnes, ouvre de nouvelles boîtes au besoin (nom répété,
attente {W2} entre deux boîtes) et remet le code d'attente final du japonais.
Tuiles : chaque caractère non-espace = 1 tuile ; variable de nom = 8 ; espaces gratuits.
"""
import re

LARG = 16
LIGNES = 3
TUILES = 47
VAR_L = 8          # largeur comptée pour une variable (nom saisi, 8 max)

TOK = re.compile(r'\{[^}]*\}|\S+|\s+')


def largeur(s):
    n = 0
    for t in re.findall(r'\{[^}]*\}|.', s):
        if t.startswith('{V'):
            n += VAR_L
        elif t.startswith('{'):
            n += 0
        else:
            n += 1
    return n


def tuiles(s):
    n = 0
    for t in re.findall(r'\{[^}]*\}|.', s):
        if t.startswith('{V'):
            n += VAR_L
        elif t.startswith('{') or t in ' /':
            continue
        else:
            n += 1
    return n


def coupe(par):
    """Paragraphe -> lignes <= LARG (coupure aux espaces)."""
    mots = par.split(' ')
    lignes = []
    cur = ''
    for m in mots:
        if not m:
            continue
        essai = (cur + ' ' + m) if cur else m
        if largeur(essai) <= LARG:
            cur = essai
        else:
            if cur:
                lignes.append(cur)
            if largeur(m) > LARG:
                raise ValueError('mot trop long : %r' % m)
            cur = m
    if cur:
        lignes.append(cur)
    return lignes


def boites(nom, corps, fin):
    """Renvoie la liste des textes (une boîte chacun) prêts pour build.code."""
    tete = '( %s )/' % nom if nom is not None else ''
    t_tete = tuiles(tete)
    if nom is not None and largeur('( %s )' % nom) > 17:
        raise ValueError('nom trop long : %r' % nom)
    res = []
    for bloc in corps.split('|'):
        lignes = []
        for par in bloc.strip('\n').split('/'):
            if '  ' in par or par.startswith(' '):
                # ligne de mise en page (choix Oui/Non alignés...) : gardée telle quelle
                if largeur(par) > LARG + 1:
                    raise ValueError('ligne alignée trop longue : %r' % par)
                lignes.append(par.rstrip())
            else:
                lignes += coupe(par.strip()) or ['']
        # répartir en boîtes
        cur = []
        for l in lignes:
            if cur and (len(cur) >= LIGNES or t_tete + tuiles('/'.join(cur + [l])) > TUILES):
                res.append(cur)
                cur = []
            cur.append(l)
        if cur:
            res.append(cur)
    out = []
    for i, b in enumerate(res):
        if t_tete + tuiles('/'.join(b)) > TUILES:
            raise ValueError('boîte trop pleine : %r' % b)
        w = fin if i == len(res) - 1 else '{W2}'
        out.append(tete + '/'.join(b) + w)
    return out


def decoupe_jp(t):
    """'( nom )/corps{W1}' -> (nom, corps, fin)."""
    m = re.match(r'\( (.*?) \)/(.*)$', t)
    nom, corps = (m.group(1), m.group(2)) if m else (None, t)
    f = re.search(r'(\{W\d\})$', corps)
    fin = f.group(1) if f else ''
    if f:
        corps = corps[:f.start()]
    return nom, corps, fin
