"""Edit-approval reply type — OpenHarness side of OpenCowork #11 T4.

The edit-approval prompt historically returned a bare reply string
("once" | "always" | "reject"). Per-hunk review (#11 T4) lets the GUI approve a
SUBSET of the proposed hunks, so the reply now also carries `selected_hunks`.

`selected_hunks` is a list of 0-based hunk indices that align with the renderer's
parse of the same unified diff (see `partial_apply` — both sides group with the
same context, so index `i` is the same hunk on both). `None` ⇒ apply ALL hunks,
the backward-compatible default; an empty list ⇒ apply none.

Security note: the indices can only ever SELECT FROM the hunks OH itself proposed
— `apply_selected_hunks` ignores out-of-range indices — so a subset is a strict
RESTRICTION of the already-approved edit, never an expansion. This preserves the
"renderer cannot make OH apply anything OH did not propose" invariant.

Leaf module (imports nothing from openharness) so both `openharness.tools.*` and
`openharness.ui.*` can import it without a cycle.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EditApprovalResult:
    """Outcome of an edit-approval prompt.

    `reply` is "once" | "always" | "reject". `selected_hunks` restricts which
    hunks apply on an accept (None ⇒ all).
    """

    reply: str
    selected_hunks: list[int] | None = None


def coerce_approval(result: "EditApprovalResult | str") -> EditApprovalResult:
    """Normalize a prompt return value to an `EditApprovalResult`.

    Existing callbacks (and test doubles) may still return a bare reply string;
    those map to a full-apply result (`selected_hunks=None`).
    """
    if isinstance(result, EditApprovalResult):
        return result
    return EditApprovalResult(reply=result)
