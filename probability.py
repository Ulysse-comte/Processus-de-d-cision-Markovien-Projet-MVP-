import sys
from mdp import MDP
import argparse
from fractions import Fraction
from antlr4 import StdinStream
from mdp import parse_stream
from utils import *
import ast
import copy

def proba(chaine, B, max_iter, index, nombre_iter, etats_possibles):
    etat_courant = chaine.etats[index][0]
    if nombre_iter == max_iter:
        return 0
    if etat_courant not in etats_possibles:
        return 0
    s = 0
    poids_transitions = chaine.transitions[etat_courant][' '][1]
    transitions = chaine.transitions[etat_courant][' '][0]
    total = somme(poids_transitions)
    for fils in intersection(transitions, etats_possibles):
        indice_fils = transitions.index(fils)
        poids_fils = poids_transitions[indice_fils]
        p = poids_fils/total
        if fils in B:
            s += p
        else:
            s += p*proba(chaine, B, max_iter, get_index_etat(chaine,fils), nombre_iter+1, etats_possibles)
    return s

def proba_MDP(mdp, B, max_iter, index, nombre_iter, etats_possibles, adversaire):
    chaine = mdp_vers_mc(mdp, adversaire)
    return proba(chaine,B, max_iter, index, nombre_iter, etats_possibles)

def demander(question):
    """Pose une question au clavier, même si stdin est redirigé vers le fichier .mdp."""
    with open("/dev/tty") as tty:
        print(question, end="", flush=True)
        return tty.readline().strip()

def parse_adversaire(texte, chaine):
    """'[('S0','a'),('S1','b')]' -> {'S0': 'a', 'S1': 'b'} (avec vérifications)."""
    format_attendu = "format invalide, attendu : [('S0', 'a'), ('S1', 'b')]"
    try:
        brut = ast.literal_eval(texte.strip())
    except (ValueError, SyntaxError):
        raise ValueError(format_attendu)
    if not isinstance(brut, (list, tuple)) or not all(
        isinstance(c, (list, tuple)) and len(c) == 2 and all(isinstance(x, str) for x in c)
        for c in brut
    ):
        raise ValueError(format_attendu)

    adversaire = {}
    for etat, action in brut:
        if etat in adversaire:
            raise ValueError(f"l'état {etat} apparaît plusieurs fois")
        if etat not in chaine.transitions:
            raise ValueError(f"l'état {etat} n'a pas de transitions")
        if action not in chaine.transitions[etat]:
            possibles = [a for a in chaine.transitions[etat] if a.strip()]
            raise ValueError(f"action '{action}' impossible en {etat} "
                             f"(possibles : {', '.join(possibles)})")
        adversaire[etat] = action

    # Les états sans choix (une seule transition sans action) sont complétés
    # automatiquement ; tous les autres doivent avoir une action, y compris ceux de B.
    for etat, actions in chaine.transitions.items():
        if etat in adversaire:
            continue
        if list(actions) == [' ']:
            adversaire[etat] = ' '
        else:
            raise ValueError(f"il manque une action pour l'état {etat}")
    return adversaire


def main():
    model = parse_stream(StdinStream(encoding="utf-8"))
    if model.syntax_errors:
        sys.exit("Erreur : le fichier .mdp contient des erreurs de syntaxe (voir ci-dessus).")

    noms_etats = [nom for nom, _ in model.etats]
    est_mdp = any(a != ' ' for acts in model.transitions.values() for a in acts)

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

    # Adversaire positionnel (MDP uniquement)
    adversaire = None
    if est_mdp:
        print("\nLe modèle est un MDP : choisis un adversaire positionnel.")
        for etat, actions in model.transitions.items():
            choix = [a for a in actions if a.strip()]
            if choix:                                   # plus de "and etat not in B"
                print(f"  {etat} : {', '.join(choix)}")
        while True:
            texte = demander("Adversaire, de la forme [('S0','a'),('S1','b'),...] : ")
            try:
                adversaire = parse_adversaire(texte, model)      # plus de paramètre B
                break
            except ValueError as erreur:
                print(f"Erreur : {erreur}")

    etats_possibles = set(noms_etats)
    if noms_etats[0] in B:                       # l'état initial est déjà dans B
        resultat = 1
    elif est_mdp:
        resultat = proba_MDP(model, B, max_iter, 0, 0, etats_possibles, adversaire)
    else:
        resultat = proba(model, B, max_iter, 0, 0, etats_possibles)

    print(f"\nProbabilité d'atteindre B = {B} depuis {noms_etats[0]} "
          f"en au plus {max_iter} pas : {resultat} ≈ {float(resultat)}")
    if adversaire is not None:
        print(f"Adversaire utilisé : {adversaire}")


if __name__ == "__main__":
    main()