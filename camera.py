"""Acquisition des images.

On dispose d'UN SEUL fichier vidéo. Pour simuler N caméras, chaque caméra lit la
même vidéo mais à un endroit différent :

    image numéro i de la caméra c  =  image (DECALAGE * c + i) de la vidéo

Exemple avec DECALAGE = 30 : la caméra 0 commence à l'image 0, la caméra 1 à
l'image 30, la caméra 2 à l'image 60, etc. Les caméras voient donc des images
différentes. Si la fin de la vidéo est dépassée, on repart du début.
"""
import cv2

import config

DECALAGE = 30   # nombre d'images d'écart entre deux caméras consécutives


def capturer_image(num_camera, num_image):
    """Retourne l'image 'num_image' de la caméra 'num_camera' (tableau numpy BGR).

    On ouvre la vidéo à chaque appel : c'est un peu plus lent, mais il n'y a aucun
    objet partagé, donc la fonction s'utilise telle quelle avec des threads ou des
    processus.
    """
    capture = cv2.VideoCapture(config.FICHIER_VIDEO)
    if not capture.isOpened():
        raise FileNotFoundError(f"Vidéo introuvable : {config.FICHIER_VIDEO}")

    nb_total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    capture.set(cv2.CAP_PROP_POS_FRAMES, (DECALAGE * num_camera + num_image) % nb_total)
    """Exemple avec une vidéo de 900 images, caméra 2, image numéro 10 : (30 × 2 + 10) % 900 = 70. (%900= modulo(900) pour rester dans la video commen une boucle)
      Le lecteur se place sur l'image 70.
    """
    ok, image = capture.read()
    capture.release()
    if not ok:
        raise RuntimeError(f"Lecture impossible dans {config.FICHIER_VIDEO}")
    return cv2.resize(image, (config.LARGEUR, config.HAUTEUR))
