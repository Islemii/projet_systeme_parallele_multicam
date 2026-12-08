"""Compare les 3 modes du SERVEUR (sequentiel, threads, processus).

Pour chaque mode : lance serveur.py, fait travailler N clients en même temps (un
thread par client, chacun ouvre une vraie connexion TCP), mesure le temps total,
répète, puis arrête le serveur.

Usage : python comparatif_reseau.py --cameras 4 --images 40 --repetitions 3
Charge : variable d'environnement CHARGE = yolo (défaut) | cpu | io
Écrit les mesures dans resultats/reseau_<charge>_<cameras>cam_<images>img.csv
"""
import argparse
import os
import socket
import subprocess
import sys
import threading
import time

import config
import rapport
from client import executer_client

MODES = ["sequentiel", "threads", "processus"]


def attendre_serveur(hote, port, delai=15.0):
    """Attend que le serveur accepte les connexions."""
    fin = time.time() + delai
    while time.time() < fin:
        try:
            socket.create_connection((hote, port), timeout=0.5).close()
            """remplace socket.socket , connect et close c'est un raccourci"""
            return
        except OSError:
            time.sleep(0.2)
    raise TimeoutError("Le serveur ne répond pas")


def lancer_clients(nb_cameras, nb_images, port):
    """Lance tous les clients en même temps. Retourne (durée, {caméra: détections})."""
    resultats = {}

    def travail(num_camera):
        resultats[num_camera] = executer_client(num_camera, nb_images, config.HOTE, port)

    clients = [threading.Thread(target=travail, args=(i,)) for i in range(nb_cameras)]
    debut = time.time()
    for c in clients:
        c.start()
    for c in clients:
        c.join()
    duree = time.time() - debut
    if len(resultats) != nb_cameras:
        raise RuntimeError("Des clients ont échoué")
    return duree, resultats


def tester_mode(mode, port, nb_cameras, nb_images, repetitions):
    """Retourne ([durées], {caméra: détections}) pour un mode de serveur."""
    serveur = subprocess.Popen(
        [sys.executable, "serveur.py", "--mode", mode, "--port", str(port)],
        cwd=config.DOSSIER, stdout=subprocess.DEVNULL)
    durees, resultats = [], None
    try:
        attendre_serveur(config.HOTE, port)
        time.sleep(0.5)    # laisse le serveur terminer le traitement de la connexion de test
        for _ in range(repetitions):
            duree, resultats = lancer_clients(nb_cameras, nb_images, port)
            durees.append(duree)
    finally:
        serveur.terminate()
        serveur.wait()
    return durees, resultats


def main():
    parseur = argparse.ArgumentParser(description="Comparatif réseau des 3 modes du serveur")
    parseur.add_argument("--cameras", type=int, default=config.NB_CAMERAS)
    parseur.add_argument("--images", type=int, default=config.NB_IMAGES)
    parseur.add_argument("--repetitions", type=int, default=3)
    args = parseur.parse_args()

    print(f"{args.cameras} clients x {args.images} images, charge = {config.CHARGE}"
          + (f", modèle = {config.MODELE_YOLO}" if config.CHARGE == "yolo" else ""))
    mesures, sorties = {}, {}
    for i, mode in enumerate(MODES):
        print(f"=== Serveur en mode {mode} ===")
        mesures[mode], sorties[mode] = tester_mode(
            mode, config.PORT + i, args.cameras, args.images, args.repetitions)

    identiques = all(sorties[m] == sorties["sequentiel"] for m in MODES)
    print("\nRésultats identiques dans les 3 modes :", "OUI" if identiques else "NON (erreur !)")
    rapport.afficher(rapport.resumer(mesures), args.repetitions)
    rapport.enregistrer(os.path.join(config.DOSSIER, "resultats",
                                     f"reseau_{config.CHARGE}_{args.cameras}cam_{args.images}img.csv"), mesures)


if __name__ == "__main__":
    main()
