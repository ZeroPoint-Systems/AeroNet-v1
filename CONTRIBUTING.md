# Contributing

Keep changes tied to evidence and preserve previous runs. Use a new run ID and output directory; do not edit raw telemetry, manifests or recordings in place. Keep configuration, source revision, seed, outputs and analysis linked.

Use British English in research records. State whether evidence is analytical, symbolic, numerical, simulated or physical. Keep claims within the scope of the method and record failed checks.

Place changes with the relevant package. Store source beside its tests; research and derivations in `research/` or `theory/`; experiment definitions in `experiments/`; and run data under `outputs/<campaign>/<run-id>/` as specified in [`outputs/CATALOG.md`](outputs/CATALOG.md). Do not add empty directories or README files that repeat the root guide.

Run the relevant tests before committing. Stage only the paths belonging to the change, inspect the staged diff, and use a commit message that describes the work.
