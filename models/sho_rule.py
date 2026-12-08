#SHO rule: critically damped policy rule with loss-minimizing decay factor
#State s_t = (x_t, n_t): inflation gap and unemployment gap, in percentage points.
<<<<<<< HEAD
#Dynamics: x_{t+1} = x_t - h*n_t,  n_{t+1} = g*z_t,  z_t = phi_pi*x_t - phi_n*n_t.
=======
#Dynamics: x_{t+1} = alpha*x_t - h*n_t,  n_{t+1} = rho*n_t + g*z_t,  z_t = phi_pi*x_t - phi_n*n_t.
#alpha < 1: anchored inflation expectations pull inflation back toward target on their own.
#alpha = 1 and rho = 0 give the original model.
>>>>>>> 2ae366f5d509a9c8c3c8ca16c58e966f4cbc85c3

import numpy as np
import pandas as pd
from scipy.linalg import solve_discrete_lyapunov
from scipy.optimize import minimize_scalar
<<<<<<< HEAD


def gains(lam, h, g):
    """Policy coefficients that put both closed-loop eigenvalues at lam (critical damping).

    Takes: lam (decay factor, 0 <= lam < 0.5), h (Phillips slope), g (IS slope, beta/theta).
    Returns: (phi_pi, phi_n).
    """
    if not 0 <= lam < 0.5:
        raise ValueError("lam must be in [0, 0.5) so that phi_n > 0")
    phi_pi = (1 - lam) ** 2 / (g * h)
    phi_n = (1 - 2 * lam) / g
    return phi_pi, phi_n


def _closed_loop(lam, h, g):
    """Takes: lam, h, g. Returns: (A, K) with s_{t+1} = A s_t and z_t = K s_t."""
    phi_pi, phi_n = gains(lam, h, g)
    K = np.array([[phi_pi, -phi_n]])
    A = np.array([[1.0, -h], [0.0, 0.0]]) + np.array([[0.0], [g]]) @ K
    return A, K


def loss(lam, h, g, omega, r, beta_d, s0=(1.0, 0.0)):
    """Discounted dual-mandate loss J = sum beta_d^t (x^2 + omega*n^2 + r*z^2), solved exactly.

    Takes: lam, h, g, omega (unemployment weight), r (rate-move aversion),
           beta_d (discount factor), s0 (initial gaps (x0, n0)).
    Returns: J as a float.
    """
    A, K = _closed_loop(lam, h, g)
    Q = np.diag([1.0, omega]) + r * K.T @ K
    P = solve_discrete_lyapunov(np.sqrt(beta_d) * A.T, Q)
=======
from scipy.stats import norm


def lam_max(rho=0.0, alpha=1.0):
    """Takes: rho, alpha. Returns: the upper limit on lam that keeps phi_n > 0, (alpha + rho)/2."""
    return (alpha + rho) / 2


def gains(lam, h, g, rho=0.0, alpha=1.0):
    """Policy coefficients that put both closed-loop eigenvalues at lam (critical damping).

    Takes: lam (decay factor, 0 <= lam < (alpha+rho)/2), h (Phillips slope), g (IS slope,
           beta/theta), rho (unemployment-gap persistence), alpha (inflation persistence).
    Returns: (phi_pi, phi_n).
    """
    if not 0 <= lam < lam_max(rho, alpha):
        raise ValueError(f"lam must be in [0, {lam_max(rho, alpha):.3f}) so that phi_n > 0")
    phi_pi = (alpha - lam) ** 2 / (g * h)
    phi_n = (alpha + rho - 2 * lam) / g
    return phi_pi, phi_n


def _closed_loop(lam, h, g, rho=0.0, alpha=1.0):
    """Takes: lam, h, g, rho, alpha. Returns: (A, K) with s_{t+1} = A s_t and z_t = K s_t."""
    phi_pi, phi_n = gains(lam, h, g, rho, alpha)
    K = np.array([[phi_pi, -phi_n]])
    A = np.array([[alpha, -h], [0.0, rho]]) + np.array([[0.0], [g]]) @ K
    return A, K


def loss(lam, h, g, omega, r, beta_d, s0=(1.0, 0.0), rho=0.0, Sigma=None, alpha=1.0):
    """Discounted dual-mandate loss J = sum beta_d^t (x^2 + omega*n^2 + r*z^2), solved exactly.

    Takes: lam, h, g, omega (unemployment weight), r (rate-move aversion),
           beta_d (discount factor), s0 (initial gaps (x0, n0)), rho,
           Sigma (2x2 shock covariance; if given, it replaces s0 and the loss is averaged
           over the shock mix, J = trace(P Sigma)), alpha.
    Returns: J as a float.
    """
    A, K = _closed_loop(lam, h, g, rho, alpha)
    Q = np.diag([1.0, omega]) + r * K.T @ K
    P = solve_discrete_lyapunov(np.sqrt(beta_d) * A.T, Q)
    if Sigma is not None:
        return float(np.trace(P @ np.asarray(Sigma, dtype=float)))
>>>>>>> 2ae366f5d509a9c8c3c8ca16c58e966f4cbc85c3
    s0 = np.asarray(s0, dtype=float)
    return float(s0 @ P @ s0)


<<<<<<< HEAD
def optimal_lambda(h, g, omega, r, beta_d, s0=(1.0, 0.0), bounds=(0.0, 0.499)):
    """Decay factor that minimizes the loss.

    Takes: same parameters as loss(), plus bounds on lam.
    Returns: dict with lam, phi_pi, phi_n, J, and at_boundary (True if the optimum sits on a bound).
    """
    res = minimize_scalar(loss, bounds=bounds, method="bounded",
                          args=(h, g, omega, r, beta_d, s0))
    lam = float(res.x)
    phi_pi, phi_n = gains(lam, h, g)
    at_boundary = min(abs(lam - bounds[0]), abs(lam - bounds[1])) < 1e-3
=======
def optimal_lambda(h, g, omega, r, beta_d, s0=(1.0, 0.0), rho=0.0, Sigma=None, bounds=None,
                   alpha=1.0):
    """Decay factor that minimizes the loss.

    Takes: same parameters as loss(), plus bounds on lam (default [0, (alpha+rho)/2 - 0.001]).
    Returns: dict with lam, phi_pi, phi_n, J, and at_boundary (True if the optimum sits on a bound).
    """
    if bounds is None:
        bounds = (0.0, lam_max(rho, alpha) - 0.001)
    res = minimize_scalar(loss, bounds=bounds, method="bounded",
                          args=(h, g, omega, r, beta_d, s0, rho, Sigma, alpha))
    lam = float(res.x)
    phi_pi, phi_n = gains(lam, h, g, rho, alpha)
    at_boundary = bool(min(abs(lam - bounds[0]), abs(lam - bounds[1])) < 1e-3)
>>>>>>> 2ae366f5d509a9c8c3c8ca16c58e966f4cbc85c3
    return {"lam": lam, "phi_pi": phi_pi, "phi_n": phi_n, "J": float(res.fun),
            "at_boundary": at_boundary}


<<<<<<< HEAD
def implied_lambda(phi_pi_hat, phi_n_hat, h, g):
    """Decay factor implied by the Fed's estimated rule, read as a critically damped SHO rule.

    Takes: phi_pi_hat, phi_n_hat (estimated long-run coefficients in this module's convention,
           z = phi_pi*x - phi_n*n, so phi_n_hat > 0 means cutting rates when unemployment is high),
           h, g (same estimates used for the SHO rule).
    Returns: dict with
        lam_ratio: from rho_hat = phi_n_hat/phi_pi_hat solving rho_hat*(1-lam)^2 = h*(1-2*lam)
        lam_pi:    from the level of phi_pi_hat, phi_pi = (1-lam)^2/(g*h)
        lam_n:     from the level of phi_n_hat, phi_n = (1-2*lam)/g
    Each is NaN when no lam in [0, 0.5) fits. If the three roughly agree, the Fed's rule is
    close to critically damped; if not, it is under- or over-damped relative to this model.
    """
    lam_ratio = np.nan
    rho_hat = phi_n_hat / phi_pi_hat if phi_pi_hat > 0 else np.nan
    if 0 < rho_hat <= h:
        u = h / rho_hat
        lam_ratio = 1 - u + np.sqrt(u * u - u)

    lam_pi = np.nan
    if phi_pi_hat > 0:
        lam = 1 - np.sqrt(g * h * phi_pi_hat)
        if 0 <= lam < 0.5:
            lam_pi = lam

    lam_n = (1 - g * phi_n_hat) / 2
    if not 0 <= lam_n < 0.5:
        lam_n = np.nan

    return {"lam_ratio": float(lam_ratio), "lam_pi": float(lam_pi), "lam_n": float(lam_n),
            "rho_hat": float(rho_hat)}


def simulate(s0, lam, h, g, periods, r_star=None, pi_e=2.0):
    """Path of the gaps and policy rate after an initial shock under the SHO rule.

    Takes: s0 (initial gaps (x0, n0)), lam, h, g, periods (number of steps),
           r_star (neutral real rate; if given, the nominal rate i is added),
           pi_e (expected inflation used in the Fisher step, default the 2% target).
    Returns: DataFrame indexed by period with columns x, n, z (and i if r_star is given).
    """
    A, K = _closed_loop(lam, h, g)
=======
def implied_lambda(phi_pi_hat, phi_n_hat, h, g, rho=0.0, alpha=1.0):
    """Decay factor implied by the Fed's estimated rule, read as a critically damped SHO rule.

    Takes: phi_pi_hat, phi_n_hat (estimated long-run coefficients in this module's convention,
           z = phi_pi*x - phi_n*n, so phi_n_hat > 0 means cutting rates when unemployment is high;
           with a nominal-rate Taylor regression, phi_pi_hat = a_pi - 1 and phi_n_hat = -a_u),
           h, g, rho, alpha (same estimates used for the SHO rule).
    Returns: dict with
        lam_ratio:     from rho_hat = phi_n_hat/phi_pi_hat solving
                       rho_hat*(alpha-lam)^2 = h*(alpha+rho-2*lam), the root with lam >= rho
        lam_ratio_low: the second root with lam < rho; when both are valid, use lam_pi and lam_n
                       to pick between them
        lam_pi:        from the level of phi_pi_hat, phi_pi = (alpha-lam)^2/(g*h)
        lam_n:         from the level of phi_n_hat, phi_n = (alpha+rho-2*lam)/g
    Each is NaN when no lam in [0, (alpha+rho)/2) fits. If they roughly agree, the Fed's rule is
    close to critically damped; if not, it is under- or over-damped relative to this model.
    """
    top = lam_max(rho, alpha)

    def valid(lam, lo=0.0, hi=top):
        return float(lam) if lo <= lam < hi else np.nan

    lam_ratio = lam_ratio_low = np.nan
    rho_hat = phi_n_hat / phi_pi_hat if phi_pi_hat > 0 else np.nan
    if rho_hat > 0:
        disc = h * (h - rho_hat * (alpha - rho))
        if disc >= 0:
            lam_ratio = valid(alpha - h / rho_hat + np.sqrt(disc) / rho_hat, lo=rho)
            lam_ratio_low = valid(alpha - h / rho_hat - np.sqrt(disc) / rho_hat, hi=rho)

    lam_pi = valid(alpha - np.sqrt(g * h * phi_pi_hat)) if phi_pi_hat > 0 else np.nan
    lam_n = valid((alpha + rho - g * phi_n_hat) / 2)

    return {"lam_ratio": lam_ratio, "lam_ratio_low": lam_ratio_low, "lam_pi": lam_pi,
            "lam_n": lam_n, "rho_hat": float(rho_hat)}


def rate_stats(lam, h, g, Sigma, r_star, rho=0.0, pi_star=2.0, alpha=1.0):
    """Long-run behaviour of the gaps and the policy rate when shocks Sigma hit every quarter.

    Takes: lam, h, g, Sigma (2x2 shock covariance), r_star (neutral real rate), rho, pi_star, alpha.
    Returns: dict with sd_x, sd_n (typical inflation and unemployment gaps), mean_i, sd_i
             (nominal rate), and p_zlb, the share of quarters the rule asks for a rate below
             zero (normal approximation).
    """
    phi_pi, phi_n = gains(lam, h, g, rho, alpha)
    A, _ = _closed_loop(lam, h, g, rho, alpha)
    V = solve_discrete_lyapunov(A, np.asarray(Sigma, dtype=float))
    c = np.array([1 + phi_pi, -phi_n])    # i - mean = x + z
    mean_i = r_star + pi_star
    sd_i = float(np.sqrt(c @ V @ c))
    return {"sd_x": float(np.sqrt(V[0, 0])), "sd_n": float(np.sqrt(V[1, 1])),
            "mean_i": mean_i, "sd_i": sd_i, "p_zlb": float(norm.cdf(-mean_i / sd_i))}


def simulate(s0, lam, h, g, periods, rho=0.0, r_star=None, pi_star=2.0, alpha=1.0):
    """Path of the gaps and policy rate after an initial shock under the SHO rule.

    Takes: s0 (initial gaps (x0, n0)), lam, h, g, periods (number of steps), rho,
           r_star (neutral real rate; if given, the nominal rate i is added),
           pi_star (inflation target). Expected inflation is taken as actual inflation,
           pi_star + x, matching the real rate in data/clean_data.py; alpha.
    Returns: DataFrame indexed by period with columns x, n, z (and i if r_star is given).
    """
    A, K = _closed_loop(lam, h, g, rho, alpha)
>>>>>>> 2ae366f5d509a9c8c3c8ca16c58e966f4cbc85c3
    s = np.empty((periods + 1, 2))
    s[0] = s0
    for t in range(periods):
        s[t + 1] = A @ s[t]
    out = pd.DataFrame(s, columns=["x", "n"])
    out["z"] = s @ K.ravel()
    if r_star is not None:
<<<<<<< HEAD
        out["i"] = r_star + pi_e + out["z"]
=======
        out["i"] = r_star + pi_star + out["x"] + out["z"]
>>>>>>> 2ae366f5d509a9c8c3c8ca16c58e966f4cbc85c3
    out.index.name = "t"
    return out
