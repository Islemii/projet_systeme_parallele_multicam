# Projet Systèmes parallèles et distribués : analyse de plusieurs caméras

## Idée du projet
Plusieurs caméras filment une route. Pour chaque image, on enchaîne trois étapes :

```
vidéo ──> détection ──> analyse en Python pur ──> totaux partagés
(lecture)  (YOLO ou      (compte véhicules, piétons,   (véhicules, piétons,
            charge simulée) conflits piéton/véhicule)     conflits : toutes caméras)
```

**Objectif** : exécuter cette chaîne de trois façons, en local puis via un serveur TCP,
sur **trois charges de travail**, et comparer avec la théorie.

| Mode | Outil Python | Principe |
|---|---|---|
| Séquentiel | boucle `for` | une caméra après l'autre |
| Threads | `threading.Thread` | un thread par caméra |
| Processus | `multiprocessing.Process` | un processus par caméra |

| Charge (`CHARGE=`) | Ce qu'elle représente | Théorie attendue |
|---|---|---|
| `cpu` | calcul Python pur (garde le GIL) | processus >> threads (threads ≈ 1x) |
| `io` | attente réseau/disque (`sleep`, libère le GIL) | threads et processus gagnent, threads un peu mieux |
| `yolo` | cas réel : PyTorch libère le GIL | threads ≈ ou > processus |

## Les « caméras »
Il n'y a qu'une vidéo (`demo.mp4`). L'image `i` de la caméra `c` est l'image `30*c + i` de la
vidéo : chaque caméra voit des images différentes (voir `camera.py`). Ce sont de fausses caméras.

## Structure du projet
projet_multicam/
├── config.py                  paramètres (vidéo, caméras, images, modèle, port, CHARGE)
├── camera.py                  lit une image de la vidéo pour une caméra donnée
├── detecteur.py               détection : YOLO ou charge simulée (cpu / io)
├── analyse.py                 analyse en Python pur des détections
├── compteurs.py               totaux partagés + verrou (section critique)
├── traitement.py              chaîne complète pour UNE caméra (commune aux 3 modes)
│
├── sequentiel.py              mode 1 : séquentiel
├── mode_threads.py            mode 2 : threading.Thread
├── mode_processus.py          mode 3 : mp.Process + mp.Queue
├── comparatif_local.py        compare les 3 modes (répétitions, médiane, écart type)
│
├── reseau.py                  envoi/réception de messages sur socket TCP (taille + pickle)
├── serveur.py                 serveur TCP : --mode sequentiel | threads | processus
├── client.py                  client TCP = une caméra
├── comparatif_reseau.py       compare les 3 modes du serveur
│
├── rapport.py                 statistiques et CSV (utilisé par les deux comparatifs)
├── bilan.py                   regroupe tous les CSV de resultats/ en un tableau
├── graphiques.py              graphiques PNG à partir de bilan_global.csv
├── profil_etapes.py           temps de chaque étape (lecture, détection, analyse)
├── demo_section_critique.py   démonstration : compteur partagé sans / avec verrou
│
├── requirements.txt           ultralytics, opencv-python, numpy (ajouter matplotlib)
└── tests/
    ├── test_projet.py         tests des briques (analyse, caméra, compteurs, réseau)
    └── test_rapport.py        tests de rapport.py et cas limites d'analyse.py

## Lancement
```
pip install -r requirements.txt
```
1. Copier une vidéo dans le dossier sous le nom `demo.mp4` (ou changer `FICHIER_VIDEO` dans `config.py`).
2. Pour la charge `yolo` : télécharger le modèle une première fois, seul :
   `python -c "from ultralytics import YOLO; YOLO('yolo11n.pt')"`

La charge se choisit avec la variable d'environnement `CHARGE` (défaut : `yolo`) :
```
# PowerShell
$env:CHARGE="cpu"      # ou "io" ou "yolo"
# Linux / macOS
CHARGE=cpu python comparatif_local.py
```

```
# Modes locaux
python sequentiel.py
python mode_threads.py
python mode_processus.py
python comparatif_local.py --cameras 4 --images 40 --repetitions 3

# Sockets TCP (deux terminaux)
python serveur.py --mode threads          # terminal 1
python client.py --camera 0               # terminal 2 (lancer plusieurs clients)
python comparatif_reseau.py --cameras 4 --images 40 --repetitions 3

# Démonstration de la section critique, bilan, tests
python demo_section_critique.py
python bilan.py
python -m unittest discover -v
```

Série complète conseillée (PowerShell) :
```
$env:CHARGE="cpu";  python comparatif_local.py --cameras 4 --images 20 --repetitions 3
$env:CHARGE="io";   python comparatif_local.py --cameras 4 --images 20 --repetitions 3
$env:CHARGE="yolo"; python comparatif_local.py --cameras 4 --images 40 --repetitions 3
$env:CHARGE="yolo"; python comparatif_reseau.py --cameras 4 --images 40 --repetitions 3
python bilan.py
```
Chaque comparatif écrit un fichier dans `resultats/` (ex. `local_cpu_4cam_20img.csv`) ;
`bilan.py` les regroupe dans `resultats/bilan_global.csv`.

## Architecture réseau
```
 client.py (caméra 0) ──┐
 client.py (caméra 1) ──┼── TCP ──> serveur.py ──> détection + analyse + totaux partagés
 client.py (caméra N) ──┘           (séquentiel | un thread | un processus par client)
```
`reseau.py` envoie la taille du message avant les données : TCP est un flux d'octets,
un seul `recv()` peut ne rendre qu'un morceau de l'image.

## Sections critiques
- `compteurs.py` : mise à jour des totaux sous verrou (`with self._verrou`), valable pour les threads et les processus.
- `detecteur.py` : le chargement du modèle est protégé par un `threading.Lock` ; chaque thread a sa propre copie.
- Aucune autre donnée n'est modifiée par plusieurs threads : chaque thread écrit dans son propre attribut `total`, chaque processus renvoie son résultat par une `mp.Queue`.
- `demo_section_critique.py` montre la perte de mises à jour sans verrou (2285 au lieu de 8000 lors de nos essais) et le résultat correct avec verrou.
- Les comparatifs vérifient que les totaux sont **identiques** dans les trois modes : cela confirme que le verrou fonctionne.

## Résultats
Médianes de 3 répétitions (5 pour `cpu` local), 4 caméras sauf indication. L'accélération est
le temps séquentiel divisé par le temps du mode. Machine : 20 cœurs logiques (`os.cpu_count()`).
Détail dans `resultats/bilan_global.csv`.

### Charges contrôlées (illustration de la théorie), 20 images par caméra
| Scénario | Séquentiel | Threads | Processus |
|---|---|---|---|
| Local, `cpu` (Python pur) | 22,58 s | 1,50x | 2,49x |
| Réseau, `cpu` | 22,58 s | 1,49x | 2,28x |
| Local, `io` (attente) | 35,56 s | 3,58x | 3,33x |
| Réseau, `io` | 35,96 s | 3,67x | 3,51x |

### Charge YOLO (cas réel), 40 images par caméra sauf indication
| Scénario | Séquentiel | Threads | Processus |
|---|---|---|---|
| Local, 2 caméras | 12,90 s | 1,34x | 0,92x |
| Local, 4 caméras | 34,19 s | 1,66x | 1,33x |
| Local, 8 caméras | 81,57 s | 1,40x | 1,35x |
| Local, 4 caméras, 120 images | 129,23 s | 1,72x | 1,61x |
| Réseau, 4 clients | 33,94 s | 1,48x | 1,22x |

Dans tous les scénarios, les totaux (véhicules, piétons, conflits) sont identiques dans les trois modes.
Démonstration de la section critique : sans verrou 2220 au lieu de 8000, avec verrou 8000.

### Test du plafond avec YOLO : limiter les threads internes de PyTorch
`TORCH_THREADS=1`, 4 caméras, 40 images : threads 1,61x, processus 1,27x, contre 1,66x et 1,33x
sans limite. Aucune différence notable : l'hypothèse « PyTorch sature les cœurs » n'est pas confirmée
(la machine a 20 cœurs logiques pour 4 caméras).

## Analyse
- **Python pur (`cpu`)** : les processus (2,49x) battent nettement les threads (1,50x). Les threads gagnent quand même un peu car la lecture et le décodage de la vidéo (OpenCV) libèrent le GIL ; seule la partie en Python pur est sérialisée. Le gain des processus reste sous 4x : leur démarrage (nouvel interpréteur, import d'OpenCV) est compté dans la mesure.
- **Attente (`io`)** : le GIL est libéré pendant l'attente, donc threads (3,58x) et processus (3,33x) approchent le maximum de 4x pour 4 caméras. Les threads sont légèrement meilleurs car ils coûtent moins cher à créer.
- **YOLO** : PyTorch libère le GIL, les threads sont aussi bons ou meilleurs que les processus dans les 5 scénarios. Les processus paient la création, le rechargement du modèle et la sérialisation. Avec 2 caméras, ils n'apportent aucun gain (0,92x) : le surcoût est comparable au travail à répartir. Avec 8 caméras et avec 120 images, l'écart devient faible et reste dans la marge de bruit (écarts types de 1 à 5 s) : les deux modes sont équivalents.
- **Plafond du gain (~1,5x à 1,7x avec YOLO)** : `profil_etapes.py` (séquentiel, 1 caméra, 40 images) donne 123 ms par image pour la lecture vidéo (75 %), 41 ms pour la détection YOLO (25 %) et un temps nul pour l'analyse. Le temps est donc dominé par la lecture vidéo (le fichier est rouvert et repositionné à chaque image), pas par YOLO. Ce n'est pas la preuve que cette étape empêche le passage à l'échelle (les threads et les processus plafonnent tous les deux), mais c'est la piste la plus solide ; limiter les threads de PyTorch ne change rien. Pour la confirmer : mettre les images en cache en mémoire et vérifier que l'accélération augmente.
- Les mesures varient d'une série à l'autre : il faut lire les ordres de grandeur, pas les décimales.

## Limites et pistes d'amélioration
- Images envoyées par `pickle` (acceptable en local, à remplacer par un format sûr en production).
- Un processus par connexion ne passe pas à l'échelle : utiliser un `mp.Pool` ou `asyncio`.
- Python 3.13+ propose une version sans GIL (mode expérimental).
