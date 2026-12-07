"""Analyse d'une image : calcul en PYTHON PUR sur les détections de YOLO.

Contrairement à YOLO (code natif qui libère le GIL pendant le calcul), cette
étape est du Python ordinaire : elle garde le GIL.
"""
import config


def se_chevauchent(boite_a, boite_b):
    """Vrai si deux boîtes (x1, y1, x2, y2) se recouvrent."""
    ax1, ay1, ax2, ay2 = boite_a
    bx1, by1, bx2, by2 = boite_b
    return not (ax2 < bx1 or bx2 < ax1 or ay2 < by1 or by2 < ay1)


def analyser(detections):
    """Retourne (nb_vehicules, nb_pietons, nb_conflits).

    Un conflit = un piéton dont la boîte chevauche celle d'un véhicule
    (situation à risque sur la route).
    """
    vehicules = [boite for etiquette, _, boite in detections
                 if etiquette in config.CLASSES_VEHICULES]
    pietons = [boite for etiquette, _, boite in detections
               if etiquette in config.CLASSES_PIETONS]

    conflits = 0
    for pieton in pietons:
        for vehicule in vehicules:
            if se_chevauchent(pieton, vehicule):
                conflits += 1
    return len(vehicules), len(pietons), conflits
