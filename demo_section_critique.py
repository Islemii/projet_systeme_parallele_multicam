"""Démonstration : situation de compétition (race condition) et verrou.

4 threads ajoutent chacun 2000 fois 1 à un compteur partagé. Résultat attendu : 8000.
La mise à jour 'compteur = compteur + 1' est découpée en lecture puis écriture ;
time.sleep(0) donne la main à un autre thread entre les deux, pour rendre le
problème visible à coup sûr (dans un vrai programme, il apparaît de façon aléatoire).

Usage : python demo_section_critique.py
"""
import threading
import time

NB_THREADS = 4
NB_INCREMENTS = 2000

compteur = 0
verrou = threading.Lock()


def mise_a_jour():
    """compteur = compteur + 1, en deux étapes."""
    global compteur
    valeur = compteur            # 1) lecture
    time.sleep(0)                # un autre thread peut passer ici
    compteur = valeur + 1        # 2) écriture (écrase ce qu'un autre a écrit entre-temps)


def travail(avec_verrou):
    for _ in range(NB_INCREMENTS):
        if avec_verrou:
            with verrou:         # section critique : lecture + écriture sans interruption
                mise_a_jour()
        else:
            mise_a_jour()


def essayer(avec_verrou):
    global compteur
    compteur = 0
    threads = [threading.Thread(target=travail, args=(avec_verrou,)) for _ in range(NB_THREADS)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    etiquette = "AVEC verrou" if avec_verrou else "SANS verrou"
    print(f"{etiquette} : attendu {NB_THREADS * NB_INCREMENTS}, obtenu {compteur}")


if __name__ == "__main__":
    essayer(avec_verrou=False)
    essayer(avec_verrou=True)
