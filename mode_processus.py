"""Mode 3 : processus (multiprocessing.Process). Un processus par caméra.

Les processus ne partagent PAS la mémoire ordinaire :
  - les totaux sont dans une mémoire partagée explicite (objet Compteurs : mp.Array + mp.Lock) ;
  - le nombre de détections de chaque processus revient par une file (mp.Queue).
"""
import multiprocessing as mp
import time

import config
from compteurs import Compteurs
from traitement import traiter_camera


def travail_camera(num_camera, nb_images, compteurs, file_resultats):
    """Fonction exécutée par chaque processus fils."""
    print(f"[camera-{num_camera}] début")
    total = traiter_camera(num_camera, nb_images, compteurs)
    print(f"[camera-{num_camera}] fin : {total} détections")
    file_resultats.put((num_camera, total))


def executer(nb_cameras, nb_images):
    """Retourne ({caméra: détections}, (véhicules, piétons, conflits))."""
    compteurs = Compteurs()
    file_resultats = mp.Queue()
    processus = [mp.Process(target=travail_camera,
                            args=(i, nb_images, compteurs, file_resultats))
                 for i in range(nb_cameras)]
    for p in processus:
        p.start()
    # On lit les résultats AVANT les join() : un processus qui a écrit dans la file
    # ne se termine qu'une fois ses données consommées (sinon risque de blocage).
    resultats = dict(file_resultats.get() for _ in processus)
    for p in processus:
        p.join()
    return resultats, compteurs.totaux()


if __name__ == "__main__":       # indispensable avec multiprocessing (cf. cours)
    debut = time.time()
    resultats, totaux = executer(config.NB_CAMERAS, config.NB_IMAGES)
    print("Détections par caméra :", resultats)
    print("Totaux (véhicules, piétons, conflits) :", totaux)
    print(f"Temps processus = {time.time() - debut:.2f} s")
