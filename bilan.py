"""Regroupe tous les CSV de resultats/ dans un seul tableau : resultats/bilan_global.csv

Chaque fichier (local_cpu_4cam_40img.csv, reseau_yolo_4cam_40img.csv, ...) est un scénario.
Pour chaque scénario et chaque mode : médiane, écart type et accélération.

Usage : python bilan.py
"""
import csv
import glob
import os
import statistics
from collections import defaultdict

DOSSIER = "resultats"
SORTIE = "bilan_global.csv"

temps = defaultdict(list)
for chemin in sorted(glob.glob(os.path.join(DOSSIER, "*.csv"))):
    nom = os.path.basename(chemin)
    if nom == SORTIE:
        continue
    with open(chemin, encoding="utf-8") as f:
        for ligne in csv.DictReader(f):
            temps[(nom[:-4], ligne["mode"])].append(float(ligne["temps_s"]))

reference = {scenario: statistics.median(t)
             for (scenario, mode), t in temps.items() if mode == "sequentiel"}

with open(os.path.join(DOSSIER, SORTIE), "w", newline="", encoding="utf-8") as sortie:
    ecrivain = csv.writer(sortie)
    ecrivain.writerow(["scenario", "mode", "n", "mediane_s", "ecart_type_s", "acceleration"])
    print(f"{'Scénario':<30}{'Mode':<13}{'n':>3}{'Médiane':>10}{'Écart':>8}{'Accél.':>9}")
    for (scenario, mode), durees in sorted(temps.items()):
        mediane, ecart = statistics.median(durees), statistics.pstdev(durees)
        acceleration = reference[scenario] / mediane if scenario in reference else float("nan")
        print(f"{scenario:<30}{mode:<13}{len(durees):>3}{mediane:>10.2f}{ecart:>8.2f}{acceleration:>8.2f}x")
        ecrivain.writerow([scenario, mode, len(durees), f"{mediane:.3f}",
                           f"{ecart:.3f}", f"{acceleration:.2f}"])
print(f"\nBilan écrit dans {os.path.join(DOSSIER, SORTIE)}")
