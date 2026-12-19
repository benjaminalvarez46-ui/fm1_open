# Lumen Duo : deux firmwares de démo pour deux M-VAVE FM-1

Ces firmwares sont basés sur le firmware officiel open source de M-VAVE, **FM1 Open V14**. Ce firmware est déjà un groovebox complet : 8 pistes, séquenceur 64 pas, batterie 808, basse 303, sampler et sons FM DX7. Les deux versions y ajoutent une démo jouée automatiquement à l'allumage.

| Fichier | Rôle dans le morceau |
|---|---|
| `FM1-LumenDuo-A-rythmique` | Batterie 808, basse acide 303, sub-basse FM |
| `FM1-LumenDuo-B-melodie` | Piano électrique (accords), nappe, arpège, lead, cloche |

**« Lumen Duo »** est une composition originale (ré mineur, 110 BPM, ≈ 87 s), en 10 sections : intro, couplet 1, couplet 2, refrain 1, refrain 2, pont, montée, refrain 1, refrain 2, outro. Ensuite, le morceau reprend au début.

## Utilisation

1. Pose les deux FM-1 côte à côte et allume-les **en même temps**.
2. 1,5 seconde après l'allumage, chacun charge sa partie et lance la lecture au même tempo. Les deux parties s'assemblent sans câble.
3. Une touche, un bouton ou un encodeur arrête le mode chanson. La section en cours continue de boucler, et le FM-1 redevient un groovebox normal. Appuyer avant 1,5 s annule la démo.
4. Le bouton MASTER (volume) n'interrompt pas la démo.

Sans câble, les deux unités ne sont calées que par l'allumage simultané. Un décalage d'allumage de quelques dizaines de millisecondes reste audible, et les horloges dérivent très légèrement sur la durée. Pour une synchro parfaite, il suffit plus tard de relier les deux FM-1 en MIDI : B se règle en horloge externe (SEQ 5/8 SYNC) et A envoie son horloge (SEQ 7/8 CLK OUT).

La démo ne démarre pas si le FM-1 est réglé sur une horloge MIDI externe. Elle ne modifie aucun projet enregistré : le morceau est chargé en mémoire vive, sans écrire dans les emplacements utilisateur.

## Compiler avec GitHub Actions (sans PC Windows)

1. Connecte-toi à GitHub et ouvre https://github.com/m-vave/fm1_open, puis clique sur **Fork**.
2. Dans ton fork, clique sur **Add file → Upload files** et glisse les dossiers `app` et `tools` du kit. Les fichiers du même nom sont remplacés. Valide avec **Commit changes**.
3. Clique sur **Add file → Create new file**. Comme nom, tape `.github/workflows/lumen-duo.yml`, puis colle le contenu du fichier du même nom fourni dans le kit. Valide avec **Commit changes**. Ce fichier se trouve dans un dossier caché, qu'il est souvent impossible de glisser depuis le Finder ou l'Explorateur.
4. Ouvre l'onglet **Actions**. Si GitHub le demande, autorise les workflows du fork. Choisis **Lumen Duo firmwares**, puis **Run workflow**.
5. Au bout d'environ 15 à 30 minutes, ouvre l'exécution terminée et télécharge l'artefact **FM1-LumenDuo-firmwares**. Il contient, pour chaque unité, un fichier `.fwsc` et une page `…-flasher.html`.

## Flasher

1. Sauvegarde d'abord tes projets, sons et samples avec l'atelier officiel (https://open.m-vave.com/fm1-workbench).
2. Ouvre `FM1-LumenDuo-A-rythmique-flasher.html` dans **Chrome ou Edge**. Branche le premier FM-1 en USB, puis lance la mise à jour du firmware depuis la page. Garde l'appareil alimenté pendant l'écriture.
3. Fais de même pour le second FM-1 avec `FM1-LumenDuo-B-melodie-flasher.html`.
4. Pour revenir au firmware d'origine, l'atelier officiel permet de réinstaller la V15 d'usine.

## Modifier le morceau

Le morceau est décrit dans `tools/compose_demo.py` : grilles d'accords, motifs de batterie, lignes de basse et mélodies (notes MIDI et longueurs en double-croches). Après modification, le workflow régénère `app/demo_song.inc` automatiquement. Sur un PC, il suffit de lancer `python tools/compose_demo.py`.

## Fichiers ajoutés ou modifiés

- `app/demo.c` (nouveau) : chargement au démarrage, lancement et enchaînement des sections pendant la lecture.
- `app/demo_song.inc` (généré) : données du morceau pour chaque rôle.
- `app/demo_role.h` (nouveau) : 1 = unité A, 2 = unité B, 0 = démo désactivée.
- `app/presets.c` : expose les recettes de sons d'usine (+8 lignes).
- `app/screen.c` : appelle la démo depuis la boucle de contrôle (+2 lignes).
- `tools/compose_demo.py` (nouveau) : compositeur du morceau.
- `.github/workflows/lumen-duo.yml` (nouveau) : compilation des deux firmwares.

Les licences d'origine s'appliquent : le code de l'application est sous GPL-3.0 avec l'exception de liaison FM1. Le SDK binaire et le firmware V15 relèvent des conditions décrites dans `THIRD_PARTY.md`.
