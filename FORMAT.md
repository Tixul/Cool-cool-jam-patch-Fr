# Cool Cool Jam — notes techniques (ROM, texte, script, graphismes)

Tout ce qui suit a été mesuré sur la ROM japonaise d'origine (`Cool Cool Jam (Japan).ngc`, 2 Mio,
CRC32 `4FDA5D8A`, titre interne `CoolCoolJAM`). Adresses **fichier** sauf mention ; la cartouche est vue
en CPU 0x200000 (fichier 0 = CPU 0x200000) ; la 2e puce de la ROM traduite (fichier 0x200000) est vue en
CPU 0x800000. La ROM traduite fait 4 Mio : tout ce qui est neuf (texte, code, tuiles, ressources
agrandies) est placé sur la 2e puce, la zone 0x1F0000-0x1FFFFF (sauvegardes) n'est pas touchée.

## Chaîne de construction
`tools/build.py` : ROM d'origine (CRC vérifié) → police française (`police.py`) → clavier latin
(`clavier.py`) → menu TUNING (`tuning.py`) → cases du choix des personnages (`cases.py`) → textes
traduits recopiés sur la puce 2 → étiquettes graphiques (`graphismes.py`) → titres de l'écran PHRASE →
ROM de 4 Mio → patch IPS revérifié (`ips.py`).

## Texte
- Police 8 × 8, 2 bits/pixel, en **0x1E1758** (glyphe = base + code × 16), 256 glyphes, **aucun kanji** :
  kana, A-Z, a-z, chiffres, ponctuation. Table des codes : `tools/table.py`. Couleur 1 = fond, 2 = encre.
  Une 2e copie (index de tuile 0xA000, fichier 0x1E7558, fond 0 / encre 1) sert ailleurs : les glyphes
  français y sont reportés aussi.
- Afficheur 0x202B46/0x202B68 : octet ≠ 0 = glyphe ; `00 00` espace (glyphe 0) ; `00 FE` ligne ;
  `00 FF` fin ; `00 FD w` : w = 1/2 attente d'un bouton (curseur, effacement), w ≥ 3 = afficher la chaîne
  en RAM à l'adresse w (551F nom du héros, 54FB grand frère, 550D petite sœur, 50D6 nombre) ;
  `00 xx` autre = glyphe xx.
- **Chaque caractère consomme une tuile** (compteur XIX+14, base 0x50D0). Boîte de dialogue :
  colonnes 2..17 (16 caractères), lignes 15..18 (nom + 3 lignes), **47 tuiles** au plus (au-delà, l'image
  du décor est écrasée). Case ligne 17 / colonne 18 = case vide de référence pour l'effacement ;
  curseur ligne 18 colonne 18 → ne jamais écrire en colonne 18.
- Code ajouté en 0x800000 (`police.py`) : `00 FC` = espace **sans** tuile (crochet en 0x202BAE ; pas avant
  le 1er caractère, `build.code` s'en charge), `00 FB` = bourrage invisible (textes réécrits sur place).
- Glyphes français dessinés sur des kana inutilisés : é è ê ë à â î ï ô û ù ç É È Ê À Ô Ç œ , ; « » ;
  « p » minuscule redessiné.

## Script
- Interpréteur 0x202705 (opcodes 0x07-0x31, table 0x2027B5 ; FF = retour). `0D tâche` lance la tâche
  texte, qui lit le texte **en ligne** jusqu'à `00 FF`, puis le script reprend juste après.
  `26 seg off` = saut absolu (5 octets : 26, mot fort, mot faible, petit-boutiste), `27` = appel.
  975 textes sont déjà collés (`… 00 FF 0D 06 …`) : enchaîner des boîtes est natif.
- `tools/textes.py` recense 2 262 textes (0x91000-0xD9150) : candidats `0D 01..0C` validés
  (FD 1/2/RAM, échappements 00/FE/FD/FF) ; pour une même fin, le début le plus tôt est gardé.
- Chaque texte traduit devient sur la puce 2 un bloc `0D t BOITE1 00 FF [0D t BOITE2 00 FF …] 26 <fin
  d'origine>`, et l'original commence par `26 <bloc>` : un texte peut s'allonger librement.
- `tools/forme.py` : mise en forme (16 colonnes, nom + 3 lignes, 47 tuiles, variable = 8 caractères),
  boîtes ajoutées avec le nom répété et `{W2}` ; une ligne à double espace = choix aligné (Oui/Non).
- Textes hors dialogue (`hors_*.tsv`) : chaque ligne ≤ la ligne japonaise la plus large du texte (ou
  `L=n`), complétée d'espaces réels. `place` = réécrit **sur place** à longueur exacte (listes lues par
  pointeurs ou par comptage : consignes de saisie, titres des morceaux, aides des instruments,
  présentations des personnages). `ptr=ADR` = chaîne désignée par un pointeur 32 bits : relogée.
- Quiz : comparaison rendue insensible à la casse (0x800017), réponses françaises en 0x800040, table de
  pointeurs 0x20A185 ; réponses de 7 lettres au plus (tampon 0x50F8 de 8 octets).
- Noms par défaut du héros et de son frère/sœur : 3 endroits du code (`police.noms_defaut`).

## Graphismes
- **Ressources d'écran** : table de pointeurs 32 bits en **0x1092A8** (id = (pointeur − 0x1092A8) / 4).
  En-tête de 18 octets (rangées, colonnes, nombre de tuiles, …, index de la 1re tuile sur 32 bits en
  +14/+16, tuile = 0x347558 + 16 × index), puis la carte (mots tuile|attribut, colonne par colonne,
  0xFFFF = case vide). Une ressource traduite est redécoupée (tuiles dédoublonnées, miroirs) et ses
  tuiles écrites sur la puce 2 ; agrandie, son en-tête et sa carte y sont relogés et le pointeur réécrit.
- Certains écrans fixent eux-mêmes la largeur dans leur bytecode : enregistrement
  `id(u16) 0×8 x(u16) y(u16) colonnes(u16) rangées(u16)` (ex. les mots de l'intro) ; `graphismes.objets()`
  les retrouve et les met à jour (x recentré). Les entrées du menu titre ont une largeur d'affichage
  **fixe** (= largeur d'origine) : ne pas les élargir.
- `lang/<code>/graphismes.tsv` : une ligne par étiquette, `ENTETE · boîte x0,y0,x1,y1 · texte anglais
  d'origine (sert à apprendre l'alphabet) · texte traduit · options`. Modes (`tools/graphismes.py`) :
  lettres « bulles » apprises sur les étiquettes d'origine (par hauteur, lettres de la même étiquette
  préférées), `barre`, `masque` (police dessinée : `coul=`, `chasse=`, `efface`, `fin`, `h=`),
  `plaque=REMPLI,BORD,TEXTE` (petites plaques), `police8` (police du jeu), `colle=` (colonnes recollées,
  aussi entre ressources), `alpha=` (police du générique apprise lettre à lettre), `commande` (barres
  d'aide des instruments : chaque touche alignée sur une case 8×8 de la bonne palette : A = 1 rouge,
  B = 2 vert, mot = 3), `pile` (lettres tournées une à une : la zone est tournée pour avoir les lettres
  droites empilées, le mot est recomposé avec les blocs-lettres de l'image d'origine, puis retourné),
  `copie=dx,dy` (réparer un cadre), `rot=`, `larg=auto`.
  `tools/apercu_graph.py` produit un aperçu avant/après de chaque ressource.
- Choix des personnages : cases de 3 × 3 tuiles brutes en **0x1E9E58 + 144 × k** (10 personnages) avec
  le nom en katakana → noms latins (`tools/cases.py`).
- Écran PHRASE (mode relais) : table **0x10B40**, 25 × 2 pointeurs 32 bits vers « longueur + codes de
  tuiles » (1 octet par tuile, espace = 0), une 2e ligne facultative → `lang/<code>/titres_phrase.tsv`.
- Menu TUNING : les valeurs de MESSAGE sont des sprites (`tools/tuning.py`). Clavier de saisie des noms :
  `tools/clavier.py`.
