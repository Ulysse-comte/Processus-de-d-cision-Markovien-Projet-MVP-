"""Parse un fichier de modèle MC/MDP et produit son diagramme Graphviz.

Structure du modèle (identique à celle du camarade) :
    model.etats        : liste de tuples (nom, reward)
    model.whatis       : True si les états ont un reward (Statesreward), sinon False
    model.actions      : liste des noms d'actions déclarées
    model.transitions  : {départ: {action: [destinations, poids]}}
                         (action " " = transition sans action, poids = entiers bruts)
"""

import sys

from antlr4 import *
from gramLexer import gramLexer
from gramListener import gramListener
from gramParser import gramParser

from graphviz_model import render_mdp


class MDP(gramListener):
    """Collecte les états, actions et transitions de l'arbre ANTLR."""

    def __init__(self):
        self.transitions = {}
        self.etats = []
        self.whatis = False
        self.actions = []
        self.warnings = []
        self.syntax_errors = 0

    def _add_transition(self, source, action, destinations, weights):
        if sum(weights) <= 0:
            raise ValueError("La somme des poids d'une transition doit être positive.")
        by_action = self.transitions.setdefault(source, {})
        if action in by_action:
            label = action.strip() or "sans action"
            self.warnings.append(
                f"transition redéfinie pour {source} ({label}) : la dernière l'emporte"
            )
        by_action[action] = [destinations, weights]

    def enterStatesreward(self, ctx):
        self.etats = [(str(x), int(str(y))) for x, y in zip(ctx.ID(), ctx.INT())]
        self.whatis = True

    def enterStatesnoreward(self, ctx):
        self.etats = [(str(x), 0) for x in ctx.ID()]
        self.whatis = False

    def enterDefactions(self, ctx):
        self.actions = [str(x) for x in ctx.ID()]

    def enterTransact(self, ctx):
        ids = [str(x) for x in ctx.ID()]
        source, action, destinations = ids[0], ids[1], ids[2:]
        weights = [int(str(x)) for x in ctx.INT()]
        self._add_transition(source, action, destinations, weights)

    def enterTransnoact(self, ctx):
        ids = [str(x) for x in ctx.ID()]
        source, destinations = ids[0], ids[1:]
        weights = [int(str(x)) for x in ctx.INT()]
        self._add_transition(source, " ", destinations, weights)


def parse_stream(stream):
    """Parse an ANTLR character stream and return an MDP model."""
    lexer = gramLexer(stream)
    parser = gramParser(CommonTokenStream(lexer))
    tree = parser.program()
    model = MDP()
    model.syntax_errors = parser.getNumberOfSyntaxErrors()
    ParseTreeWalker().walk(model, tree)
    return model


def parse_file(path):
    """Parse a .mdp file; used by the notebook and by local scripts."""
    return parse_stream(FileStream(str(path), encoding="utf-8"))


def _model_warnings(model):
    warnings = list(model.warnings)

    names = [name for name, _ in model.etats]
    duplicates = sorted({s for s in names if names.count(s) > 1})
    if duplicates:
        warnings.append("états déclarés plusieurs fois : " + ", ".join(duplicates))

    used_actions = {
        action
        for actions in model.transitions.values()
        for action in actions
        if action.strip()
    }
    undeclared_actions = sorted(used_actions - set(model.actions))
    if undeclared_actions:
        warnings.append(
            "actions utilisées mais non déclarées : " + ", ".join(undeclared_actions)
        )

    all_actions = [a for acts in model.transitions.values() for a in acts]
    if any(a.strip() for a in all_actions) and any(not a.strip() for a in all_actions):
        warnings.append("mélange de transitions avec et sans action")

    return warnings


def main():
    # Le fichier de modèle est lu sur l'entrée standard (UTF-8).
    # Argument optionnel : préfixe des fichiers de sortie (ex. "sortie/mon_modele").
    model = parse_stream(StdinStream(encoding="utf-8"))
    if model.syntax_errors:
        sys.exit(
            f"Erreur : {model.syntax_errors} erreur(s) de syntaxe dans le fichier .mdp "
            "(voir les messages ci-dessus)."
        )
    for warning in _model_warnings(model):
        print(f"Attention : {warning}.")

    print(f"markov.etats : {model.etats}")
    print(f"markov.actions : {model.actions}")
    print(f"markov.transitions : {model.transitions}")

    output_stem = sys.argv[1] if len(sys.argv) > 1 else None
    try:
        dot_path, svg_path, png_path = render_mdp(model, output_stem)
    except (ValueError, RuntimeError) as exc:
        sys.exit(f"Erreur : {exc}")

    print(f"Source Graphviz : {dot_path}")
    print(f"Diagramme SVG : {svg_path}")
    print(f"Diagramme PNG : {png_path}")


if __name__ == "__main__":
    main()
