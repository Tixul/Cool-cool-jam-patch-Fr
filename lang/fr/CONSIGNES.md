# Cool Cool Jam (NGPC, SNK 2000, japonais seulement) — consignes de traduction FR

## Le jeu
Jeu de rythme / aventure. Le héros (nom saisi par le joueur, `{V551F}`) entre dans une salle de jeu
avec son frère ou sa sœur, rencontre le groupe de Ranke et se retrouve aspiré dans **Musitown**
(ミュージタウン), la ville des « monstres » musiciens. Le passage vers notre monde ne rouvrira pas
avant 1000 ans : le seul moyen de rentrer est de gagner la **Grand Jam** (グランジャム), un concours
de groupes, dans une semaine. Il faut recruter des membres, faire des « sessions » (mini-jeux de
rythme), gagner des **Jara** (ジャラ, la monnaie, abrégée J), acheter des objets/instruments.
Dans Musitown, on se présente par un **clap** (クラップ = mini-jeu de rythme) avant de parler
(トーキン = « talk-in », discuter) ; ノリ = le groove, l'ambiance.

- Le joueur choisit au début s'il est un garçon (ボク, il a une petite sœur `{V550D}`) ou une fille
  (わたし, elle a un grand frère `{V54FB}` qu'elle appelle おにいちゃん). Certaines répliques existent
  en deux versions (une par sexe) : traduisez chacune avec le bon genre. Dans les répliques
  COMMUNES aux deux, évitez tout accord masculin/féminin du héros (« tu es venu » → « te voilà »).
- Ranke (ランケ) : bassiste, humaine artificielle créée par le Dr Stin ; elle n'a pas de « cœur »
  (ココロ). Ton calme, un peu froid.
- Rago (ラゴ) : petit homme-poisson de maternelle, parle bébé (でちゅ) → zézaiement français léger
  (« z'ai gagné », « c'est rigolo, ça ») sans le rendre illisible.
- Fat-U et 2-small : duo de DJ monstres, Fat-U étire tout (「オマエーーイイカーーンジ」) → garder
  l'étirement (« T'eeees tro-o-op bien-n-n ! »). 2-small parle en patois relâché.
- T.Bone : squelette, hyper enthousiaste. Ivamy : petite sorcière mesquine et pimbêche.
  Chiffon : femme-chat capricieuse, langoureuse. Roud : guitariste de légende, frimeur.
  Kamio : loup-garou égocentrique venu de Kurukuru Town. Rime : fille cool à l'harmonica.
  Blus (ブルス) : voyou (« コラ » → « hein ? / mec »). Aind : vieux gentleman pompeux.
  Lis : hautaine. Jazzy Egg : présentateur de la Grand Jam, anglicismes de showman.
- Noms : utilisez EXACTEMENT ceux de `lang/fr/noms.tsv` (colonne FR). Lieux : Musitown,
  Kurukuru Town ; Grand Jam ; Jara ; Dr Stin. Instruments : guitare, batterie, harmonica (B.ハープ),
  saxo, trompette (ペット), maracas, orgue de Barbarie (Sオルガン/ストリートオルガン), violon,
  scratch (platines), contrebasse (ウッドベース), basse électrique.

## Registre
- Localiser = ADAPTER, pas traduire : chaque réplique doit avoir du sens seule, dite par CE
  personnage, comme un francophone la dirait. Pas de calque du japonais, pas d'ordre des mots bizarre.
- Tutoiement entre jeunes et monstres familiers ; vouvoiement pour l'opératrice de la salle de jeu
  (おきゃくさま), les commerçants polis envers le client, Ranke au début (puis tutoiement quand
  le japonais devient familier, à votre jugement : restez cohérent par personnage).
- Japonismes gardés : « onii-chan » (おにいちゃん) ; « -san » quand le japonais l'a (ランケさん →
  « Ranke-san » seulement si le ton l'exige, sinon « Ranke »).
- Le japonais n'a pas de kanji ici (tout en kana) : lisez attentivement, les katakana servent
  souvent d'emphase ou d'accent bizarre (イマイソガシイ = voix robotique/étrangère).

## Format
Vous recevez `out/lots/lot_NN.tsv` (extrait de la ROM par `tools/lots.py`) : `ADR <TAB> locuteur JP <TAB> texte JP`.
Vous écrivez `lang/fr/lot_NN_fr.tsv` (UTF-8) : `ADR <TAB> texte FR`, une ligne par ADR, MÊME ordre,
AUCUNE ligne oubliée.
- N'écrivez PAS le nom du locuteur ni `{W1}`/`{W2}` : ils sont remis automatiquement.
- Recopiez les variables `{V551F}` `{V54FB}` `{V550D}` `{V50D6}`… (noms / nombres saisis) : mêmes
  variables, même nombre (contrôlé). Un nom fait jusqu'à 8 caractères.
- Écrivez en phrases naturelles : la mise en forme coupe automatiquement à 16 colonnes, 3 lignes
  par boîte, et AJOUTE DES BOÎTES si c'est trop long (le nom du locuteur est répété). Ne sacrifiez
  pas le sens pour tenir : visez court et naturel, mais une 2e boîte est acceptable.
  `/` = retour à la ligne voulu ; `|` = nouvelle boîte voulue (pour couper proprement entre deux
  phrases plutôt qu'au milieu d'une phrase quand c'est long).
- Lignes de CHOIX (le japonais contient une ligne avec des espaces d'alignement, ex.
  `//     はい  いいえ`) : gardez la MÊME structure de lignes (`//` compris), la question sur
  UNE ligne de 16 caractères max, et placez chaque option à la MÊME colonne de départ que
  l'option japonaise (はい en colonne 5 → « Oui » en colonne 5 ; いいえ en colonne 9 → « Non »
  en colonne 9). Exemple : `まだ、ゲームをつづけるかい?//     はい  いいえ` →
  `On rejoue encore ?//     Oui Non`.
- Caractères disponibles : lettres A-Z a-z, chiffres, é è ê ë à â î ï ô û ù ç É È Ê À Ô Ç œ,
  . , ; : ! ? ' " « » … - + = ( ) < > & (pas de ♪, pas de ’ courbe : utilisez ').
  Typographie : PAS d'espace avant ? ! : ; (la largeur est comptée) → « Quoi?! », « Attends! ».
  Guillemets « » sans espaces intérieurs.
- `~` (allongement japonais) : à remplacer par une tournure française ou des lettres doublées.
- Vérifiez avec : `python tools/controle.py --rom "Cool Cool Jam (Japan).ngc" lot_NN_fr.tsv` (0 erreur exigée) ;
  `-v` montre le rendu boîte par boîte.

## Méthode
1. Lisez TOUT le lot japonais d'abord (l'ordre suit les scènes) pour comprendre qui parle à qui.
2. Traduisez, puis relisez TOUTE votre VF sans regarder le japonais : chaque réplique doit être
   naturelle et compréhensible seule.
3. Contrôle à 0 erreur. Notez dans votre compte rendu les doutes (sens incertain, jeux de mots).

## Décisions déjà prises (lot 01 — à respecter dans tous les lots)
- ココロ = « cœur » (entre guillemets si le japonais en met) ; デキソコナイ = « ratée » ;
  じんぞうにんげん = « humaine artificielle » ; Dr.スティン = « Dr Stin », « le docteur ».
- リダツ (message) = « X a quitté le groupe! » ; メンバー = membre(s) du groupe.
- グランジャム = « la Grand Jam » (FÉMININ : « gagnée »). クラップ = « clap ». ノリ = « groove ».
  セッション = « session ». ジャラ = « Jara » (abrégé J).
- Ranke vouvoie le héros jusqu'à « Appelle-moi Ranke » (0A1F30), puis tutoiement réciproque ; avant,
  le héros dit « Ranke-san » et la vouvoie. Aind, Lis, Ivamy vouvoient (Aind pompeux, Lis hautaine,
  Ivamy faussement polie avec ses デス). Les autres tutoient.
- Rago : zézaiement léger (« Z'est », « ze rentre », « zûrement »), « papa » pour おと~ちゃん.
  T.Bone : franglais « moi/toi » (« Moi, te rencontrer, so happyyy!! »).
  Fat-U : syllabes étirées, ダルー = « la flemme-eee ». 2-small : élisions populaires (« j'trouve »).
  Squelette (katakana robotiques) : infinitifs (« Toi connaître… »). Kuro : « maîtresse Ivamy ».
- Héros dans les répliques communes : aucun accord (« Bravo, toi! »). « votre petite sœur »,
  « votre grand frère », « onii-chan ».
- Nouveau nom propre non listé dans noms.tsv : gardez la transcription la plus naturelle et
  signalez-la dans votre compte rendu.
