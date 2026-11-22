"""Table de caractères de Cool Cool Jam (police 0x1E1758, 1 octet = 1 glyphe 8x8 2bpp)."""
import sys
sys.stdout.reconfigure(encoding="utf-8")
R = [
    ' あいうえおかきくけこさしすせそ',
    'たちつてとなにぬねのはひふへほま',
    'みむめもやゆよらりるれろわをんー',
    '0123456789○/※+-=',
    '@ABCDEFGHIJKLMNO',
    'PQRSTUVWXYZ()<>_',
    "'abcdefghijklmno",
    'pqrstuvwxyz(!)~&',
    'ヴアイウエオカキクケコサシスセソ',
    'タチツテトナニヌネノハヒフヘホマ',
    'ミムメモヤユヨラリルレロワヲンー',
    'がぎぐげござじずぜぞだぢづでどば',
    'びぶべぼぱぴぷぺぽぁぃぅぇぉっ.',
    'ガギグゲゴザジズゼゾダヂヅデドバ',
    'ビブベボパピプペポァィゥェォッ・',
    'ゃゅょャュョ。、…:「」!?\'"',
]
T = {}
for r, s in enumerate(R):
    assert len(s) == 16, (r, len(s), s)
    for c, ch in enumerate(s):
        T[r * 16 + c] = ch


def dec(b):
    return ''.join(T[x] if x else '·' for x in b)
