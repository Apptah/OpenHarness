"""Tests for partial per-hunk apply (OpenCowork #11 T4 OH side)."""

from __future__ import annotations

from openharness.tools.partial_apply import apply_selected_hunks, count_hunks


def _lines(*rows: str) -> str:
    """Join rows into newline-terminated text."""
    return "".join(row + "\n" for row in rows)


def test_accept_all_equals_updated() -> None:
    original = _lines("a", "b", "c")
    updated = _lines("A", "b", "C")
    n = count_hunks(original, updated)
    assert apply_selected_hunks(original, updated, range(n)) == updated


def test_reject_all_equals_original() -> None:
    original = _lines("a", "b", "c")
    updated = _lines("A", "b", "C")
    assert apply_selected_hunks(original, updated, []) == original


def test_two_independent_hunks_select_one_each() -> None:
    # Two changes far enough apart (>2*context) to be separate hunks.
    original = _lines("l1", "l2", "l3", "l4", "l5", "l6", "l7", "l8", "l9", "l10", "l11")
    updated = _lines("L1", "l2", "l3", "l4", "l5", "l6", "l7", "l8", "l9", "l10", "L11")
    assert count_hunks(original, updated) == 2

    # apply only hunk 0 → first line changed, last line original
    only_first = apply_selected_hunks(original, updated, [0])
    assert only_first == _lines(
        "L1", "l2", "l3", "l4", "l5", "l6", "l7", "l8", "l9", "l10", "l11"
    )

    # apply only hunk 1 → last line changed, first line original
    only_last = apply_selected_hunks(original, updated, [1])
    assert only_last == _lines(
        "l1", "l2", "l3", "l4", "l5", "l6", "l7", "l8", "l9", "l10", "L11"
    )


def test_pure_insertion_hunk() -> None:
    original = _lines("a", "b", "c")
    updated = _lines("a", "INSERTED", "b", "c")
    assert count_hunks(original, updated) == 1
    assert apply_selected_hunks(original, updated, [0]) == updated
    assert apply_selected_hunks(original, updated, []) == original


def test_pure_deletion_hunk() -> None:
    original = _lines("a", "GONE", "b", "c")
    updated = _lines("a", "b", "c")
    assert count_hunks(original, updated) == 1
    assert apply_selected_hunks(original, updated, [0]) == updated
    assert apply_selected_hunks(original, updated, []) == original


def test_out_of_range_indices_are_ignored() -> None:
    original = _lines("a", "b", "c")
    updated = _lines("A", "b", "c")
    # index 5 doesn't exist → treated as selecting nothing real
    assert apply_selected_hunks(original, updated, [5]) == original
    # a valid + an invalid index applies the valid one only
    assert apply_selected_hunks(original, updated, [0, 99]) == updated


def test_no_trailing_newline_is_preserved() -> None:
    original = "a\nb\nc"  # last line has no newline
    updated = "a\nB\nc"
    assert apply_selected_hunks(original, updated, [0]) == updated
    assert apply_selected_hunks(original, updated, []) == original


def test_empty_inputs() -> None:
    assert count_hunks("", "") == 0
    assert apply_selected_hunks("", "", []) == ""
    # create-from-empty: one hunk
    created = _lines("hello", "world")
    assert count_hunks("", created) == 1
    assert apply_selected_hunks("", created, [0]) == created
    assert apply_selected_hunks("", created, []) == ""


def test_adjacent_changes_merge_into_one_hunk() -> None:
    # Two changes within 2*context lines collapse into a single hunk, so a
    # single index toggles both — matching what the renderer shows.
    original = _lines("a", "b", "c")
    updated = _lines("A", "b", "C")
    assert count_hunks(original, updated) == 1
    assert apply_selected_hunks(original, updated, [0]) == updated
