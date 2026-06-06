<plan id="partial-hunk-apply" title="Partial per-hunk apply for file edits (OpenHarness side of OpenCowork #11 T4)">

<status>FOUNDATION SLICE. The pure apply primitive + tests land now (branch
feat/oh-partial-hunk-apply, off main). Wiring it into the approval protocol +
file_edit_tool is a follow-up that needs a protocol decision (how the approval
response carries the selected-hunk subset) — flagged for an attended session.</status>

<context>
OpenCowork's DiffView (#11 T1–T3) renders the unified diff OH sends in the
permission summary as structured, per-hunk rows. The next step (T4) is letting
the user APPROVE A SUBSET of hunks and have OH apply only those. OH already
computes the diff in `tools/file_edit_tool.py::_compute_diff` via
`difflib.unified_diff(original.splitlines(keepends=True),
updated.splitlines(keepends=True), lineterm="")` (default 3 lines of context).
The renderer parses that exact text and numbers hunks 0..N in file order.
</context>

<key-insight id="index-alignment">
`difflib.unified_diff` is built on `SequenceMatcher.get_grouped_opcodes(n)` with
the same context `n`. So `get_grouped_opcodes(n=3)` yields hunks in the SAME
order and segmentation as the @@ blocks the renderer parses — hunk index i is
the same on both sides. Working from grouped opcodes (which carry exact 0-based
(i1,i2,j1,j2) line indices) avoids every 1-based / insertion-position off-by-one
hazard of re-parsing the unified-diff TEXT.
</key-insight>

<goal>
A pure function `apply_selected_hunks(original, updated, selected) -> str` that
returns `original` with ONLY the selected hunks applied, where hunk indices match
the renderer's parse of the same diff. selected=∅ → original (reject all);
selected=all → updated (accept all).
</goal>

<non-goals>
- <item>The approval-protocol wiring (response carrying the hunk subset) — needs a decision; follow-up.</item>
- <item>Fuzzy patching / 3-way merge — the original is in hand, so we reconstruct exactly, not patch-with-offsets.</item>
</non-goals>

<tasks>
<task id="T1" status="this-slice">
  <title>Pure apply_selected_hunks primitive + tests</title>
  <what>`tools/partial_apply.py`: `count_hunks(original, updated)` and
  `apply_selected_hunks(original, updated, selected)` over get_grouped_opcodes(n=3).
  Assemble: unchanged gaps verbatim; selected hunk → new-side lines; unselected
  hunk → original-side lines. Out-of-range indices are ignored.</what>
  <verification>pytest: accept-all == updated, reject-all == original, single-hunk
  subset, multi-hunk independence, pure-insert + pure-delete hunks, no-trailing-
  newline, empty inputs.</verification>
</task>
<task id="T2" status="attended-followup">
  <title>Protocol + file_edit_tool wiring</title>
  <what>Extend the approval response to carry selected hunk indices; file_edit_tool
  writes apply_selected_hunks(...) instead of the full updated when a subset is
  approved. Renderer adds per-hunk checkboxes feeding the subset.</what>
</task>
</tasks>

</plan>
