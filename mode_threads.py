"""Mode 2 : threads (threading.Thread). Un thread par caméra.

Les threads partagent la mémoire : ils mettent à jour les mêmes totaux
(objet Compteurs), protégés par un verrou. Le résultat de chaque thread est
rangé dans son propre attribut 'total' : pas de partage, donc pas de verrou.
"""
import threading
import time

import config
from compteurs import Compteurs
from traitement import traiter_camera


class CameraThread(threading.Thread):
    def __init__(self, num_camera, nb_images, compteurs):
        super().__init__(name=f"camera-{num_camera}")
        self.num_camera = num_camera
        self.nb_images = nb_images
        self.compteurs = compteurs
        self.total = 0

    def run(self):
        print(f"[{self.name}] début")
        self.total = traiter_camera(self.num_camera, self.nb_images, self.compteurs)
        print(f"[{self.name}] fin : {self.total} détections")


def executer(nb_cameras, nb_images):
    """Retourne ({caméra: détections}, (véhicules, piétons, conflits))."""
    compteurs = Compteurs()
    threads = [CameraThread(i, nb_images, compteurs) for i in range(nb_cameras)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    return {th.num_camera: th.total for th in threads}, compteurs.totaux()


if __name__ == "__main__":
    debut = time.time()
    resultats, totaux = executer(config.NB_CAMERAS, config.NB_IMAGES)
    print("Détections par caméra :", resultats)
    print("Totaux (véhicules, piétons, conflits) :", totaux)
    print(f"Temps threads = {time.time() - debut:.2f} s")
