"""Fonctions d'échange de messages sur une socket TCP.

TCP est un flux d'octets : un seul recv() peut ne rendre qu'un morceau du
message (une image fait ~230 Ko). Chaque message est donc précédé de sa taille
(4 octets), et on lit jusqu'à avoir reçu tous les octets annoncés.

Remarque : pickle ne doit être utilisé que entre programmes de confiance
(ici client et serveur du projet, en local).
"""
import pickle
import struct


def envoyer_message(sock, objet):
    """Sérialise 'objet' et l'envoie précédé de sa taille."""
    donnees = pickle.dumps(objet)
    sock.sendall(struct.pack(">I", len(donnees)) + donnees)


def _recevoir_octets(sock, nombre):
    """Lit exactement 'nombre' octets, ou retourne None si la connexion est fermée."""
    donnees = bytearray()
    while len(donnees) < nombre:
        morceau = sock.recv(nombre - len(donnees))
        if not morceau:
            return None
        donnees.extend(morceau)
    return bytes(donnees)


def recevoir_message(sock):
    """Reçoit un objet envoyé par envoyer_message(), ou None si l'autre côté a fermé."""
    entete = _recevoir_octets(sock, 4)
    if entete is None:
        return None
    taille = struct.unpack(">I", entete)[0]
    donnees = _recevoir_octets(sock, taille)
    return None if donnees is None else pickle.loads(donnees)

"""TCP est un flux d'octets : un recv peut ne rendre qu'un morceau de l'image. 
Mon protocole envoie donc 4 octets de taille puis les données sérialisées avec pickle.
Côté réception, je lis d'abord la taille, puis je boucle sur recv en ne demandant que
les octets manquants, jusqu'à avoir tout reçu. Si l'autre côté ferme la connexion, la fonction rend None.
 pickle n'est sûr qu'entre programmes de confiance"""