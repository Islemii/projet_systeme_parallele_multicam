"""Traitement d'UNE caméra : la tâche commune aux trois modes.

Pour chaque image :  vidéo -> YOLO -> analyse Python pur -> totaux partagés.
Les trois modes (séquentiel, threads, processus) appellent exactement cette
fonction : seule la façon de l'exécuter change.
"""
from analyse import analyser
from camera import capturer_image
from detecteur import detecter


def traiter_camera(num_camera, nb_images, compteurs):
    """Traite 'nb_images' images de la caméra et retourne son nombre de détections."""
    total = 0
    for num_image in range(nb_images):
        image = capturer_image(num_camera, num_image)    # lecture + décodage de la vidéo
        detections = detecter(image)                     # YOLO (libère le GIL)
        vehicules, pietons, conflits = analyser(detections)   # Python pur (garde le GIL)
        compteurs.ajouter(vehicules, pietons, conflits)  # section critique
        total += len(detections)
    return total
