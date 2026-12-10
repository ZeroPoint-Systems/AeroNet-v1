# Quadrotor wind and timestep campaign provenance

This directory retains two deterministic Python-model campaigns. The first
contains 12 calm/East/South conditions at four time steps: 36 s aggregate
simulation time and 13,512 trajectory rows. The later campaign expands to 13
wind conditions and 52 runs, giving 156 s and 58,552 rows. Its 1.25 ms run for
each condition is the numerical reference; it is not independent physical
truth. No Gazebo, measured wind or aircraft was used.

The later simulation data completed, but figure post-processing initially
failed. The source failure note and corrected figure are retained. Re-running
the post-processing on a clean copy of the saved data exposed a separate code
defect: the script assumed a `figures/` directory already existed. The runner
now creates that directory, and the clean data-only post-processing path
completed successfully without rerunning any simulation. The original
trajectories and metrics were not changed by this verification.

Paths and credential-like environment values in captured logs were
normalised/redacted for publication; generated Python bytecode was excluded.
Numeric trajectory data were preserved, CSV line endings were normalised, and
all checksum sidecars were regenerated. The campaign's original script hash
is retained alongside the published script hash, which includes the
post-processing fix.

ASJ
