[DATE: 2026-12-09]

The 52-case, 156 s aggregate Python simulation completed and wrote all 58,552 trajectory samples, mission metrics and timestep-convergence metrics. The post-run plot failed because Matplotlib does not permit the equal-axis `datalim` mode with shared axes. The saved numerical data were retained. The plotting code was changed to use equal scaling with box adjustment, and the artifact was recovered with `--postprocess-existing` without repeating the simulation.

The recovered manifest records that wall duration was not captured for this recovered output. The current campaign script contains the corrected post-processing path.
