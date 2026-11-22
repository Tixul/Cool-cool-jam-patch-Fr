"""Choix des personnages (Session, TYPE ORDI) : cases 3x3 tuiles avec le nom en katakana.

Tuiles brutes 2 bpp en 0x1E9E58 + 144*k (k = 0..9, ordre ci-dessous), mesuré le 22/11 en relevant
la VRAM de l'écran « CHOIX DES PERSONNAGES ». Case 24x24 : cadre 3 px, intérieur jaune (couleur 1)
x/y 3..20, katakana en couleur 3. On vide l'intérieur et on écrit le nom latin officiel en
petite police 3x7 (couleur 3), sur une ligne ou deux comme l'original.
"""
BASE = 0x1E9E58
NOMS = [('ROUD',), ('T.', 'BONE'), ('RIME',), ('CHIF', 'FON'), ('LIS',), ('RAGO',),
        ('FAT', '-U'), ('RAN', 'KE'), ('KAM', 'IO'), ('IVA', 'MY')]

P = {  # 3x7
    'A': ['.#.', '#.#', '#.#', '###', '#.#', '#.#', '#.#'],
    'B': ['##.', '#.#', '#.#', '##.', '#.#', '#.#', '##.'],
    'C': ['.##', '#..', '#..', '#..', '#..', '#..', '.##'],
    'D': ['##.', '#.#', '#.#', '#.#', '#.#', '#.#', '##.'],
    'E': ['###', '#..', '#..', '##.', '#..', '#..', '###'],
    'F': ['###', '#..', '#..', '##.', '#..', '#..', '#..'],
    'H': ['#.#', '#.#', '#.#', '###', '#.#', '#.#', '#.#'],
    'I': ['###', '.#.', '.#.', '.#.', '.#.', '.#.', '###'],
    'K': ['#.#', '#.#', '##.', '#..', '##.', '#.#', '#.#'],
    'L': ['#..', '#..', '#..', '#..', '#..', '#..', '###'],
    'M': ['#.#', '###', '###', '#.#', '#.#', '#.#', '#.#'],
    'N': ['##.', '#.#', '#.#', '#.#', '#.#', '#.#', '#.#'],
    'O': ['.#.', '#.#', '#.#', '#.#', '#.#', '#.#', '.#.'],
    'R': ['##.', '#.#', '#.#', '##.', '#.#', '#.#', '#.#'],
    'S': ['.##', '#..', '#..', '.#.', '..#', '..#', '##.'],
    'T': ['###', '.#.', '.#.', '.#.', '.#.', '.#.', '.#.'],
    'U': ['#.#', '#.#', '#.#', '#.#', '#.#', '#.#', '###'],
    'V': ['#.#', '#.#', '#.#', '#.#', '#.#', '.#.', '.#.'],
    'Y': ['#.#', '#.#', '#.#', '.#.', '.#.', '.#.', '.#.'],
    'G': ['.##', '#..', '#..', '#.#', '#.#', '#.#', '.##'],
    '-': ['...', '...', '...', '###', '...', '...', '...'],
    '.': ['.', '.', '.', '.', '.', '.', '#'],
}


def lit(rom, base):
    g = [[0] * 24 for _ in range(24)]
    for i in range(9):
        a, tx, ty = base + 16 * i, (i % 3) * 8, (i // 3) * 8
        for y in range(8):
            w = rom[a + 2 * y] | rom[a + 2 * y + 1] << 8
            for x in range(8):
                g[ty + y][tx + x] = (w >> (14 - 2 * x)) & 3
    return g


def ecrit(rom, base, g):
    for i in range(9):
        a, tx, ty = base + 16 * i, (i % 3) * 8, (i // 3) * 8
        for y in range(8):
            w = 0
            for x in range(8):
                w |= g[ty + y][tx + x] << (14 - 2 * x)
            rom[a + 2 * y] = w & 0xFF
            rom[a + 2 * y + 1] = w >> 8


def case(rom, k):
    base = BASE + 144 * k
    g = lit(rom, base)
    for y in range(2, 22):            # katakana (couleur 3) effacés ; le cadre n'utilise pas le 3 ici
        for x in range(2, 22):
            if g[y][x] == 3:
                g[y][x] = 1
    lignes = NOMS[k]
    ys = [8] if len(lignes) == 1 else [4, 12]
    for ligne, y0 in zip(lignes, ys):
        larg = sum(len(P[c][0]) + 1 for c in ligne) - 1
        x = 3 + (18 - larg + 1) // 2
        for c in ligne:
            for r, row in enumerate(P[c]):
                for cx, v in enumerate(row):
                    if v == '#':
                        g[y0 + r][x + cx] = 3
            x += len(P[c][0]) + 1
    ecrit(rom, base, g)


def applique(rom):
    for k in range(len(NOMS)):
        case(rom, k)


if __name__ == '__main__':
    import sys
    from PIL import Image
    rom = bytearray(open(sys.argv[1], 'rb').read())
    applique(rom)
    pal = [(255, 230, 200), (255, 220, 0), (255, 120, 0), (140, 20, 0)]
    o = Image.new('RGB', (10 * 28, 24), 'gray')
    for k in range(10):
        g = lit(rom, BASE + 144 * k)
        for y in range(24):
            for x in range(24):
                o.putpixel((k * 28 + x, y), pal[g[y][x]])
    o.resize((o.width * 4, o.height * 4), 0).save(sys.argv[2])
