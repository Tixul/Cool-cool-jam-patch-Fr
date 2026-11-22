"""Recense les textes du script : commande `0D tache <texte> 00 FF` (voir FORMAT.md).

Règles : FD suivi de 1, 2 ou d'une adresse RAM ; échappements 00 xx limités à 00/FE/FD/FF ;
un candidat contenu dans un autre (« ですか » = 0D 06) partage la même fin -> on garde le plus tôt.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from table import T  # noqa: E402

TACHES = set(range(1, 0x0D))


def lire(a, i):
    j = i
    n = 0
    while j - i < 800:
        b = a[j]
        if b == 0:
            c = a[j + 1]
            if c == 0xFF:
                return j + 2, n
            if c == 0xFD:
                w = a[j + 2] | a[j + 3] << 8
                if not (w in (1, 2) or 0x4000 <= w < 0x8000):
                    return None
                j += 4
                continue
            if c not in (0, 0xFE):
                return None
            j += 2
            n += 1
            continue
        n += 1
        j += 1
    return None


def textes(a, lo=0x80000, hi=0x1F0000):
    best = {}
    for i in range(lo, hi):
        if a[i] == 0x0D and a[i + 1] in TACHES:
            r = lire(a, i + 2)
            if r and r[1] >= 1:
                e = r[0]
                if e not in best or i < best[e]:
                    best[e] = i
    return sorted((s, e) for e, s in best.items())


def rendu(a, s, e):
    """Octets du texte [s, e) (sans 0D tache) -> chaîne lisible.
    ' ' = 00 00, '/' = 00 FE, {W1} {W2} = attente, {V5026} = variable RAM, fin 00 FF omise."""
    out = []
    j = s
    while j < e:
        b = a[j]
        if b == 0:
            c = a[j + 1]
            if c == 0:
                out.append(' ')
            elif c == 0xFE:
                out.append('/')
            elif c == 0xFF:
                break
            elif c == 0xFD:
                w = a[j + 2] | a[j + 3] << 8
                out.append('{W%d}' % w if w < 3 else '{V%04X}' % w)
                j += 2
            j += 2
            continue
        out.append(T[b])
        j += 1
    return ''.join(out)


if __name__ == '__main__':
    a = open(sys.argv[1], 'rb').read()
    r = textes(a)
    n = 0
    for s, e in r:
        t = rendu(a, s + 2, e)
        n += len(t)
        print('%06X %02X %s' % (s, a[s + 1], t))
    print(len(r), 'textes', n, 'car.', file=sys.stderr)
