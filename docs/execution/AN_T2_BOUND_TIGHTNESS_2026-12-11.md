# AN-T2 lower-bound tightness experiment

**Date:** 2026-12-11
**Status:** Simulated tightness study for one reduced policy.
**Record:** ASJ

The same reduced SDE and equal-prior likelihood-ratio experiment were run at
observation horizons 1, 2, 5, 10 and 20 times the sufficient AN-T2 horizon.
The design used `(r,k,omega_c)=(4,1,2)`, `delta=0.05`, OU centre 10,
reversion rate 1, diffusion scale 1, 512 steps and 20,000 paths under each
hypothesis per case. The random seed is stored per row.

The empirical equal-prior errors were 0.184725, 0.102700, 0.022475, 0.002050
and 0.000075. The corresponding Bretagnolle–Huber lower bounds were 0.05,
0.01, `8e-5`, `2.56e-8` and `2.62e-15`. At factor 20 only three errors were
observed among 40,000 paths. Its exact adjusted interval was
`[1.53e-5, 3.86e-4]`; the BH bound is far below the experiment's resolution.
The bound remains compatible with the observations but becomes practically
uninformative as KL grows. This is an observed looseness regime, not a
counterexample to BH or AN-T2.

Command:

```text
/mnt/c/Python314/python.exe -B research/theorem_verification/an_t2_bound_tightness.py
```

Raw likelihood observations, configuration, summary, PNG/PDF figure and
checksums are in `outputs/theorem_an_t2_bound_tightness/`. The result concerns
one reduced OU policy and cannot establish tightness or looseness uniformly
over AN-T2's full policy class.
