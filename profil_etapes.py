"""Mesure le temps de chaque étape de la chaîne (en séquentiel, une seule caméra).

Sert à comprendre POURQUOI le gain plafonne : si la lecture vidéo prend une grande
part du temps, c'est elle qui limite l'accélération, pas YOLO.

Usage : python profil_etapes.py --images 40
Charge : variable d'environnement CHARGE (yolo par défaut), comme les autres scripts.
"""
import argparse
import time

import config
from analyse import analyser
from camera import capturer_image
from detecteur import detecter


def main():
    parseur = argparse.ArgumentParser(description="Temps par étape de la chaîne")
    parseur.add_argument("--images", type=int, default=40)
    parseur.add_argument("--camera", type=int, default=0)
    args = parseur.parse_args()

    detecter(capturer_image(args.camera, 0))      # préchauffage : charge le modèle (non compté)

    t_lecture = t_detection = t_analyse = 0.0
    for num_image in range(args.images):
        t0 = time.perf_counter()
        image = capturer_image(args.camera, num_image)
        t1 = time.perf_counter()
        detections = detecter(image)
        t2 = time.perf_counter()
        analyser(detections)
        t3 = time.perf_counter()
        t_lecture += t1 - t0
        t_detection += t2 - t1
        t_analyse += t3 - t2

    total = t_lecture + t_detection + t_analyse
    print(f"Charge = {config.CHARGE}, {args.images} images, caméra {args.camera}")
    print(f"{'Étape':<26}{'ms / image':>11}{'Part':>8}") 
    """L'en-tête. Les formats règlent l'alignement """

    for nom, t in (("Lecture vidéo (OpenCV)", t_lecture),
                   ("Détection", t_detection),
                   ("Analyse (Python pur)", t_analyse)):
        print(f"{nom:<26}{1000 * t / args.images:>11.1f}{100 * t / total:>7.0f}%")
        """Expression	                                    Calcul	                                                                           Sens
            1000 * t / args.images	                   t est en secondes. On divise par le nombre d'images, puis on multiplie par 1000	     millisecondes par image
            100 * t / total	                            la part de cette étape dans le total	                                              pourcentage"""

if __name__ == "__main__":
    main()
