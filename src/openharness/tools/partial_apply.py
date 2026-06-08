"""Partial per-hunk apply for file edits — OpenHarness side of OpenCowork #11 T4.

OpenCowork's diff review UI lets the user approve a SUBSET of the hunks in a
proposed file edit. This module reconstructs the file content with only the
selected hunks applied.

`file_edit_tool._compute_diff` shows the user a unified diff produced by
``difflib.unified_diff(original.splitlines(keepends=True), ...)`` with the default
3 lines of context. That function is built on
``SequenceMatcher.get_grouped_opcodes(n)``, so grouping here with the SAME ``n``
AND the same ``autojunk`` (unified_diff's default, ``autojunk=True``) yields hunks
in the SAME order and segmentation as the ``@@`` blocks the renderer parses — hunk
index ``i`` means the same thing on both sides. Both knobs must match or "apply
hunk N" would diverge from what the user reviewed.

Working from grouped opcodes (exact 0-based ``(i1, i2, j1, j2)`` line indices)
sidesteps every 1-based / insertion-position off-by-one hazard of re-parsing the
unified-diff text. Pure: no IO, no protocol — just string in, string out.
"""

from __future__ import annotations

import difflib
from collections.abc import Iterable

# Context lines per hunk. MUST match `file_edit_tool._compute_diff`'s
# `difflib.unified_diff` default (n=3) so hunk indices align with the renderer.
_CONTEXT_LINES = 3


def _grouped(original: str, updated: str) -> tuple[list[str], list[str], list[list[tuple[str, int, int, int, int]]]]:
    """Return (original_lines, updated_lines, hunk_groups).

    ``hunk_groups[i]`` is the list of opcodes for hunk ``i`` (in file order),
    matching the renderer's parse of the same unified diff.
    """
    orig_lines = original.splitlines(keepends=True)
    new_lines = updated.splitlines(keepends=True)
    # autojunk MUST match `difflib.unified_diff`'s default (autojunk=True): that is
    # the diff the user actually sees + the renderer parses + indexes into. With
    # autojunk=False here the "popular line" heuristic differs, so for large files
    # with repeated lines our @@ grouping could diverge from the shown diff and
    # "apply hunk N" would apply a different subset than reviewed (codex-review P2).
    matcher = difflib.SequenceMatcher(a=orig_lines, b=new_lines, autojunk=True)
    groups = list(matcher.get_grouped_opcodes(_CONTEXT_LINES))
    return orig_lines, new_lines, groups


def count_hunks(original: str, updated: str) -> int:
    """Number of hunks between ``original`` and ``updated`` — the count the
    renderer will show and index into (0..count-1)."""
    _, _, groups = _grouped(original, updated)
    return len(groups)


def apply_selected_hunks(original: str, updated: str, selected: Iterable[int]) -> str:
    """Return ``original`` with ONLY the hunks in ``selected`` applied.

    ``selected`` holds 0-based hunk indices (matching the renderer's diff view).
    ``selected`` empty → ``original`` unchanged (reject all); ``selected``
    covering every hunk → ``updated`` (accept all). Indices outside
    ``range(count_hunks(...))`` are ignored.
    """
    orig_lines, new_lines, groups = _grouped(original, updated)
    chosen = set(selected)

    result: list[str] = []
    cursor = 0  # index into orig_lines of the next line not yet emitted
    for idx, group in enumerate(groups):
        # A group's old region spans the first opcode's i1 to the last opcode's
        # i2; its new region spans the first j1 to the last j2. The leading /
        # trailing equal opcodes are the shared context, included on whichever
        # side we emit.
        g_i1 = group[0][1]
        g_i2 = group[-1][2]
        g_j1 = group[0][3]
        g_j2 = group[-1][4]

        # Unchanged lines between the previous hunk and this one — emit verbatim.
        result.extend(orig_lines[cursor:g_i1])
        if idx in chosen:
            result.extend(new_lines[g_j1:g_j2])  # apply: take the new side
        else:
            result.extend(orig_lines[g_i1:g_i2])  # skip: keep the original side
        cursor = g_i2

    result.extend(orig_lines[cursor:])  # trailing unchanged remainder
    return "".join(result)
