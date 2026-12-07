"""Serveur de détection (sockets TCP).

Chaque client (une caméra) envoie des images ; le serveur lance YOLO, analyse les
détections (Python pur), met à jour les totaux partagés puis renvoie les détections.
Le serveur gère plusieurs clients de 3 façons :

  --mode sequentiel : un client à la fois (les autres attendent)
  --mode threads    : un thread (threading.Thread) par client
  --mode processus  : un processus (mp.Process) par client

Usage : python serveur.py --mode threads
"""
import argparse
import multiprocessing as mp
import socket
import threading

import config
from analyse import analyser
from compteurs import Compteurs
from detecteur import detecter
from reseau import envoyer_message, recevoir_message


def traiter_client(connexion, adresse, compteurs):
    """Dialogue avec un client : image reçue -> détections renvoyées."""
    print(f"[serveur] client connecté : {adresse}")
    nb_images = 0
    try:
        while True:
            message = recevoir_message(connexion)
            if message is None:            # le client a fermé la connexion
                break
            detections = detecter(message["image"])        # YOLO
            compteurs.ajouter(*analyser(detections))       # Python pur + section critique
            envoyer_message(connexion, detections)
            nb_images += 1
    except ConnectionError as erreur:      # client parti brutalement (ex. WinError 10054)
        print(f"[serveur] connexion perdue avec {adresse} : {erreur}")
    finally:
        connexion.close()
    print(f"[serveur] client {adresse} terminé ({nb_images} images). "
          f"Totaux (véhicules, piétons, conflits) : {compteurs.totaux()}")


def lancer_serveur(mode, hote, port):
    serveur = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    serveur.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # libère le port après Ctrl+C
    serveur.bind((hote, port))
    serveur.listen(20)
    print(f"[serveur] mode {mode}, en écoute sur {hote}:{port} (Ctrl+C pour arrêter)")

    compteurs = Compteurs()      # totaux partagés par tous les clients
    processus = []
    try:
        while True:
            connexion, adresse = serveur.accept()
            if mode == "sequentiel":
                traiter_client(connexion, adresse, compteurs)
            elif mode == "threads":
                threading.Thread(target=traiter_client, args=(connexion, adresse, compteurs),
                                 daemon=True).start()
            else:  # processus
                p = mp.Process(target=traiter_client, args=(connexion, adresse, compteurs),
                               daemon=True)
                p.start()
                connexion.close()      # le fils a sa propre copie de la socket
                processus = [q for q in processus if q.is_alive()] + [p]
    except KeyboardInterrupt:
        print("\n[serveur] arrêt demandé")
    finally:
        serveur.close()


if __name__ == "__main__":
    parseur = argparse.ArgumentParser(description="Serveur de détection TCP")
    parseur.add_argument("--mode", choices=["sequentiel", "threads", "processus"],
                         default="threads")
    parseur.add_argument("--hote", default=config.HOTE)
    parseur.add_argument("--port", type=int, default=config.PORT)
    arguments = parseur.parse_args()
    lancer_serveur(arguments.mode, arguments.hote, arguments.port)
