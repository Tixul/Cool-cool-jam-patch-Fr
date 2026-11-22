"""Retouches de la ROM : glyphes français (police 0x1E1758, 16 octets/glyphe, 2 bpp) et code ajouté.

Glyphes : couleur 1 = fond, 2 = encre (comme la police d'origine), ligne 0 = interligne.
Les kana remplacés ne servent plus dans le texte français.

Code ajouté en 0x800000 (fichier 0x200000) : « espace sans tuile ».
L'afficheur (0x202B68) traite `00 xx` ; en 0x202BAE `jp NZ,(0x202BE7)` part désormais en 0x800000 :
    cp L,0xFC ; jp NZ,(0x202BE7) ; incw 1,(XIX+8) ; jp 0x202B55
=> `00 FC` avance d'une colonne sans consommer de tuile (une boîte de dialogue n'a que 47 tuiles).
`00 FB` = bourrage invisible (ni colonne ni tuile) pour les textes réécrits sur place.
⚠ pas avant le premier caractère (compteur 0 = position remise au début) : build.code() s'en charge.
"""
BASE = 0x1E1758

G = {
    # minuscules accentuées : accent lignes 1-2, corps lignes 3-7
    ('é', 0xC9): ['', '11111211', '11112111', '11222211', '12111121', '12222221', '12111111', '11222221'],
    ('è', 0xCA): ['', '11211111', '11121111', '11222211', '12111121', '12222221', '12111111', '11222221'],
    ('ê', 0xCB): ['', '11122111', '11211211', '11222211', '12111121', '12222221', '12111111', '11222221'],
    ('ë', 0xCC): ['', '11111111', '11211211', '11222211', '12111121', '12222221', '12111111', '11222221'],
    ('à', 0xCD): ['', '11211111', '11121111', '11222111', '11111211', '11222211', '12111211', '11222221'],
    ('â', 0xE9): ['', '11122111', '11211211', '11222111', '11111211', '11222211', '12111211', '11222221'],
    ('î', 0xEA): ['', '11112111', '11121211', '11111111', '11122111', '11112111', '11112111', '11112111'],
    ('ï', 0xEB): ['', '11111111', '11121211', '11111111', '11122111', '11112111', '11112111', '11112111'],
    ('ô', 0xEC): ['', '11122111', '11211211', '11222211', '12111121', '12111121', '12111121', '11222211'],
    ('û', 0xED): ['', '11122111', '11211211', '12111121', '12111121', '12111121', '12111121', '11222222'],
    ('ù', 0xBB): ['', '11211111', '11121111', '12111121', '12111121', '12111121', '12111121', '11222222'],
    ('ç', 0xBC): ['', '11111111', '11222211', '12111121', '12111111', '12111121', '11222211', '11121111'],
    # majuscules accentuées : lettre compressée sur les lignes 2-7
    ('É', 0xDB): ['11111211', '11112111', '12222221', '12111111', '12222211', '12111111', '12111111', '12222221'],
    ('È', 0xDC): ['11211111', '11121111', '12222221', '12111111', '12222211', '12111111', '12111111', '12222221'],
    ('Ê', 0xA4): ['11122111', '11211211', '12222221', '12111111', '12222211', '12111111', '12111111', '12222221'],
    ('À', 0xAD): ['11211111', '11121111', '11122111', '11211211', '12111121', '12222221', '12111121', '12111121'],
    ('Ô', 0xA5): ['11122111', '11211211', '11222211', '12111121', '12111121', '12111121', '12111121', '11222211'],
    ('Ç', 0x97): ['', '11222221', '12111111', '12111111', '12111111', '12111111', '11222221', '11121111'],
    ('œ', 0x8F): ['', '11111111', '11111111', '12212211', '21121121', '21122221', '21121111', '12212221'],
    (',', 0x96): ['', '', '', '', '', '11221111', '11221111', '11211111'],
    (';', 0x99): ['', '', '11221111', '11221111', '', '11221111', '11221111', '11211111'],
    ('«', 0x9E): ['', '', '', '11211211', '12112111', '11211211', '', ''],
    ('»', 0x9F): ['', '', '', '12112111', '11211211', '12112111', '', ''],
    ('vide', 0x98): [''] * 8,      # glyphe vide d'un octet (bourrage des textes sur place)
    # corrections de glyphes existants
    ('n', 0x6E): ['', '', '', '12222111', '12111211', '12111211', '12111211', '12111211'],
    ('m', 0x6D): ['', '', '', '22212211', '21121121', '21121121', '21121121', '21121121'],
    ('p', 0x70): ['', '', '12222111', '12111211', '12111211', '12222111', '12111111', '12111111'],
}

ACCENTS = {ch: c for (ch, c) in G if len(ch) == 1 and ch not in 'pnm'}
VIDE = 0x98

ESPACE = bytes.fromhex('CFCFFB' 'F2552B20D6' 'CFCFFC' 'F2E72B20DE' '9C0861' '1B552B20')
assert len(ESPACE) <= 0x20


# Copies de la police (même ordre de glyphes) : (adresse fichier, couleur fond, couleur encre).
# 0x1E7558 = index 0xA000 (commande de script 07), fond 0 / encre 1 (mesuré le 22/11).
COPIES = ((BASE, 1, 2), (0x1E7558, 0, 1))


def glyphe(lignes, fond=1, encre=2):
    out = bytearray()
    for r in range(8):
        s = lignes[r] or '11111111'
        assert len(s) == 8, s
        w = 0
        for c in range(8):
            w |= (encre if s[c] == '2' else fond) << (14 - 2 * c)
        out += bytes([w & 0xFF, w >> 8])
    return bytes(out)


def applique(rom):
    for base, fond, encre in COPIES:
        for (ch, c), lignes in G.items():
            rom[base + 16 * c:base + 16 * c + 16] = glyphe(lignes, fond, encre)
    rom[0x200000:0x200000 + len(ESPACE)] = ESPACE
    assert rom[0x2BAE:0x2BB3] == bytes.fromhex('F2E72B20DE')
    rom[0x2BAE:0x2BB3] = bytes.fromhex('F2000080DE')
    noms_defaut(rom)
    quiz(rom)


# Noms par défaut (code 0x20425D.. et 0x20B16A..) : ウェブ -> Web (0x54FB frère, 0x551F héros),
# ミディ -> Midi (0x550D petite sœur) : 3 × `ld (XIX+),n` + `ldw (XIX+),0xFF00` (17 octets)
# remplacés par `ldw (XIX+),"Mi"` `ldw (XIX+),"di"` `ldw (XIX+),0xFF00` + 2 nop.
def noms_defaut(rom):
    # ウェブ -> Wave (nom officiel du générique) : même réécriture en mots de 16 bits
    wave = bytes.fromhex('F5F1025761' 'F5F1027665' 'F5F10200FF' '0000')
    for o in (0x425D, 0x4287, 0xB16A, 0xB194):
        assert rom[o:o + 17] == bytes.fromhex('F5F00083F5F000ECF5F000E1F5F10200FF'), hex(o)
        rom[o:o + 17] = wave
    assert rom[0x4697:0x46A8] == bytes.fromhex('F5F00083F5F000ECF5F000E1F1C4500003')
    rom[0x4697:0x46A8] = bytes.fromhex('F5F1025761' 'F5F1027665' 'F1C4500004' '0000')
    midi = bytes.fromhex('F5F1024D69' 'F5F1026469' 'F5F10200FF' '0000')
    for o in (0x4272, 0xB17F):
        assert rom[o:o + 4] == bytes.fromhex('F5F000A0'), hex(o)
        rom[o:o + 17] = midi
    # champ de saisie (0x2046AA) : 3 car. + longueur (0x50C4) = 3 -> "Midi", longueur 4
    assert rom[0x46AA:0x46BB] == bytes.fromhex('F5F000A0F5F000DDF5F000EAF1C4500003')
    rom[0x46AA:0x46BB] = bytes.fromhex('F5F1024D69' 'F5F1026469' 'F1C4500004' '0000')


# Quiz : réponses tapées au clavier (tampon 0x50F8) comparées à la table de pointeurs 0x20A185
# (12 réponses « xx 00 FF »), routine 0x20A142. Réponses françaises en majuscules sur la puce 2
# (0x800040) et comparaison insensible à la casse : `ld A,(XIY+) ; cp (XIZ+),A` (6 octets) devient
# `call 0x800010` + 2 nop ; 0x800010 : ld A,(XIY+) ; ld W,(XIZ+) ; a-z -> A-Z ; cp W,A ; ret.
# ⚠ 7 lettres max : le tampon de saisie 0x50F8 fait 8 octets et 0x5100 n'est pas nul (autre nom) :
# un mot de 8 lettres n'aurait pas de 00 final et ne serait jamais reconnu.
REPONSES = ['HOUSE', 'RYTHME', 'STIN', 'JARA', 'CLAP', 'JAM', 'DEPTH', 'ALORS', 'MUSI',
            'RAGO', 'A', 'COOL']
assert max(len(r) for r in REPONSES) <= 7
COMPARE = bytes.fromhex('C5F421' 'C5F820' 'C8CF61' '6708' 'C8CF7B' '6F03' 'C8CA20' 'C9F0' '0E')


def quiz(rom):
    import struct
    rom[0x200020:0x200020 + len(COMPARE)] = COMPARE
    assert rom[0xA142:0xA148] == bytes.fromhex('C5F421C5F8F9')
    rom[0xA142:0xA148] = bytes.fromhex('1D200080' '0000')
    p = 0x200040
    for i, r in enumerate(REPONSES):
        rom[0xA185 + 4 * i:0xA185 + 4 * i + 4] = struct.pack('<I', 0x600000 + p)
        rom[p:p + len(r) + 2] = r.encode('ascii') + b'\0\xff'
        p += len(r) + 2
    assert p <= 0x200100
