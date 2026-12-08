"""Compare les 3 modes (séquentiel, threads, processus) sur le même travail.

Usage : python comparatif_local.py --cameras 4 --images 40 --repetitions 3
Charge : variable d'environnement CHARGE = yolo (défaut) | cpu | io
Écrit les mesures dans resultats/local_<charge>_<cameras>cam_<images>img.csv
"""
import argparse
import os
import time

import config
import mode_processus
import mode_threads
import rapport
import sequentiel

MODES = [("sequentiel", sequentiel.executer),
         ("threads", mode_threads.executer),
         ("processus", mode_processus.executer)]


def main():
    parseur = argparse.ArgumentParser(description="Comparatif local des 3 modes")
    parseur.add_argument("--cameras", type=int, default=config.NB_CAMERAS)
    parseur.add_argument("--images", type=int, default=config.NB_IMAGES)
    parseur.add_argument("--repetitions", type=int, default=3)
    args = parseur.parse_args()
    """exemple python comparatif_local.py --cameras 8 --images 40 --repetitions 5"""

    print(f"{args.cameras} caméras x {args.images} images, charge = {config.CHARGE}"
          + (f", modèle = {config.MODELE_YOLO}" if config.CHARGE == "yolo" else ""))
    mesures = {nom: [] for nom, _ in MODES}
    reference, identiques = None, True

    for repetition in range(1, args.repetitions + 1):
        for nom, executer in MODES:
            print(f"\n=== Répétition {repetition}, mode {nom} ===")
            debut = time.time()
            resultat = executer(args.cameras, args.images)
            mesures[nom].append(time.time() - debut)
            if reference is None:
                reference = resultat
            elif resultat != reference:
                identiques = False

    print("\nRésultats et totaux identiques dans tous les modes :",
          "OUI" if identiques else "NON (erreur !)")
    print("Totaux (véhicules, piétons, conflits) :", reference[1])
    rapport.afficher(rapport.resumer(mesures), args.repetitions)
    rapport.enregistrer(os.path.join(config.DOSSIER, "resultats",
                                     f"local_{config.CHARGE}_{args.cameras}cam_{args.images}img.csv"), mesures)


if __name__ == "__main__":
    main()
