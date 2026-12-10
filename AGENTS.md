# AeroNet engineering execution rules

This repository contains active research, datasets, experimental outputs, and
user modifications. Preserve all of them. Never reset, clean, force checkout,
rewrite history, or overwrite unrelated files. Before editing legacy material,
create and verify a dated backup. Keep changes additive and commit only paths
that were intentionally changed for a coherent verified milestone.

Use the repository root as the working directory. The canonical local checkout
is `/mnt/c/Users/Adil/aeronet/AeroNet`; publish completed work to GitHub `main`.
Do not develop in temporary publishing worktrees.

Record validation in the existing `docs/execution/` registers. Do not claim
physics fidelity, ROS/Gazebo integration, theorem validity, experiment duration
or physical validation without recorded evidence. Preserve failed runs.

For each implementation: inspect the existing subsystem, make the change, run
the relevant build/tests when requested, record exact commands and outcomes,
update the traceability and defect registers, then continue to the next
independent requirement. Avoid placeholder modules and empty structures.

Research notes and documentation must use British English. Present them as
dated laboratory records with methods, evidence, results, limitations and next
actions. Keep software identifiers and quoted source text unchanged.
