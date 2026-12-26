"""Génération d'un diagramme Graphviz pour une chaîne de Markov ou un MDP."""

from fractions import Fraction
from html import escape
from pathlib import Path
import shutil
import subprocess

# Une couleur par action (la même action garde la même couleur partout).
PALETTE = [
    "#1f77b4", "#d62728", "#2ca02c", "#9467bd",
    "#ff7f0e", "#17becf", "#8c564b", "#e377c2",
]
NO_ACTION_COLOR = "#333333"
STATE_FILL = "#eef3fb"
STATE_BORDER = "#2b3a55"
REWARD_COLOR = "#b8860b"


def _dot_string(value):
    """Quote a string safely for a DOT quoted string."""
    value = str(value).replace("\\", "\\\\").replace('"', '\\"')
    value = value.replace("\n", "\\n")
    return f'"{value}"'


def _probability_label(value, color):
    """Return an HTML-like label: integer, or exact fraction stacked vertically."""
    fraction = Fraction(value)
    if fraction.denominator == 1:
        return f'<<FONT COLOR="{color}">{fraction.numerator}</FONT>>'
    return (
        f'<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="1" '
        f'COLOR="{color}">'
        f'<TR><TD><FONT COLOR="{color}">{fraction.numerator}</FONT></TD></TR><HR/>'
        f'<TR><TD><FONT COLOR="{color}">{fraction.denominator}</FONT></TD></TR>'
        f'</TABLE>>'
    )


def _state_label(state, reward):
    """Nom de l'état, avec son reward en dessous s'il existe."""
    name = escape(str(state))
    if reward is None:
        return f"<{name}>"
    return (
        f'<{name}<BR/><FONT POINT-SIZE="13" COLOR="{REWARD_COLOR}">'
        f'<B>r = {reward}</B></FONT>>'
    )


def _action_colors(mdp):
    names = []
    declared = list(mdp.actions)
    used = [a for acts in mdp.transitions.values() for a in acts]
    for name in declared + used:
        if name.strip() and name not in names:
            names.append(name)
    return {name: PALETTE[i % len(PALETTE)] for i, name in enumerate(names)}


def _state_names(mdp):
    """Noms des états (mdp.etats est une liste de tuples (nom, reward))."""
    return [name for name, _ in mdp.etats]


def _validate(mdp):
    if not mdp.etats:
        raise ValueError("Le modèle ne déclare aucun état.")
    known = set(_state_names(mdp))
    for state, actions in mdp.transitions.items():
        if state not in known:
            raise ValueError(f"État de départ non déclaré : {state}")
        for destinations, _ in actions.values():
            for destination in destinations:
                if destination not in known:
                    raise ValueError(f"État d'arrivée non déclaré : {destination}")


def _merge_destinations(destinations, weights):
    """Normalise les poids en probabilités exactes, somme celles qui vont vers
    une même destination et retire les probabilités nulles."""
    total = sum(weights)
    merged = {}
    for destination, weight in zip(destinations, weights):
        merged[destination] = merged.get(destination, 0) + Fraction(weight, total)
    return [(d, p) for d, p in merged.items() if p > 0]


def build_dot(mdp):
    """Build DOT text from MDP.etats and MDP.transitions."""
    _validate(mdp)

    colors = _action_colors(mdp)
    names = _state_names(mdp)
    # Les rewards ne sont affichés que si le modèle en déclare (Statesreward).
    rewards = dict(mdp.etats) if getattr(mdp, "whatis", False) else {}
    state_ids = {}
    for index, state in enumerate(names):
        state_ids.setdefault(state, f"state_{index}")

    lines = [
        "digraph MDP {",
        '  graph [rankdir=LR, nodesep=0.6, ranksep=0.9, splines=true, '
        'pad=0.3, bgcolor="white"];',
        f'  node [fontname="Helvetica,Arial,sans-serif", fontsize=18, '
        f'color="{STATE_BORDER}"];',
        '  edge [fontname="Helvetica,Arial,sans-serif", fontsize=14, '
        'penwidth=1.3, arrowsize=0.8];',
        "",
    ]

    # Le premier état déclaré est l'état initial.
    lines.append(
        '  initial_marker [label="", shape=point, width=0.08, height=0.08, '
        f'color="{STATE_BORDER}"];'
    )
    lines.append(
        f'  initial_marker -> {state_ids[names[0]]} '
        f'[color="{STATE_BORDER}", penwidth=1.6];'
    )
    lines.append("  { rank=min; initial_marker; }")
    lines.append("")

    for state, state_id in state_ids.items():
        lines.append(
            f'  {state_id} [label={_state_label(state, rewards.get(state))}, '
            'shape=circle, fixedsize=true, width=0.85, height=0.85, '
            f'style=filled, fillcolor="{STATE_FILL}", penwidth=1.8];'
        )
    lines.append("")

    for state_index, (state, actions) in enumerate(mdp.transitions.items()):
        source_id = state_ids[state]
        for action_index, (action, (destinations, weights)) in enumerate(
            actions.items()
        ):
            has_action = bool(action.strip())
            color = colors[action] if has_action else NO_ACTION_COLOR

            if has_action:
                # Petit nœud d'action : état --action--> • --proba--> état
                edge_source = f"action_{state_index}_{action_index}"
                lines.append(
                    f'  {edge_source} [label="", shape=circle, width=0.12, '
                    f'height=0.12, fixedsize=true, style=filled, '
                    f'fillcolor="{color}", color="{color}"];'
                )
                lines.append(
                    f'  {source_id} -> {edge_source} '
                    f'[label={_dot_string(action)}, color="{color}", '
                    f'fontcolor="{color}", arrowhead=none];'
                )
            else:
                edge_source = source_id

            for destination, probability in _merge_destinations(
                destinations, weights
            ):
                lines.append(
                    f'  {edge_source} -> {state_ids[destination]} '
                    f'[label={_probability_label(probability, color)}, '
                    f'color="{color}"];'
                )

    lines.append("}")
    return "\n".join(lines) + "\n"


def render_mdp(mdp, output_stem=None):
    """Write DOT, SVG and PNG files using Graphviz's dot renderer."""
    dot = shutil.which("dot")
    if dot is None:
        raise RuntimeError(
            "Graphviz dot est introuvable. Installe Graphviz et ajoute dot au PATH."
        )

    if output_stem is None:
        output_stem = Path(__file__).with_name("modele_mdp")
    else:
        output_stem = Path(output_stem)

    dot_path = output_stem.with_suffix(".dot")
    svg_path = output_stem.with_suffix(".svg")
    png_path = output_stem.with_suffix(".png")
    dot_path.write_text(build_dot(mdp), encoding="utf-8")

    for output_path, fmt, extra in (
        (svg_path, "svg", []),
        (png_path, "png", ["-Gdpi=200"]),
    ):
        try:
            subprocess.run(
                [dot, f"-T{fmt}", *extra, str(dot_path), "-o", str(output_path)],
                check=True,
                capture_output=True,
                text=True,
            )
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"Graphviz a échoué :\n{exc.stderr}") from exc

    return dot_path, svg_path, png_path
