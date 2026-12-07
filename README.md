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
```
projet_multicam/
├── config.py              paramètres (vidéo, caméras, images, modèle, port, CHARGE)
├── camera.py              lit une image de la vidéo pour une caméra donnée
├── detecteur.py           détection : YOLO ou charge simulée (cpu / io)
├── analyse.py             analyse en Python pur des détections
├── compteurs.py           totaux partagés + verrou (section critique)
├── traitement.py          chaîne complète pour UNE caméra (commune aux 3 modes)
│
├── sequentiel.py          mode 1 : séquentiel
├── mode_threads.py        mode 2 : threading.Thread
├── mode_processus.py      mode 3 : mp.Process + mp.Queue
├── comparatif_local.py    compare les 3 modes (répétitions, médiane, écart type)
│
├── reseau.py              envoi/réception de messages sur socket TCP (taille + pickle)
├── serveur.py             serveur TCP : --mode sequentiel | threads | processus
├── client.py              client TCP = une caméra
├── comparatif_reseau.py   compare les 3 modes du serveur
│
├── rapport.py             statistiques et CSV (utilisé par les deux comparatifs)
├── bilan.py               regroupe tous les CSV de resultats/ en un tableau
├── demo_section_critique.py   démonstration : compteur partagé sans / avec verrou
└── tests/test_projet.py   tests unittest
```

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
Médianes de 3 répétitions (5 pour `cpu` et `io`), 4 caméras sauf indication. L'accélération est
le temps séquentiel divisé par le temps du mode. Détail dans `resultats/bilan_global.csv`.

### Charges contrôlées (illustration de la théorie)
| Charge | Séquentiel | Threads | Processus |
|---|---|---|---|
| `cpu` (Python pur), 20 images | 21,68 s | 1,43x | 2,44x |
| `io` (attente), 20 images | 35,08 s | 3,65x | 3,35x |

### Charge YOLO (cas réel)
| Scénario | Séquentiel | Threads | Processus |
|---|---|---|---|
| Local, 2 caméras, 40 images | 14,40 s | 1,58x | 0,98x |
| Local, 4 caméras, 40 images | 33,29 s | 1,51x | 1,15x |
| Local, 8 caméras, 40 images | 77,56 s | 1,33x | 1,26x |
| Réseau, 4 clients, 40 images | 28,66 s | 1,25x | 1,04x |

Dans tous les scénarios, les totaux (véhicules, piétons, conflits) sont identiques dans les trois modes.
Démonstration de la section critique : sans verrou 2220 au lieu de 8000, avec verrou 8000.

## Analyse
- **Python pur (`cpu`)** : les processus (2,44x) battent nettement les threads (1,43x). Les threads gagnent quand même un peu car la lecture et le décodage de la vidéo (OpenCV) libèrent le GIL ; seule la partie en Python pur est sérialisée par le GIL.
- **Attente (`io`)** : le GIL est libéré pendant l'attente, donc threads (3,65x) et processus (3,35x) approchent le maximum théorique de 4x pour 4 caméras. Les threads sont légèrement meilleurs car ils coûtent moins cher à créer.
- **YOLO** : PyTorch libère le GIL, les threads sont plus efficaces que les processus dans les 4 scénarios (le rechargement du modèle et la création des processus pénalisent ces derniers). Avec 2 caméras, les processus n'apportent aucun gain (0,98x) car le surcoût est comparable au travail à répartir. Avec 8 caméras l'écart se réduit (1,33x contre 1,26x) mais reste dans la marge de bruit (écarts types de 3 à 4 s).
- **Plafond du gain (~1,5x avec YOLO)** : hypothèse non démontrée, PyTorch utilise déjà plusieurs cœurs pour une seule inférence, donc plusieurs inférences simultanées saturent le processeur. Test possible : `$env:TORCH_THREADS="1"` limite les threads internes de PyTorch.
- Le chargement du modèle (une copie par thread ou processus) est compté dans les mesures.
- Les mesures varient d'une série à l'autre (par exemple threads à 4 caméras : 1,39x puis 1,51x) : il faut lire les ordres de grandeur, pas les décimales.

## Limites et pistes d'amélioration
- Images envoyées par `pickle` (acceptable en local, à remplacer par un format sûr en production).
- Un processus par connexion ne passe pas à l'échelle : utiliser un `mp.Pool` ou `asyncio`.
- Python 3.13+ propose une version sans GIL (mode expérimental).
