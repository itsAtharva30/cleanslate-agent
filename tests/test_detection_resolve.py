from cleanslate.detection.models import Anomaly, AnomalyKind, Color, Confidence
from cleanslate.detection.resolve import cell_colors, row_colors


def cell(kind, row=5, col=1, sheet="Orders"):
    return Anomaly(
        sheet=sheet,
        grid_row=row,
        grid_col=col,
        kind=kind,
        rule="test_rule",
        reason="test reason",
        confidence=Confidence.HIGH,
    )


def row_level(kind=AnomalyKind.EXACT_DUPLICATE, row=20):
    return Anomaly(
        sheet="Orders",
        grid_row=row,
        kind=kind,
        rule="test_rule",
        reason="test reason",
        related_grid_row=2,
        confidence=Confidence.HIGH,
    )


def test_single_finding_keeps_its_color():
    found = [cell(AnomalyKind.MISSING_VALUE)]
    assert cell_colors(found) == {("Orders", 5, 1): Color.BLUE}


def test_red_beats_yellow():
    found = [cell(AnomalyKind.MESSY_TEXT), cell(AnomalyKind.INVALID_EMAIL)]
    assert cell_colors(found) == {("Orders", 5, 1): Color.RED}


def test_orange_beats_yellow():
    found = [cell(AnomalyKind.MESSY_TEXT), cell(AnomalyKind.OUTLIER_VALUE)]
    assert cell_colors(found) == {("Orders", 5, 1): Color.ORANGE}


def test_custom_precedence_changes_the_winner():
    found = [cell(AnomalyKind.MESSY_TEXT), cell(AnomalyKind.INVALID_EMAIL)]
    winners = cell_colors(found, precedence=(Color.YELLOW, Color.RED))
    assert winners == {("Orders", 5, 1): Color.YELLOW}


def test_different_cells_are_independent():
    found = [
        cell(AnomalyKind.INVALID_EMAIL, row=5),
        cell(AnomalyKind.MESSY_TEXT, row=6),
        cell(AnomalyKind.MESSY_TEXT, row=5, sheet="Other"),
    ]
    assert cell_colors(found) == {
        ("Orders", 5, 1): Color.RED,
        ("Orders", 6, 1): Color.YELLOW,
        ("Other", 5, 1): Color.YELLOW,
    }


def test_row_level_findings_are_not_cell_colors():
    assert cell_colors([row_level()]) == {}


def test_row_colors_are_purple_for_both_duplicate_kinds():
    found = [
        row_level(AnomalyKind.EXACT_DUPLICATE, row=20),
        row_level(AnomalyKind.NEAR_DUPLICATE, row=21),
        cell(AnomalyKind.INVALID_EMAIL),
    ]
    assert row_colors(found) == {
        ("Orders", 20): Color.PURPLE,
        ("Orders", 21): Color.PURPLE,
    }
