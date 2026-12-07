"""Client = une caméra : lit des images de la vidéo, les envoie au serveur, reçoit les détections.

Usage : python client.py --camera 0
(le serveur doit être lancé avant : python serveur.py)
"""
import argparse
import socket
import time

import config
from camera import capturer_image
from reseau import envoyer_message, recevoir_message


def executer_client(num_camera, nb_images, hote=config.HOTE, port=config.PORT):
    """Envoie 'nb_images' images au serveur et retourne le total de détections reçues."""
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.connect((hote, port))
    total = 0
    try:
        for num_image in range(nb_images):
            image = capturer_image(num_camera, num_image)
            envoyer_message(client, {"camera": num_camera, "image": image})
            detections = recevoir_message(client)
            if detections is None:
                raise ConnectionError("Le serveur a fermé la connexion")
            total += len(detections)
    finally:
        client.close()
    return total


if __name__ == "__main__":
    parseur = argparse.ArgumentParser(description="Client caméra")
    parseur.add_argument("--camera", type=int, default=0)
    parseur.add_argument("--images", type=int, default=config.NB_IMAGES)
    parseur.add_argument("--hote", default=config.HOTE)
    parseur.add_argument("--port", type=int, default=config.PORT)
    arguments = parseur.parse_args()

    debut = time.time()
    total = executer_client(arguments.camera, arguments.images, arguments.hote, arguments.port)
    print(f"Caméra {arguments.camera} : {total} détections en {time.time() - debut:.2f} s")
