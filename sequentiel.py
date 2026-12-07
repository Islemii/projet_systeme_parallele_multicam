"""Mode 1 : séquentiel. Les caméras sont traitées l'une après l'autre."""
import time

import config
from compteurs import Compteurs
from traitement import traiter_camera


def executer(nb_cameras, nb_images):
    """Retourne ({caméra: détections}, (véhicules, piétons, conflits))."""
    compteurs = Compteurs()
    resultats = {}
    for num_camera in range(nb_cameras):
        resultats[num_camera] = traiter_camera(num_camera, nb_images, compteurs)
    return resultats, compteurs.totaux()


if __name__ == "__main__":
    debut = time.time()
    resultats, totaux = executer(config.NB_CAMERAS, config.NB_IMAGES)
    print("Détections par caméra :", resultats)
    print("Totaux (véhicules, piétons, conflits) :", totaux)
    print(f"Temps séquentiel = {time.time() - debut:.2f} s")
