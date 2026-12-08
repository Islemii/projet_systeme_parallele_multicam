"""Résumé statistique et enregistrement CSV des mesures (partagé par les deux comparatifs)."""
import csv
import os
import statistics


def resumer(mesures):
    """mesures : {mode: [durées]}. Retourne [(mode, médiane, écart type, accélération)].

    L'accélération compare la médiane du mode à celle du mode séquentiel.
    """
    reference = statistics.median(mesures["sequentiel"])
    lignes = []
    for mode, durees in mesures.items():
        mediane = statistics.median(durees)
        lignes.append((mode, mediane, statistics.pstdev(durees), reference / mediane))
    return lignes

    """ pstdev(durees) : écart type : à quel point les répétitions varient
        l'accélération= reference / mediane  =  medianesequentiel / medianemode
    """

def afficher(lignes, nb_repetitions):
    print(f"\n{'Mode':<12}{'Médiane (s)':>12}{'Écart type':>12}{'Accélération':>14}"
          f"   ({nb_repetitions} répétitions)")
    for mode, mediane, ecart, acceleration in lignes:
        print(f"{mode:<12}{mediane:>12.2f}{ecart:>12.2f}{acceleration:>13.2f}x")


def enregistrer(chemin, mesures):
    """Écrit une ligne par mesure : repetition, mode, temps_s."""
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.writer(f)
        ecrivain.writerow(["repetition", "mode", "temps_s"])
        for mode, durees in mesures.items():
            for numero, duree in enumerate(durees, start=1):
                ecrivain.writerow([numero, mode, f"{duree:.3f}"])
    print(f"\nMesures enregistrées dans {chemin}")
