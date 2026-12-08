"""Détection d'objets : YOLO (bibliothèque ultralytics) ou charge simulée.

Une détection est un tuple : (étiquette, confiance, (x1, y1, x2, y2)).
Exemple : ("car", 0.87, (12, 40, 90, 120)).

La charge est choisie dans config.py (variable d'environnement CHARGE) :
  - "yolo" : vrai YOLO, code natif qui libère le GIL ;
  - "cpu"  : calcul Python pur, qui GARDE le GIL ;
  - "io"   : simple attente (time.sleep), qui libère le GIL.
Les charges "cpu" et "io" servent à vérifier la théorie sur des cas contrôlés.
"""
import threading
import time

import config

_local = threading.local()              # une copie du modèle PAR thread
_verrou_chargement = threading.Lock()   # un seul thread charge un modèle à la fois


def _charger_modele():
    """Retourne le modèle du thread (ou processus) courant, chargé à la 1re utilisation.

    Un modèle YOLO ne doit pas être partagé entre threads : chacun a donc sa propre
    copie. Le chargement est la section critique protégée par le verrou.
    """
    if not hasattr(_local, "modele"):
        with _verrou_chargement:                      # section critique
            from ultralytics import YOLO
            if config.TORCH_THREADS > 0:
                import torch
                torch.set_num_threads(config.TORCH_THREADS)
            _local.modele = YOLO(config.MODELE_YOLO)
    return _local.modele


def _detecter_simule(image):
    """Charge simulée : travail factice puis détections déterministes.

    Les détections ne dépendent que de l'image, donc les totaux restent
    identiques dans les trois modes (on peut vérifier la correction).
    """
    if config.CHARGE == "cpu":
        # Python pur : la boucle garde le GIL pendant tout le calcul.
        sum(i * i for i in range(config.CHARGE_CPU_ITERATIONS))
    else:
        # Attente (comme une requête réseau ou disque) : le GIL est libéré.
        time.sleep(config.CHARGE_IO_SECONDES)

    valeur = int(image[0, 0, 0]) 
    """valeur entre 0 et 255"""
    detections = [("car", 0.9, (0, 0, 10, 10))] * (valeur % 5)
    if valeur % 7 == 0:                              # un piéton, parfois
        detections.append(("person", 0.8, (5, 5, 15, 15)))
    return detections
"""Ces charges simulées isolent l'effet du GIL. En cpu, une boucle Python pure de 2 millions d'itérations garde le GIL :
 seuls les processus accélèrent. En io, un sleep de 0,3 s libère le GIL : threads et processus gagnent.
   Les détections sont fabriquées à partir d'un pixel de l'image, donc reproductibles, ce qui prouve que les trois modes calculent la même chose."""

def detecter(image):
    """Retourne la liste des détections de l'image."""
    if config.CHARGE != "yolo":
        return _detecter_simule(image)
    resultat = _charger_modele().predict(image, conf=config.CONFIANCE_MIN, verbose=False)[0]
    detections = []
    for boite in resultat.boxes:
        x1, y1, x2, y2 = [int(v) for v in boite.xyxy[0].tolist()]
        detections.append((resultat.names[int(boite.cls[0])],
                           float(boite.conf[0]), (x1, y1, x2, y2)))
    return detections
