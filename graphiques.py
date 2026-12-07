"""Génère les graphiques des résultats à partir de resultats/bilan_global.csv.

Usage : python graphiques.py
Produit dans resultats/ :
  - graphique_acceleration.png : accélération (threads vs processus) par scénario
  - graphique_temps.png        : temps médian (avec écart type) de chaque mode

Nécessite matplotlib :  pip install matplotlib
"""
import csv
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")          # pas de fenêtre : on écrit seulement des fichiers PNG
import matplotlib.pyplot as plt

DOSSIER = "resultats"
ENTREE = os.path.join(DOSSIER, "bilan_global.csv")
COULEURS = {"sequentiel": "#94A3B8", "threads": "#0EA5E9", "processus": "#F59E0B"}
MODES = ["sequentiel", "threads", "processus"]
NOMS = {"sequentiel": "Séquentiel", "threads": "Threads", "processus": "Processus"}


def lire():
    """Retourne {scénario: {mode: (médiane, écart type, accélération)}}."""
    donnees = defaultdict(dict)
    with open(ENTREE, encoding="utf-8") as f:
        for ligne in csv.DictReader(f):
            donnees[ligne["scenario"]][ligne["mode"]] = (
                float(ligne["mediane_s"]), float(ligne["ecart_type_s"]),
                float(ligne["acceleration"]))
    return donnees


def etiquette(scenario):
    """local_yolo_4cam_40img -> 'local\\nyolo 4cam 40img'."""
    morceaux = scenario.split("_")
    return morceaux[0] + "\n" + " ".join(morceaux[1:])


def graphique_acceleration(donnees, sortie):
    scenarios = sorted(donnees)
    x = range(len(scenarios))
    largeur = 0.38
    fig, ax = plt.subplots(figsize=(max(9, 1.5 * len(scenarios)), 5.5))
    for decalage, mode in ((-largeur / 2, "threads"), (largeur / 2, "processus")):
        valeurs = [donnees[s][mode][2] for s in scenarios]
        barres = ax.bar([i + decalage for i in x], valeurs, largeur,
                        label=NOMS[mode], color=COULEURS[mode])
        for barre, v in zip(barres, valeurs):
            ax.text(barre.get_x() + barre.get_width() / 2, v + 0.05, f"{v:.2f}x",
                    ha="center", va="bottom", fontsize=8,
                    bbox=dict(facecolor="white", edgecolor="none", pad=1))
    ax.axhline(1, color="#64748B", linestyle="--", linewidth=1, label="Séquentiel (1x)")
    ax.set_xticks(list(x))
    ax.set_xticklabels([etiquette(s) for s in scenarios], fontsize=8)
    ax.set_ylabel("Accélération (temps séquentiel / temps du mode)")
    ax.set_title("Accélération par rapport au séquentiel")
    ax.legend()
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(sortie, dpi=200)
    plt.close(fig)


def graphique_temps(donnees, sortie):
    scenarios = sorted(donnees)
    x = range(len(scenarios))
    largeur = 0.27
    fig, ax = plt.subplots(figsize=(max(9, 1.5 * len(scenarios)), 5.5))
    for k, mode in enumerate(MODES):
        ax.bar([i + (k - 1) * largeur for i in x],
               [donnees[s][mode][0] for s in scenarios], largeur,
               yerr=[donnees[s][mode][1] for s in scenarios], capsize=3,
               label=NOMS[mode], color=COULEURS[mode])
    ax.set_xticks(list(x))
    ax.set_xticklabels([etiquette(s) for s in scenarios], fontsize=8)
    ax.set_ylabel("Temps médian (s), barre d'erreur = écart type")
    ax.set_title("Temps d'exécution par scénario et par mode")
    ax.legend()
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(sortie, dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    if not os.path.exists(ENTREE):
        raise SystemExit(f"{ENTREE} introuvable : lancez d'abord python bilan.py")
    donnees = lire()
    graphique_acceleration(donnees, os.path.join(DOSSIER, "graphique_acceleration.png"))
    graphique_temps(donnees, os.path.join(DOSSIER, "graphique_temps.png"))
    print("Graphiques écrits dans", DOSSIER)
