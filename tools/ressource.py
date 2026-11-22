"""Ressources d'écran (image en tuiles) de Cool Cool Jam.

En-tête (18 octets, mesuré le 22/11 sur l'écran PLAY MODE, en-tête 0x135C48) :
  u16 rangées, u16 colonnes, u16 nb_tuiles, u16 0, u16 ?, u16 ?, u16 ?, u16 0, u16 index_tuiles
puis la carte : rangées × colonnes mots, COLONNE PAR COLONNE (mot = tuile relative | attributs
palette/miroir, 0xFFFF = case vide). Tuiles : 2 bpp, adresse CPU 0x347558 + 16 × index_tuiles
(fichier = CPU - 0x200000). Le chargeur 0x201400 ajoute la base VRAM (ex. 0x100).
"""
import struct

BASE_TUILES = 0x347558


class Ressource:
    def __init__(self, rom, entete):
        self.adr = entete
        h = struct.unpack_from('<9H', rom, entete)
        self.rangees, self.colonnes, self.nb = h[0], h[1], h[2]
        self.h = list(h)
        self.index = (h[7] << 16) | h[8]          # index 32 bits (mot 14 = poids fort)
        self.carte_adr = entete + 18
        n = self.rangees * self.colonnes
        self.carte = list(struct.unpack_from('<%dH' % n, rom, self.carte_adr))
        cpu = BASE_TUILES + 16 * self.index
        self.tuiles_adr = cpu - 0x200000 if cpu < 0x800000 else cpu - 0x600000
        self.tuiles = [bytes(rom[self.tuiles_adr + 16 * i:self.tuiles_adr + 16 * i + 16])
                       for i in range(self.nb)]

    def mot(self, x, y):
        return self.carte[x * self.rangees + y]

    def pixels(self):
        """Image en indices de couleur 0-3 (None = case vide), avec miroirs."""
        W, H = self.colonnes * 8, self.rangees * 8
        img = [[None] * W for _ in range(H)]
        for x in range(self.colonnes):
            for y in range(self.rangees):
                w = self.mot(x, y)
                if w == 0xFFFF:
                    continue
                t = w & 0x1FF
                if t >= self.nb:
                    continue
                d = self.tuiles[t]
                for r in range(8):
                    v = d[2 * r] | d[2 * r + 1] << 8
                    for c in range(8):
                        p = (v >> (14 - 2 * c)) & 3
                        cc = 7 - c if w & 0x8000 else c
                        rr = 7 - r if w & 0x4000 else r
                        img[y * 8 + rr][x * 8 + cc] = p
        return img


def png(res, chemin, echelle=3, pal=((255, 230, 200), (255, 220, 0), (255, 110, 0), (140, 20, 0))):
    from PIL import Image
    img = res.pixels()
    H, W = len(img), len(img[0])
    im = Image.new('RGB', (W, H), (40, 40, 40))
    for y in range(H):
        for x in range(W):
            if img[y][x] is not None:
                im.putpixel((x, y), pal[img[y][x]])
    im.resize((W * echelle, H * echelle), 0).save(chemin)
