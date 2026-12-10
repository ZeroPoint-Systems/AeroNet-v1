# Phase IX Controller Class Extensions (`controller_class_extensions.md`)

This audit classifies which controller classes are governed by the Phase VIII impossibility theorem and which escape it.

| Controller Class | Covered by $\omega_c^{-(r-2-k)}$ Scaling? | Mathematical Mechanism / Limitation |
| :--- | :--- | :--- |
| **1. Static state feedback ($u = -Kx$, $K \in \mathbb{R}^{1\times r}$)** | **Yes (Exact)** | Proved analytically via Vieta-Routh (`deterministic_theorem_audit.md`). |
| **2. Robust static LTI ($H_\infty$ / $\mu$-synthesis in $\mathbb{R}^{1\times r}$)** | **Yes (Exact)** | Cannot escape Part 1 if required to achieve $\alpha \le -\omega_c$ on $A_0$; can only reduce $\omega_c$ to gain margin. |
| **3. Fixed-order dynamic state feedback (order $m$)** | **Yes (Weakened constant)** | Closed-loop polynomial has degree $r + m$; numerical optimisation for $m=1,2$ (`computational_verification.py`) gives max tolerable $\varepsilon = 2.630$ ($m=1$) and $2.767$ ($m=2$) vs static bound $6.0$ at $r=4, k=0, \omega_c=1$. |
| **4. Dynamic output feedback (observer-based, fixed order $m$)** | **Yes (Bounded order)** | Same degree $r+m$ polynomial bound applies; additionally limited by observer peaking and RHP zeros. |
| **5. Unbounded-order LTI compensators ($m \to \infty$)** | **Escapes combinatorial constant** | If $m \propto \omega_c^{r-2-k}$ extra poles are placed at $-\omega_c$, the ratio $c_{r-2-k}/c_0$ scales as $(r+m)^{r-2-k}\omega_c^{-(r-2-k)}$, which can remain $O(1)$. |
| **6. Nonlinear / adaptive / gain-scheduled feedback** | **Escapes fixed-gain impossibility** | Online parameter adaptation (e.g. adaptive backstepping or MRAC) can identify $-\varepsilon e_k e_{r-1}^T$ during closed-loop operation if persistent excitation occurs, though transient peaking may still violate finite-time safety constraints. |
| **7. Time-varying periodic feedback** | **Escapes static LTI Vieta bound** | Floquet multipliers of periodic LTV feedback are not governed by static polynomial Vieta relations. |

## Summary Hierarchy
The Vieta-Routh impossibility result is **exact** for all static state-feedback gains (including LQR and static $H_\infty$), **extends** to fixed-order dynamic compensators with an $O((r+m)^{r-2-k})$ constant, and **does not apply** to unbounded-order dynamic compensators, time-varying controllers, or online adaptive nonlinear controllers.
