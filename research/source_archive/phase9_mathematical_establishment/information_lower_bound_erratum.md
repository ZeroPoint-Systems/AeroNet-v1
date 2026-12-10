# Information lower-bound regularity erratum

The Phase IX information-bound audit previously states that finite expected integrated state energy implies Novikov's condition. This implication is false in general: a finite first moment of a non-negative random variable does not imply a finite exponential moment. The same finite-energy assumption also does not, by itself, establish existence, uniqueness or equivalence of path laws for an arbitrary progressively measurable feedback rule.

Consequently, the Girsanov KL identity and the resulting minimax lower bound are not established for the full stated class of adapted policies if that class is restricted only by expected energy. The formula remains valid under additional conditions that justify change of measure, such as the explicit exponential-integrability and well-posedness assumptions recorded in `information_lower_bound_audit.md`. A deterministic almost-sure bound on the integrated drift energy is another sufficient route to Novikov, provided both controlled SDEs have well-defined path laws under the common non-anticipative policy.

The deterministic bandwidth-fragility result and its corrected equality cases are separate from this issue. They are not invalidated by this regularity gap. The statistical lower bound must be treated as conditional until the policy class is narrowed or a weaker change-of-measure theorem is proved. No new theorem is claimed here.

[DATE: YYYY-MM-DD]

ASJ
