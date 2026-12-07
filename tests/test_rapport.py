"""Tests de rapport.py et cas limites d'analyse.py (non couverts par test_projet.py).
Lancement (depuis le dossier du projet) : python -m unittest discover -v
"""
import csv
import os
import tempfile
import unittest

import rapport
from analyse import analyser, se_chevauchent


class TestRapport(unittest.TestCase):
    MESURES = {"sequentiel": [10.0, 12.0, 11.0],
               "threads": [5.0, 6.0, 5.5],
               "processus": [8.0, 8.0, 8.0]}

    def test_resumer(self):
        lignes = {mode: (med, ecart, acc) for mode, med, ecart, acc in rapport.resumer(self.MESURES)}
        self.assertEqual(lignes["sequentiel"][0], 11.0)           # médiane
        self.assertAlmostEqual(lignes["sequentiel"][2], 1.0)      # référence : 1.00x
        self.assertAlmostEqual(lignes["threads"][2], 2.0)         # 11 / 5.5
        self.assertEqual(lignes["processus"][1], 0.0)             # écart type nul

    def test_enregistrer_csv(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "sous_dossier", "mesures.csv")  # dossier créé tout seul
            rapport.enregistrer(chemin, self.MESURES)
            with open(chemin, encoding="utf-8") as f:
                lignes = list(csv.DictReader(f))
        self.assertEqual(len(lignes), 9)
        self.assertEqual(lignes[0], {"repetition": "1", "mode": "sequentiel", "temps_s": "10.000"})


class TestAnalyseLimites(unittest.TestCase):
    def test_boites_qui_se_touchent(self):
        self.assertTrue(se_chevauchent((0, 0, 10, 10), (10, 10, 20, 20)))   # coin commun

    def test_boites_separees(self):
        self.assertFalse(se_chevauchent((0, 0, 10, 10), (11, 0, 20, 10)))

    def test_un_pieton_deux_vehicules_deux_conflits(self):
        detections = [("car", 0.9, (0, 0, 100, 100)),
                      ("bus", 0.9, (40, 40, 140, 140)),
                      ("person", 0.8, (50, 50, 60, 60))]
        self.assertEqual(analyser(detections), (2, 1, 2))

    def test_moto_et_camion_sont_des_vehicules(self):
        detections = [("motorcycle", 0.9, (0, 0, 5, 5)), ("truck", 0.9, (200, 200, 300, 300))]
        self.assertEqual(analyser(detections), (2, 0, 0))


if __name__ == "__main__":
    unittest.main()
