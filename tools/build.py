"""Construit la ROM française (ou d'une autre langue) de Cool Cool Jam et le patch IPS.

    python tools/build.py --rom "Cool Cool Jam (Japan).ngc" [--lang fr] [--ips]

Lit lang/<code>/ : noms.tsv (noms des locuteurs), lot_*_<code>.tsv (dialogues : ADR<TAB>texte, mis en
forme par forme.py), hors_*.tsv (textes hors dialogue), graphismes.tsv (étiquettes graphiques),
titres_phrase.tsv (titres des morceaux de l'écran PHRASE). ADR = position du `0D` dans la ROM japonaise
(voir tools/lots.py). Chaque texte traduit est écrit sur la puce 2 (fichier 0x200000 = CPU 0x800000) :
`0D tache BOITE1 00 FF [0D tache BOITE2 00 FF ...] 26 <retour>` ; l'original devient `26 <bloc>`.
Codes : ' ' espace, '/' retour à la ligne, {W1}/{W2} attente bouton, {Vxxxx} variable RAM,
{XX} octet brut. Sortie : out/<code>.ngc (+ out/<code>.ips avec --ips, revérifié).
"""
import glob
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from table import T  # noqa: E402
import police  # noqa: E402
import forme   # noqa: E402
import textes  # noqa: E402

INV = {}
for k, v in T.items():
    if k and v not in INV:
        INV[v] = k
INV.update({'.': 0xCF, '?': 0xFD, '!': 0x7C, '"': 0xFF, ':': 0xF9, '…': 0xF8, '-': 0x3E})
INV.update(police.ACCENTS)

PUCE2 = 0x200000
TEXTES = 0x200100   # 0x200000-0x2000FF : code ajouté (police.applique)
CPU2 = 0x800000
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRC_JP = 0x4FDA5D8A          # Cool Cool Jam (Japan).ngc, 2 097 152 octets
LANGUE = ['fr']


def dossier():
    return os.path.join(ICI, 'lang', LANGUE[0])


def code(txt, saute=True):
    out = bytearray()
    i = 0
    while i < len(txt):
        ch = txt[i]
        if ch == '{':
            j = txt.index('}', i)
            t = txt[i + 1:j]
            if t[0] == 'W':
                out += bytes([0, 0xFD, int(t[1:]), 0])
            elif t[0] == 'V':
                w = int(t[1:], 16)
                out += bytes([0, 0xFD, w & 0xFF, w >> 8])
            else:
                out.append(int(t, 16))
            i = j + 1
            continue
        if ch == ' ':
            # espace sans tuile (00 FC) sauf avant le premier caractère
            out += b'\0\xfc' if (saute and any(out)) else b'\0\0'
        elif ch == '/':
            out += b'\0\xfe'
        else:
            if ch not in INV:
                raise ValueError('caractère inconnu %r dans %r' % (ch, txt))
            out.append(INV[ch])
        i += 1
    return bytes(out)


def saut(adr):
    return bytes([0x26, (adr >> 16) & 0xFF, adr >> 24, adr & 0xFF, (adr >> 8) & 0xFF])


def lit_tsv(f):
    for n, l in enumerate(open(f, encoding='utf8'), 1):
        l = l.rstrip('\n')
        if not l.strip() or l.startswith('#'):
            continue
        yield n, l.split('\t')


def cle_nom(nom):
    """Clé d'un nom de locuteur : tel quel pour une variable ({V551F}), sinon CRC32 du nom japonais."""
    import zlib
    import re
    return nom if re.fullmatch(r'\{V[0-9A-F]+\}', nom) else '%08X' % zlib.crc32(nom.encode('utf8'))


def noms():
    return {c[0]: c[1] for n, c in lit_tsv(os.path.join(dossier(), 'noms.tsv'))}


def traductions(jp):
    """-> {adr: [(texte_boite, saute), ...]} ; lève ValueError avec le fichier et la ligne."""
    N = noms()
    pos = dict(textes.textes(jp))
    tr = {}
    for f in sorted(glob.glob(os.path.join(dossier(), 'lot_*_%s.tsv' % LANGUE[0]))):
        for n, c in lit_tsv(f):
            try:
                s = int(c[0], 16)
                nom, corps, fin = forme.decoupe_jp(textes.rendu(jp, s + 2, pos[s]))
                b = forme.boites(N[cle_nom(nom)] if nom is not None else None, c[1], fin)
                for x in b:
                    code(x)
                tr[s] = [(x, True) for x in b]
            except Exception as e:
                raise ValueError('%s:%d : %s' % (os.path.basename(f), n, e))
    for f in sorted(glob.glob(os.path.join(dossier(), 'brut_*.tsv'))):
        for n, c in lit_tsv(f):
            try:
                s = int(c[0], 16)
                assert s in pos, 'adresse inconnue'
                sa = not (len(c) > 2 and c[2] == 'nosaute')
                b = c[1].split('|')
                for x in b:
                    code(x, sa)
                tr[s] = [(x, sa) for x in b]
            except Exception as e:
                raise ValueError('%s:%d : %s' % (os.path.basename(f), n, e))
    for f in sorted(glob.glob(os.path.join(dossier(), 'hors_*.tsv'))):
        for n, c in lit_tsv(f):
            try:
                s = int(c[0], 16)
                assert s in pos, 'adresse inconnue'
                opt = c[2] if len(c) > 2 else ''
                tr[s] = [(hors(textes.rendu(jp, s + 2, pos[s]), c[1], opt), False)]
                code(tr[s][0][0], False)
                if 'place' in opt:
                    tr[s] = ('PLACE', sur_place(jp, s, pos[s], c[1], lim_opt(opt)))
                import re as _re
                mp = _re.search(r'ptr=([0-9A-Fa-f]+)', opt)
                if mp:
                    # chaîne désignée par un pointeur u32 (vers s-1) : bloc neuf [FF 0D t texte 00 FF]
                    # sur la puce 2 et pointeur réécrit (aucune contrainte de longueur)
                    tr[s] = ('PTR', int(mp.group(1), 16), tr[s][0][0])
            except Exception as e:
                raise ValueError('%s:%d : %s' % (os.path.basename(f), n, e))
    return tr


def hors(jp_txt, fr, opt):
    """Texte hors dialogue : même nombre de lignes au plus ; chaque ligne <= largeur de la ligne
    japonaise LA PLUS LARGE du texte (ou L=n dans la colonne 3) et complétée par des espaces RÉELS jusqu'à cette largeur
    (efface l'ancien texte). Codes {W}/{V} écrits explicitement dans le français."""
    import re
    jl = jp_txt.split('/')
    fl = fr.split('/')
    if len(fl) > len(jl) and 'lignes+' not in opt:
        raise ValueError('plus de lignes que le japonais (%d > %d)' % (len(fl), len(jl)))
    m = re.search(r'L=(\d+)', opt)
    out = []
    for i, l in enumerate(fl):
        jw = forme.largeur(re.sub(r'\{W\d\}', '', jl[i])) if i < len(jl) else 0
        jmax = max(forme.largeur(re.sub(r'\{W\d\}', '', x)) for x in jl)
        lim = int(m.group(1)) if m else jmax
        w = forme.largeur(re.sub(r'\{W\d\}', '', l))
        if w > lim:
            raise ValueError('ligne %d trop longue (%d > %d) : %r' % (i + 1, w, lim, l))
        fin = re.search(r'\{W\d\}$', l)
        corps = l[:fin.start()] if fin else l
        pad = ' ' * max(0, jw - w) if jl[i:i + 1] and jl[i].rstrip() != jl[i] or 'pad' in opt else ''
        out.append(corps + pad + (fin.group(0) if fin else ''))
    return '/'.join(out)


def lim_opt(opt):
    import re
    m = re.search(r'L=(\d+)', opt)
    return int(m.group(1)) if m else None


def sur_place(jp, s, e, txt, lim=None):
    """Texte réécrit SUR PLACE, même longueur exacte en octets (listes que le code parcourt en
    comptant les `00 FF`). Chaque ligne est complétée par des espaces réels (00 00 : 2 octets,
    1 colonne) et le glyphe vide d'un octet police.VIDE, d'abord jusqu'à la largeur de la ligne
    japonaise, puis si des octets restent jusqu'à la largeur maximale `lim` du texte."""
    import re
    jl = textes.rendu(jp, s + 2, e).split('/')
    fl = [x.rstrip(' ') for x in txt.split('/')]
    if lim is None:
        lim = max(forme.largeur(x) for x in jl)
    corps = [code(x, False) for x in fl]
    n = e - (s + 2) - 2
    R = n - sum(len(b) for b in corps) - 2 * (len(fl) - 1)
    deficit = [max(0, forme.largeur(jl[i]) - forme.largeur(fl[i])) if i < len(jl) else 0
               for i in range(len(fl))]
    marge = [max(0, lim - forme.largeur(fl[i])) - deficit[i] for i in range(len(fl))]
    if R < 0:
        raise ValueError('sur place : %d octet(s) de trop (%r)' % (-R, txt))
    # K colonnes effacées (jusqu'à la largeur japonaise) : glyphe vide (1 octet) ou espace (2) ;
    # octets restants : bourrage invisible 00 FB (2 octets, 0 colonne).
    K = min(sum(deficit), R)
    E = R - K
    a = min(E, K)                  # espaces réels
    E -= a
    if E % 2:
        if a > 0:
            a -= 1                 # un espace redevient glyphe vide : E devient pair
            E += 1
        elif sum(marge) > 0:
            K += 1                 # une colonne de plus (dans la marge), glyphe vide
            E -= 1
        else:
            raise ValueError('sur place : parité impossible (%r)' % txt)
    fb = E // 2                    # bourrages invisibles
    cols = []
    reste = K
    for d in deficit:
        c = min(d, reste)
        cols.append(c)
        reste -= c
    for i, m in enumerate(marge):
        c = min(m, reste)
        cols[i] += c
        reste -= c
    out = []
    for i, b in enumerate(corps):
        pad = bytearray()
        for _ in range(cols[i]):
            if a > 0:
                pad += bytes([0, 0])
                a -= 1
            else:
                pad.append(police.VIDE)
        if i == len(corps) - 1:
            pad += bytes([0, 0xFB]) * fb
        out.append(bytes(b) + bytes(pad))
    r = b'\0\xfe'.join(out) + b'\0\xff'
    assert len(r) == n + 2, (len(r), n + 2)
    return r


def construit(jp, tr):
    rom = bytearray(jp) + bytearray(b'\xff' * (0x400000 - len(jp)))
    police.applique(rom)
    import clavier
    clavier.applique(rom)
    import tuning
    tuning.applique(rom)
    import cases          # choix des personnages : noms latins dans les cases (katakana d'origine)
    cases.applique(rom)
    pos = dict(textes.textes(jp))
    p = TEXTES
    for s, boites in sorted(tr.items()):
        e = pos[s]
        if boites[0] == 'PLACE':
            rom[s + 2:e] = boites[1]
            continue
        if boites[0] == 'PTR':
            import struct
            t = boites[1]
            assert struct.unpack_from('<I', jp, t)[0] == 0x200000 + s - 1, hex(t)
            bloc = bytes([0xFF, 0x0D, jp[s + 1]]) + code(boites[2], False) + bytes([0, 0xFF])
            rom[p:p + len(bloc)] = bloc
            rom[t:t + 4] = struct.pack('<I', CPU2 + p - PUCE2)
            p += len(bloc)
            continue
        bloc = b''.join(bytes([0x0D, jp[s + 1]]) + code(x, sa) + b'\0\xff' for x, sa in boites)
        bloc += saut(0x200000 + e)
        rom[p:p + len(bloc)] = bloc
        rom[s:s + 5] = saut(CPU2 + p - PUCE2)
        p += len(bloc)
    # étiquettes graphiques (lang/<code>/graphismes.tsv) : tuiles et ressources relogées après les textes
    import graphismes
    tsv = os.path.join(dossier(), 'graphismes.tsv')
    if os.path.exists(tsv):
        pos = [p]

        def alloue(n, align=16):
            q = pos[0]
            if align == 16:
                while (q + 0x600000 - 0x347558) % 16:
                    q += 1
            else:
                q += q & 1
            pos[0] = q + n
            return q
        graphismes.construit(rom, graphismes.lit_table(tsv), alloue)
        p = pos[0]
        for k, v in graphismes.MANQUES.items():
            print('  lettre de secours', k, v)
        if graphismes.ERREURS:
            raise SystemExit('Étiquettes graphiques en erreur :\n  ' + '\n  '.join(graphismes.ERREURS))
    # titres des morceaux de l'écran PHRASE (bandeau tourné) : table 0x10B40, 25 x (ligne 1, ligne 2),
    # pointeurs 32 bits vers « longueur + codes de tuiles » (1 octet par tuile, espace = 0)
    for i, (l1, l2) in enumerate(titres_phrase()):
        if not l1:
            continue
        ptrs = []
        for ligne in (l1, l2):
            if not ligne:
                ptrs.append(0)
                continue
            assert len(ligne) <= 14, ligne
            b = bytes([len(ligne)]) + bytes(0 if c == ' ' else INV[c] for c in ligne)
            rom[p:p + len(b)] = b
            ptrs.append(CPU2 + p - PUCE2)
            p += len(b)
        struct.pack_into('<II', rom, 0x10B40 + 8 * i, *ptrs)
    assert p < 0x3F0000
    return rom, p - PUCE2


def titres_phrase():
    """lang/<code>/titres_phrase.tsv : N° (0-24) <TAB> ligne 1 <TAB> ligne 2 (facultative), 14 car. max."""
    t = [('', '')] * 25
    for n, c in lit_tsv(os.path.join(dossier(), 'titres_phrase.tsv')):
        t[int(c[0])] = (c[1], c[2] if len(c) > 2 else '')
    return t


def main():
    import argparse
    import zlib
    ap = argparse.ArgumentParser(description='Cool Cool Jam : ROM traduite + patch IPS')
    ap.add_argument('--rom', required=True, help='Cool Cool Jam (Japan).ngc (CRC32 4FDA5D8A)')
    ap.add_argument('--lang', default='fr', help='dossier lang/<code> (défaut : fr)')
    ap.add_argument('--ips', action='store_true', help='fabriquer aussi out/<code>.ips (revérifié)')
    a = ap.parse_args()
    LANGUE[0] = a.lang
    jp = open(a.rom, 'rb').read()
    if len(jp) != 0x200000 or zlib.crc32(jp) != CRC_JP:
        sys.exit('ROM inattendue (taille %d, CRC32 %08X) : il faut « Cool Cool Jam (Japan).ngc », '
                 '2 097 152 octets, CRC32 %08X, non modifiée.' % (len(jp), zlib.crc32(jp), CRC_JP))
    tr = traductions(jp)
    rom, n = construit(jp, tr)
    os.makedirs(os.path.join(ICI, 'out'), exist_ok=True)
    sortie = os.path.join(ICI, 'out', '%s.ngc' % a.lang)
    open(sortie, 'wb').write(rom)
    print(sortie, len(tr), 'textes,', hex(n), 'octets sur la puce 2')
    if a.ips:
        import ips
        p = ips.fabrique(jp, bytes(rom))
        assert ips.applique(jp, p) == bytes(rom), 'patch IPS incohérent'
        f = os.path.join(ICI, 'out', '%s.ips' % a.lang)
        open(f, 'wb').write(p)
        print(f, len(p), 'octets, vérifié')


if __name__ == '__main__':
    main()
