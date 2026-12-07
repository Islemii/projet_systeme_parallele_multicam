"""Tests unitaires du projet.  Lancement (depuis le dossier du projet) :
    python -m unittest discover -v
Nécessite demo.mp4 dans le dossier du projet (sauf test_video_introuvable).
"""
import multiprocessing as mp
import socket
import threading
import unittest
from unittest import mock

import numpy as np

import config
from analyse import analyser
from camera import capturer_image
from compteurs import Compteurs
from detecteur import detecter
from reseau import envoyer_message, recevoir_message


class TestAnalyse(unittest.TestCase):
    def test_aucune_detection(self):
        self.assertEqual(analyser([]), (0, 0, 0))

    def test_comptage_et_conflit(self):
        detections = [("car", 0.9, (0, 0, 100, 100)),
                      ("person", 0.8, (50, 50, 60, 60)),     # chevauche la voiture
                      ("person", 0.8, (500, 500, 510, 510)),  # loin de tout
                      ("dog", 0.7, (0, 0, 5, 5))]             # ignoré
        self.assertEqual(analyser(detections), (1, 2, 1))


class TestCamera(unittest.TestCase):
    def test_taille_de_l_image(self):
        image = capturer_image(0, 0)
        self.assertEqual(image.shape, (config.HAUTEUR, config.LARGEUR, 3))

    def test_deux_cameras_voient_des_images_differentes(self):
        self.assertFalse(np.array_equal(capturer_image(0, 0), capturer_image(1, 0)))

    def test_video_introuvable(self):
        with mock.patch.object(config, "FICHIER_VIDEO", "n_existe_pas.mp4"):
            with self.assertRaises(FileNotFoundError):
                capturer_image(0, 0)


def _incrementer(compteurs, fois):
    for _ in range(fois):
        compteurs.ajouter(1, 2, 3)


class TestCompteurs(unittest.TestCase):
    NB, FOIS = 4, 500

    def _verifier(self, compteurs):
        n = self.NB * self.FOIS
        self.assertEqual(compteurs.totaux(), (n, 2 * n, 3 * n))

    def test_threads(self):
        compteurs = Compteurs()
        travailleurs = [threading.Thread(target=_incrementer, args=(compteurs, self.FOIS))
                        for _ in range(self.NB)]
        for t in travailleurs:
            t.start()
        for t in travailleurs:
            t.join()
        self._verifier(compteurs)

    def test_processus(self):
        compteurs = Compteurs()
        travailleurs = [mp.Process(target=_incrementer, args=(compteurs, self.FOIS))
                        for _ in range(self.NB)]
        for p in travailleurs:
            p.start()
        for p in travailleurs:
            p.join()
        self._verifier(compteurs)


class TestDetecteur(unittest.TestCase):
    def test_format_des_detections(self):
        detections = detecter(capturer_image(0, 0))
        self.assertIsInstance(detections, list)
        for etiquette, confiance, boite in detections:
            self.assertIsInstance(etiquette, str)
            self.assertIsInstance(confiance, float)
            self.assertEqual(len(boite), 4)


class TestReseau(unittest.TestCase):
    def test_aller_retour_message_volumineux(self):
        """Une image (~230 Ko) doit traverser la socket sans être tronquée."""
        image = np.random.randint(0, 255, (240, 320, 3), dtype=np.uint8)
        a, b = socket.socketpair()
        try:
            envoi = threading.Thread(target=envoyer_message, args=(a, {"image": image}))
            envoi.start()
            recu = recevoir_message(b)
            envoi.join()
            self.assertTrue(np.array_equal(recu["image"], image))
            a.close()
            self.assertIsNone(recevoir_message(b))   # connexion fermée -> None
        finally:
            a.close()
            b.close()


class TestChargesSimulees(unittest.TestCase):
    """Les charges 'cpu' et 'io' doivent donner des détections déterministes."""

    def test_deterministe(self):
        image = np.full((10, 10, 3), 14, dtype=np.uint8)    # 14 % 5 = 4 voitures, 14 % 7 = 0 -> piéton
        for charge in ("cpu", "io"):
            with mock.patch.object(config, "CHARGE", charge), \
                 mock.patch.object(config, "CHARGE_CPU_ITERATIONS", 1000), \
                 mock.patch.object(config, "CHARGE_IO_SECONDES", 0.0):
                detections = detecter(image)
                self.assertEqual(analyser(detections), (4, 1, 4))
                self.assertEqual(detecter(image), detections)


if __name__ == "__main__":
    unittest.main()
