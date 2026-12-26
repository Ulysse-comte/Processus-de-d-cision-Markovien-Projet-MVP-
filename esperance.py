import sys
from mdp import MDP
import argparse
from fractions import Fraction
from antlr4 import StdinStream
from mdp import parse_stream
from utils import *

          
def esperance_iterative(chaine, B, max_iter, index, nombre_iter, etats_possibles, reward_chemin=0):
    etat_courant = chaine.etats[index][0]
    if nombre_iter == max_iter:
        return 0
    if etat_courant not in etats_possibles:
        return 0
    s = 0
    reward_pere = chaine.etats[index][1]
    poids_transitions = chaine.transitions[etat_courant][' '][1]
    transitions = chaine.transitions[etat_courant][' '][0]
    for fils in intersection(transitions, etats_possibles):
        indice_fils = transitions.index(fils)
        poids_fils = poids_transitions[indice_fils]
        proba = poids_fils/(somme(poids_transitions))
        if fils == etat_courant:
            s += proba*esperance_iterative(chaine, B, max_iter, get_index_etat(chaine,fils), nombre_iter+1, etats_possibles, reward_chemin)
            continue
        reward_sortie = reward_chemin + reward_pere
        if fils in B:
            s += proba*reward_sortie
        else:
            s += proba*esperance_iterative(chaine, B, max_iter, get_index_etat(chaine,fils), nombre_iter+1, etats_possibles, reward_sortie)
    return s


def demander(question):
    """Pose une question au clavier, même si stdin est redirigé vers le fichier .mdp."""
    with open("/dev/tty") as tty:
        print(question, end="", flush=True)
        return tty.readline().strip()


def main():
    model = parse_stream(StdinStream(encoding="utf-8"))
    if model.syntax_errors:
        sys.exit("Erreur : le fichier .mdp contient des erreurs de syntaxe (voir ci-dessus).")

    noms_etats = [nom for nom, _ in model.etats]

    if any(a != ' ' for acts in model.transitions.values() for a in acts):
        sys.exit("Erreur : ce calcul ne gère que les chaînes de Markov (sans actions).")

    # B
    print(f"États disponibles : {', '.join(noms_etats)}")
    B = demander("Donne B (états séparés par des espaces ou des virgules) : ")
    B = B.replace(",", " ").split()
    inconnus = [s for s in B if s not in noms_etats]
    if inconnus:
        sys.exit(f"Erreur : états inconnus dans B : {', '.join(inconnus)}")

    # max_iter
    try:
        max_iter = int(demander("Donne max_iter (entier) : "))
    except ValueError:
        sys.exit("Erreur : max_iter doit être un entier.")

    resultat = esperance_iterative(
        model, B, max_iter, 0, 0, set(noms_etats))
    
    print(f"Espérance (B = {B}, max_iter = {max_iter}) : "
          f"{resultat} ≈ {float(resultat)}")


if __name__ == "__main__":
    main()