"""Paramètres du projet (un seul endroit à modifier)."""
import os

DOSSIER = os.path.dirname(os.path.abspath(__file__))

# --- Vidéo analysée ----------------------------------------------------------
FICHIER_VIDEO = os.path.join(DOSSIER, "demo.mp4")   # à placer dans le dossier du projet
NB_CAMERAS = 4        # nombre de caméras simulées (valeur par défaut)
NB_IMAGES = 40        # images traitées par caméra (valeur par défaut)
LARGEUR = 320         # taille des images envoyées au détecteur (pixels)
HAUTEUR = 240

# --- Charge de travail (pour illustrer la théorie) ----------------------------
# "yolo" : vrai détecteur YOLO (PyTorch libère le GIL pendant le calcul)
# "cpu"  : calcul en Python pur (garde le GIL)          -> processus >> threads
# "io"   : attente simulée (sleep, libère le GIL)       -> threads et processus gagnent
# Choix par variable d'environnement (héritée par les processus fils et le serveur) :
#   PowerShell : $env:CHARGE="cpu"      Linux/macOS : CHARGE=cpu python ...
CHARGE = os.environ.get("CHARGE", "yolo").lower()
if CHARGE not in ("yolo", "cpu", "io"):
    raise ValueError(f"CHARGE doit valoir yolo, cpu ou io (reçu : {CHARGE!r})")
CHARGE_CPU_ITERATIONS = 2_000_000   # taille du calcul Python pur par image (charge "cpu")
CHARGE_IO_SECONDES = 0.3            # durée d'attente simulée par image (charge "io")

# Optionnel : limite les threads internes de PyTorch (0 = ne rien changer).
# Sert à tester pourquoi le gain plafonne avec YOLO :  $env:TORCH_THREADS="1"
TORCH_THREADS = int(os.environ.get("TORCH_THREADS", "0"))

# --- Détection YOLO ----------------------------------------------------------
MODELE_YOLO = "yolo11n.pt"   # "n" = nano, le plus léger des modèles YOLO11
CONFIANCE_MIN = 0.4          # les détections moins sûres sont ignorées

# --- Analyse de la scène -----------------------------------------------------
CLASSES_VEHICULES = ("car", "truck", "bus", "motorcycle")
CLASSES_PIETONS = ("person",)

# --- Réseau (sockets TCP) ----------------------------------------------------
HOTE = "127.0.0.1"
PORT = 50000
