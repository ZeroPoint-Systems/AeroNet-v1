# Theorem verification suite: source and compatibility resolution

**Date:** 2026-12-11
**Record:** ASJ

## Source authority

The only located source for `aeronet_verify` was
`/mnt/c/Users/Adil/Downloads/AeroNet Antigrav/python/aeronet_verify/`. That
Downloads tree has no Git metadata, so it cannot provide a reviewable commit
history or serve as the versioned source of record. Its nine Python modules
and `tests/test_verify_core.py` have been copied into this repository as
`python/aeronet_verify/` and `tests/test_aeronet_verify_core.py`. The canonical
copy is now the versioned implementation. Its copied source checksums before
the compatibility corrections were recorded in
`/tmp/aeronet-aeronet-verify-source-20261211.sha256`.

## Six reported failures

All six failures in the secondary Python suite shared one underlying defect.
`continuous_kl` selected its compatibility function using
`getattr(np, "trapezoid", np.trapz)`. Python evaluates the default argument
before calling `getattr`; NumPy 2.3 has removed `np.trapz`, so the expression
raised even though `np.trapezoid` exists. Five tests called this path directly.
The campaign runner catches cell exceptions and records an `error` object.
Consequently the sixth test, which expected a successful nested `result`,
read an error record and raised `KeyError`. This was not a record-schema
disagreement: the nested `result` shape is the intended format and is consumed
by the figure loader.

The canonical implementation now selects `np.trapezoid` when available and
falls back to `np.trapz` only on NumPy versions that still provide it. The
portable test reference uses `scipy.integrate.trapezoid`. The campaign record
schema remains nested. Failure records remain explicit and are not converted
to success-shaped records.

## Additional statistical correction

The original LRT summary pooled false alarms and misses into one
Clopper–Pearson interval with `2*n` trials. This assumes a common error
probability across both hypotheses. The two conditional error probabilities
need not be equal, so this was not an exact interval for the equal-prior mean.
The canonical implementation now computes separate exact Clopper–Pearson
intervals at `alpha/2` for the two independent samples. Averaging the lower
endpoints and upper endpoints gives a Bonferroni simultaneous interval for
the equal-prior error with coverage of at least `1-alpha`. The raw LLR samples,
separate intervals, combined interval, and method label are retained.

## Verification record

- Initial secondary-tree suite: 95 passed, 6 failed in 10.87 s. Root cause was
  the eager NumPy fallback; the apparent schema failure was a downstream
  error-record consequence.
- The secondary tree was backed up before applying the two compatibility
  corrections. Backup files are under
  `/tmp/aeronet-antigrav-backup-2026-12-11/`; SHA-256 values were
  `051ab5e66e37c0a9e9756755bf2bc324d39350a59f85b8adba57d2a10aae05ff`
  (`sde.py`) and
  `723a95438c1f3b1806af4f5b997a22afcf7072834e65b248a1865c5480aa1ca1`
  (`test_verify_core.py`).
- Secondary-tree suite after the targeted fixes: 101 passed in 6.81 s.
- Canonical theorem verification tests after source migration and NumPy
  correction: 16 passed in 5.81 s.
- After replacing the pooled interval and adding a differing-error-rate
  regression test: 17 passed in 7.02 s.
- Full canonical Python suite after the NumPy and statistical corrections:
  148 passed, 1 expected failure in 58.40 s.

Commands used:

```text
/mnt/c/Python314/python.exe -B -m pytest -q -p no:cacheprovider tests/test_aeronet_verify_core.py
/mnt/c/Python314/python.exe -B -m pytest -q -p no:cacheprovider
```

NumPy 2.4.1 was used for the canonical runs. The fallback branch for NumPy
1.26 remains required by `pyproject.toml` (`numpy>=1.26`); it is selected by
attribute availability without eager evaluation. A NumPy 1.26 runtime was not
available for a direct execution check.
