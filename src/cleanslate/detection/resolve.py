"""Pick one color per cell (and per row) from a list of findings.

The report keeps every finding. When several apply to one cell, the color
highest in the precedence list wins. Row-level findings (duplicates) have no
column, so they are reported separately and never compete with cell colors.
"""

from collections.abc import Iterable, Sequence

from cleanslate.detection.models import Anomaly, Color, color_of

CELL_COLOR_PRECEDENCE = (Color.RED, Color.BLUE, Color.ORANGE, Color.YELLOW)


def cell_colors(
    anomalies: Iterable[Anomaly],
    precedence: Sequence[Color] = CELL_COLOR_PRECEDENCE,
) -> dict[tuple[str, int, int], Color]:
    """Winning color per (sheet, grid_row, grid_col)."""
    rank = {color: i for i, color in enumerate(precedence)}
    winners: dict[tuple[str, int, int], Color] = {}
    for a in anomalies:
        if a.grid_col is None:
            continue
        color = color_of(a.kind)
        if color not in rank:
            continue
        key = (a.sheet, a.grid_row, a.grid_col)
        current = winners.get(key)
        if current is None or rank[color] < rank[current]:
            winners[key] = color
    return winners


def row_colors(anomalies: Iterable[Anomaly]) -> dict[tuple[str, int], Color]:
    """Color per (sheet, grid_row) for row-level findings."""
    return {
        (a.sheet, a.grid_row): color_of(a.kind) for a in anomalies if a.grid_col is None
    }
