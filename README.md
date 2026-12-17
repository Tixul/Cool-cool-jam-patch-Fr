# Cool Cool Jam — traduction française

**Cool Cool Jam** (Neo Geo Pocket Color, SNK, 2000), sorti seulement au Japon, entièrement en français :
tous les dialogues de l'histoire (près de 2 000 répliques), les menus, les aides, le quiz (réponses à taper
en français), la saisie des noms (clavier latin), le générique, et les **graphismes** : écran titre,
introduction, tous les écrans du mode Session, les écrans d'aide des instruments, l'écran de sauvegarde.

<p align="center">
  <img src="screenshots/titre.png" alt="Écran titre" width="240">
  <img src="screenshots/dialogue.png" alt="Dialogue" width="240">
  <img src="screenshots/session.png" alt="Mode Session" width="240">
</p>

- **Partie 1 (français)** : jouer en français — le patch et comment l'appliquer.
- **Part 2 (English)** : the translation kit — tools and guide to translate the game into another language.

---

# Partie 1 — Jouer en français

## 1.1 Ce qu'il vous faut

Le patch `patch/CoolCoolJam_FR_v1.0.1.ips`, et **votre propre** copie de la cartouche **japonaise**, non
modifiée et sans en-tête. Aucune ROM n'est fournie ici. Vérifiez-la :

| | |
|---|---|
| Nom (par exemple) | `Cool Cool Jam (Japan).ngc` |
| Taille | 2 097 152 octets |
| CRC32 | `4FDA5D8A` |
| MD5 | `f367e3bd61c308966a4815200fafb6a6` |
| SHA-1 | `f0f9fb71be6fde25f9db8dcb8c6d6aa859b21697` |

Avec une autre ROM (déjà modifiée, patch anglais partiel, autre dump), le patch donnera un jeu cassé.

## 1.2 Méthode A — patch appliqué à la volée par l'émulateur

L'émulateur applique le patch en mémoire à chaque lancement : la ROM d'origine n'est **pas modifiée**.
Posez le fichier `.ips` à côté de la ROM, **sous le même nom**, puis lancez la ROM normalement :

```
Cool Cool Jam (Japan).ngc
Cool Cool Jam (Japan).ips
```

Ce patch **agrandit** la ROM (2 Mio → 4 Mio). En cas de souci avec l'application à la volée, utilisez la
méthode B.

## 1.3 Méthode B — créer une ROM française (console, ou tout autre émulateur)

Fabriquez une fois pour toutes une ROM patchée :

- avec un outil IPS courant : **Rom Patcher JS** (dans le navigateur), **Flips** ou **Lunar IPS** ;
  choisissez la ROM, puis le `.ips`, et enregistrez le résultat ;
- ou avec l'outil fourni (Python 3) :

  ```
  python tools/ips.py apply "Cool Cool Jam (Japan).ngc" patch/CoolCoolJam_FR_v1.0.1.ips CoolCoolJam_FR.ngc
  ```

Depuis la ROM d'origine attendue, la ROM obtenue doit avoir ces empreintes, quel que soit l'outil :

| | |
|---|---|
| Taille | 4 194 304 octets |
| CRC32 | `D0558F20` |
| MD5 | `85a8e5573fddfe6bcce6460ce064bec1` |
| SHA-1 | `d45b12e939d560cffa051b857e21b62dc5b34838` |

## 1.4 Ce qui a été vérifié, ce qui ne l'a pas été (v1.0.1)

**Nouveau en v1.0.1** : correction du fichier de patch seulement, la traduction ne change pas. La v1.0 laissait à l'outil de patch le soin de remplir une partie de la zone ajoutée (2 Mio → 4 Mio) avec des zéros ; certains outils la remplissent avec des FF, ce qui abîmait le jeu (lettres ou textes manquants). Le patch écrit maintenant tout lui-même. La ROM française obtenue est identique à celle de la v1.0 (mêmes empreintes).

Vérifié à l'émulateur : écran titre et ses menus, introduction, début de l'histoire (saisie des noms,
premières scènes), les 65 scènes de l'histoire lancées une à une (aucun japonais restant à l'écran),
promenades automatiques dans la ville, les menus INDEX / SESSION / MUSÉE / OPTIONS / CÂBLE, tout
l'enchaînement du mode Session (mode de jeu, style, choix des musiciens et des personnages, morceau,
instrument, ordre et noms, partie en groupe et en relais), l'écran d'aide de la guitare, le générique.

Tout le texte est contrôlé automatiquement (largeur des lignes, nombre de tuiles par boîte, codes du jeu) ;
quand le français est plus long que le japonais, des boîtes de dialogue sont ajoutées.

Pas encore vu à l'écran en situation : l'histoire jouée jusqu'au bout (relue en texte, dans l'ordre), les
écrans d'aide des autres instruments et les écrans du mode relais à plusieurs joueurs (contrôlés sur
aperçu), l'option DUEL du mode Session, la liaison avec la Dreamcast. Un retour est bienvenu si un texte
déborde ou se coupe. La ROM n'a pas encore été essayée sur une vraie console.

## 1.5 Choix de traduction

- Traduit depuis le **japonais**, en **adaptant** plutôt qu'en traduisant mot à mot : chaque réplique doit
  avoir du sens dite par ce personnage. Chacun garde sa voix : Rago zozote (« Z'ai gagné! »), T.Bone
  parle franglais, Fat-U étire les syllabes, Ivamy est faussement polie…
- Noms officiels de SNK (ceux du générique) : Wave, Midi, Ranke, Roud, Rime, Chiffon, Lis, Aind, Blus,
  Doobee, Rago, Fat-U, 2-small, Kamio, Ivamy, T.Bone ; Musitown, la Grand Jam, les Jara.
- Mode Session : **EN GROUPE** (avec des partenaires, amis ou ordinateur) / **EN RELAIS** (de 1 à 8 joueurs
  qui se passent la console, phrase par phrase).
- Police : minuscules et majuscules accentuées ajoutées (é è ê ë à â î ï ô û ù ç É È Ê À Ô Ç œ « »).
- Graphismes redessinés dans le style d'origine : les lettres « bulles » françaises sont recomposées à
  partir des lettres des étiquettes du jeu. Laissés tels quels : les notes COOL / NICE / OKAY / POOR,
  DATA1 / DATA2 et la plupart des petites pastilles d'instruments (Gt, Harp, Sax…).
- Titres des morceaux : titres français usuels (*Lac des cygnes*, *Lettre à Élise*…).

## 1.6 Crédits

- **Traduction française, police, graphismes, outils** : **Tixul**, sous **licence MIT** (fichier
  `LICENSE`) pour les outils et les fichiers de traduction.
- *Cool Cool Jam* © 2000 SNK. Ce projet de fans n'est ni affilié ni approuvé par les ayants droit.
  Il ne contient **ni ROM, ni BIOS, ni texte d'origine** : le patch ne contient que des octets modifiés,
  et le texte japonais ne s'obtient qu'en l'extrayant de sa propre ROM.

---

# Part 2 — Translation kit (English)

Everything needed to translate the game into **another Latin-alphabet language**. You edit text files;
the tools rebuild the ROM (text moved to a second 2 MiB chip, longer lines split into extra dialogue boxes,
accented font, Latin name-entry keyboard, redrawn graphic labels) and refuse to build while a rule is
broken.

| Folder / file | Content |
|---|---|
| `lang/fr/` | the French translation (text files) and its style guide `CONSIGNES.md` — use it as your template |
| `tools/` | extract the text, check a translation, build the translated ROM and the IPS patch |
| `patch/` | the released French patch |
| `screenshots/` | the screenshots shown at the top of this file |
| `FORMAT.md` | technical notes on the ROM: text engine, script, font, graphic resources (in French) |

## 2.1 Requirements
- Python 3.9 or later. `tools/apercu_graph.py` (graphic previews) also needs Pillow (`pip install pillow`).
- The original **Japanese ROM** (hashes in section 1.1): the game is rebuilt from it; the build checks it
  and refuses any other file.

## 2.2 Steps
1. **Extract the text** from *your own* ROM (it is not distributed):
   ```
   python tools/lots.py "Cool Cool Jam (Japan).ngc"
   ```
   This writes `out/lots/lot_01.tsv` … `lot_08.tsv` (dialogues: `address · speaker · Japanese`),
   `out/noms.tsv` (speaker keys used in `noms.tsv` · Japanese name) and `out/hors.tsv` (other strings:
   `address · Japanese`).
2. **Copy** `lang/fr` to `lang/<code>` (e.g. `lang/es`), rename `lot_NN_fr.tsv` → `lot_NN_<code>.tsv`
   and translate (rules below).
3. **Check, then build** the ROM and the patch, and test in an emulator:
   ```
   python tools/controle.py --rom "Cool Cool Jam (Japan).ngc" --lang <code>
   python tools/controle_hors.py --rom "Cool Cool Jam (Japan).ngc" --lang <code>
   python tools/apercu_graph.py --rom "Cool Cool Jam (Japan).ngc" --lang <code>
   python tools/build.py --rom "Cool Cool Jam (Japan).ngc" --lang <code> --ips
   ```
   Output: `out/<code>.ngc` and `out/<code>.ips` (checked by re-applying it); graphic previews in
   `out/graph/`. ⚠️ Distribute the **.ips** only, never the ROM.

## 2.3 File formats and rules

`lot_NN_<code>.tsv` — dialogues, `address<TAB>text` (UTF-8), one line per dialogue of the Japanese lot:
- write normal sentences: the tool wraps at **16 columns × 3 lines** (plus the speaker's name) and adds
  boxes when needed (the name is repeated); `/` forces a new line, `|` forces a new box;
- do not write the speaker's name nor `{W1}`/`{W2}` (added automatically); keep the variables
  `{V551F}` (hero's name), `{V54FB}`, `{V550D}`, `{V50D6}`… (same ones, same count, counted as 8);
- choice lines (`Oui Non`) keep the Japanese layout (see `CONSIGNES.md`).

`noms.tsv` — speaker names: `key<TAB>name` (key from `out/noms.tsv`; ≤ 13 characters).

`hors_menus.tsv` — other strings, `address<TAB>text<TAB>options` (address from `out/hors.tsv`): each line
at most as wide as the widest Japanese line (or `L=n`), `place` = rewritten in place at the same length,
`ptr=` = moved through its pointer.

`graphismes.tsv` — graphic labels (see `FORMAT.md` for the modes); `titres_phrase.tsv` — song titles of
the relay-mode PHRASE screen (14 characters per line).

Characters: `A-Z a-z 0-9`, `. , ; : ! ? ' " « » … - + = ( ) < > &` and
`é è ê ë à â î ï ô û ù ç É È Ê À Ô Ç œ`, drawn on unused kana of the font (`tools/police.py`: change them
there for your language). Language-specific graphics also live in the tools: `tools/clavier.py` (name-entry
keyboard), `tools/tuning.py` (MESSAGE speed values), `tools/cases.py` (character-select names).

## 2.4 Credits and legal
- French translation, font, graphics and tools: **Tixul**, released under the **MIT License** (see
  `LICENSE`).
- *Cool Cool Jam* © 2000 SNK. This fan project is not affiliated with or endorsed by the rights holders.
  It contains **no ROM, no BIOS and no original game text**; the Japanese text is only obtained by
  extracting it from your own ROM.
