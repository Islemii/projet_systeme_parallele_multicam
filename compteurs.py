"""Totaux partagés par TOUTES les caméras (véhicules, piétons, conflits).

C'est la donnée partagée du projet, donc la SECTION CRITIQUE : plusieurs threads
(ou processus) veulent mettre à jour les mêmes totaux en même temps.

Un seul code pour les deux cas :
  - mp.Array : tableau en mémoire partagée (visible par les threads ET les processus)
  - mp.Lock  : verrou utilisable par les threads ET les processus
"""
import multiprocessing as mp


class Compteurs:
    def __init__(self):
        self._valeurs = mp.Array("i", 3, lock=False)   # [véhicules, piétons, conflits]
        self._verrou = mp.Lock()

    def ajouter(self, vehicules, pietons, conflits):
        """Ajoute les résultats d'une image aux totaux."""
        with self._verrou:                      # SECTION CRITIQUE
            self._valeurs[0] += vehicules       # lecture puis écriture :
            self._valeurs[1] += pietons         # sans verrou, deux mises à jour
            self._valeurs[2] += conflits        # simultanées pourraient s'écraser

    def totaux(self):
        """Retourne (véhicules, piétons, conflits)."""
        with self._verrou:
            return tuple(self._valeurs)
