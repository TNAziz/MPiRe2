"""
Distribution Fitter

Fits probability distributions to literature search results for the MPiRe2
parameter database. Implements the decision tree from the project plan:

    n >= 10  -> Fit lognormal + normal; select by AIC
    3 <= n < 10 -> Default lognormal; bootstrap CIs
    n == 2   -> Uniform(min, max)
    n == 1   -> Lognormal with class-average CV
    n == 0   -> Proxy from Base/soil with doubled CV

Usage:
    from tools.parameter_database.distribution_fitter import DistributionFitter
    fitter = DistributionFitter()
    result = fitter.fit(values)
    # result = FitResult(distribution, avg, param1, param2, cv, aic, ks_pvalue, ...)

    # Or from summary statistics:
    result = fitter.fit_from_summary(mean=5.2, std=2.1, n=8)
"""
import warnings
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
from scipy import stats

# Class-average CVs for single-value cases (from well-characterized DB entries)
CLASS_AVERAGE_CV = {
    "Kd": 0.6,
    "halfbio": 1.0,
    "Dm": 0.15,
    "Kvol": 0.4,
    "alfak": 0.7,
    "cBack": 0.5,
    "skBack": 0.5,
    "CPUmin": 0.5,
    "Imax": 0.5,
    "Km": 0.5,
}

# Default CV when parameter type is unknown
DEFAULT_CV = 0.5


@dataclass
class FitResult:
    """Result of distribution fitting."""

    distribution: str          # "lognormal", "normal", "uniform"
    avg: float                 # Mean / central value
    param1: float              # Distribution parameter 1 (see note)
    param2: float              # Distribution parameter 2 (see note)
    cv: float                  # Coefficient of variation
    n_values: int              # Number of data points used
    aic_selected: Optional[float] = None     # AIC of selected distribution
    aic_alternative: Optional[float] = None  # AIC of alternative
    ks_pvalue: Optional[float] = None        # KS goodness-of-fit p-value
    bootstrap_ci_param1: Optional[tuple] = None  # 95% CI on param1
    bootstrap_ci_param2: Optional[tuple] = None  # 95% CI on param2
    method: str = ""           # Description of fitting method
    warnings: list = field(default_factory=list)

    # Note on param1/param2 interpretation:
    #   lognormal: param1=mu_ln (mean of log), param2=sigma_ln (std of log)
    #   normal:    param1=mu, param2=sigma
    #   uniform:   param1=low, param2=high


class DistributionFitter:
    """
    Fits distributions to parameter data following the project decision tree.

    The fitter handles the full range of data availability, from n>=10 (formal
    model selection) down to n=0 (proxy with inflated uncertainty).
    """

    def __init__(self, n_bootstrap=1000, random_seed=42):
        self.n_bootstrap = n_bootstrap
        self.rng = np.random.default_rng(random_seed)

    def fit(self, values, parameter_type=None, is_proxy=False):
        """
        Fit a distribution to an array of values.

        Args:
            values: array-like of numeric values (NaN/inf removed automatically)
            parameter_type: str, e.g. "Kd", "halfbio" (for class-average CV)
            is_proxy: if True, double the CV (for missing media proxy)

        Returns:
            FitResult
        """
        values = np.asarray(values, dtype=float)
        values = values[np.isfinite(values)]

        # Remove zeros for lognormal fitting (log(0) is undefined)
        # but keep them for statistics
        n = len(values)

        if n == 0:
            return self._fit_n0(parameter_type, is_proxy)
        elif n == 1:
            return self._fit_n1(values[0], parameter_type, is_proxy)
        elif n == 2:
            return self._fit_n2(values, parameter_type, is_proxy)
        elif n < 10:
            return self._fit_small_sample(values, parameter_type, is_proxy)
        else:
            return self._fit_large_sample(values, parameter_type, is_proxy)

    def fit_from_summary(self, mean, std=None, n=1, parameter_type=None,
                         is_proxy=False):
        """
        Fit from summary statistics when raw data isn't available.

        Args:
            mean: reported mean value
            std: reported standard deviation (optional)
            n: sample size
            parameter_type: parameter name for class-average CV lookup

        Returns:
            FitResult
        """
        if std is not None and n >= 3:
            cv = std / mean if mean != 0 else DEFAULT_CV
            if is_proxy:
                cv *= 2
            return self._lognormal_from_moments(mean, cv, n,
                                                method=f"Summary stats (n={n})")
        elif std is not None and n == 2:
            low = mean - std
            high = mean + std
            return FitResult(
                distribution="uniform",
                avg=mean,
                param1=max(0, low),
                param2=high,
                cv=std / mean if mean != 0 else DEFAULT_CV,
                n_values=n,
                method="Uniform from summary stats (n=2)",
            )
        else:
            return self._fit_n1(mean, parameter_type, is_proxy)

    # ------------------------------------------------------------------
    # Private fitting methods
    # ------------------------------------------------------------------

    def _fit_n0(self, parameter_type, is_proxy):
        """No data: return empty result (caller must supply proxy value)."""
        cv = CLASS_AVERAGE_CV.get(parameter_type, DEFAULT_CV)
        if is_proxy:
            cv *= 2
        return FitResult(
            distribution="lognormal",
            avg=0.0,
            param1=0.0,
            param2=cv,
            cv=cv,
            n_values=0,
            method=f"No data; class-average CV={cv:.2f} (proxy={'yes' if is_proxy else 'no'})",
            warnings=["No data available; requires proxy value from Base media"],
        )

    def _fit_n1(self, value, parameter_type, is_proxy):
        """Single value: lognormal with class-average CV."""
        cv = CLASS_AVERAGE_CV.get(parameter_type, DEFAULT_CV)
        if is_proxy:
            cv *= 2

        if value <= 0:
            # Can't do lognormal with non-positive value
            return FitResult(
                distribution="normal",
                avg=value,
                param1=value,
                param2=abs(value) * cv if value != 0 else 0.01,
                cv=cv,
                n_values=1,
                method=f"Single value, normal (non-positive); CV={cv:.2f}",
                warnings=["Single data point; uncertainty from class-average CV"],
            )

        return self._lognormal_from_moments(
            value, cv, 1,
            method=f"Single value; class-average CV={cv:.2f}"
                   f"{' (proxy, doubled)' if is_proxy else ''}",
            warnings=["Single data point; uncertainty from class-average CV"],
        )

    def _fit_n2(self, values, parameter_type, is_proxy):
        """Two values: uniform(min, max)."""
        low, high = float(np.min(values)), float(np.max(values))
        avg = float(np.mean(values))

        # If both values are the same, fall back to n=1 approach
        if low == high:
            return self._fit_n1(avg, parameter_type, is_proxy)

        cv = (high - low) / (2 * np.sqrt(3) * avg) if avg != 0 else DEFAULT_CV

        return FitResult(
            distribution="uniform",
            avg=avg,
            param1=max(0, low),
            param2=high,
            cv=cv,
            n_values=2,
            method="Uniform(min, max) from 2 values",
        )

    def _fit_small_sample(self, values, parameter_type, is_proxy):
        """3 <= n < 10: default lognormal with bootstrap CIs."""
        n = len(values)
        positive = values[values > 0]

        if len(positive) < 2:
            # Too few positive values for lognormal
            mu = float(np.mean(values))
            sigma = float(np.std(values, ddof=1))
            cv = sigma / abs(mu) if mu != 0 else DEFAULT_CV
            if is_proxy:
                cv *= 2
            return FitResult(
                distribution="normal",
                avg=mu,
                param1=mu,
                param2=sigma,
                cv=cv,
                n_values=n,
                method=f"Normal fit (insufficient positive values for lognormal, n={n})",
                warnings=["Fewer than 2 positive values; used normal instead of lognormal"],
            )

        # Fit lognormal to positive values
        log_vals = np.log(positive)
        mu_ln = float(np.mean(log_vals))
        sigma_ln = float(np.std(log_vals, ddof=1))

        # Bias correction for small samples (Miller 1968)
        if n >= 3:
            sigma_ln_corrected = sigma_ln  # Bessel's already applied via ddof=1

        avg = float(np.mean(values))
        cv = float(np.std(values, ddof=1) / avg) if avg != 0 else DEFAULT_CV
        if is_proxy:
            cv *= 2
            sigma_ln *= 2  # double uncertainty for proxy

        # KS test
        ks_stat, ks_pvalue = stats.kstest(
            positive, "lognorm", args=(sigma_ln, 0, np.exp(mu_ln))
        )

        # Bootstrap CIs
        ci_p1, ci_p2 = self._bootstrap_lognormal_ci(positive)

        method = f"Lognormal MLE (n={n})"
        if is_proxy:
            method += " [proxy: doubled sigma]"

        return FitResult(
            distribution="lognormal",
            avg=avg,
            param1=mu_ln,
            param2=sigma_ln,
            cv=cv,
            n_values=n,
            ks_pvalue=float(ks_pvalue),
            bootstrap_ci_param1=ci_p1,
            bootstrap_ci_param2=ci_p2,
            method=method,
        )

    def _fit_large_sample(self, values, parameter_type, is_proxy):
        """n >= 10: fit lognormal + normal, select by AIC."""
        n = len(values)
        positive = values[values > 0]
        avg = float(np.mean(values))

        results = {}

        # Fit normal
        mu_n, sigma_n = float(np.mean(values)), float(np.std(values, ddof=1))
        if sigma_n > 0:
            ll_normal = float(np.sum(stats.norm.logpdf(values, mu_n, sigma_n)))
            aic_normal = 2 * 2 - 2 * ll_normal  # k=2 parameters
            results["normal"] = {
                "aic": aic_normal,
                "param1": mu_n,
                "param2": sigma_n,
            }

        # Fit lognormal (only on positive values)
        if len(positive) >= 3:
            log_vals = np.log(positive)
            mu_ln = float(np.mean(log_vals))
            sigma_ln = float(np.std(log_vals, ddof=1))

            if sigma_ln > 0:
                ll_lognorm = float(np.sum(
                    stats.lognorm.logpdf(positive, sigma_ln, 0, np.exp(mu_ln))
                ))
                aic_lognorm = 2 * 2 - 2 * ll_lognorm
                results["lognormal"] = {
                    "aic": aic_lognorm,
                    "param1": mu_ln,
                    "param2": sigma_ln,
                }

        if not results:
            # Fallback: can't fit either
            cv = DEFAULT_CV
            return FitResult(
                distribution="normal",
                avg=avg,
                param1=avg,
                param2=abs(avg) * cv,
                cv=cv,
                n_values=n,
                method=f"Fallback normal (fitting failed, n={n})",
                warnings=["Distribution fitting failed; using fallback normal"],
            )

        # Select best by AIC
        best_name = min(results, key=lambda k: results[k]["aic"])
        best = results[best_name]
        alt_name = [k for k in results if k != best_name]

        cv = float(np.std(values, ddof=1) / avg) if avg != 0 else DEFAULT_CV
        if is_proxy:
            cv *= 2
            if best_name == "lognormal":
                best["param2"] *= 2

        # KS test for selected distribution
        if best_name == "lognormal" and len(positive) >= 3:
            ks_stat, ks_pvalue = stats.kstest(
                positive, "lognorm",
                args=(best["param2"], 0, np.exp(best["param1"]))
            )
        elif best_name == "normal":
            ks_stat, ks_pvalue = stats.kstest(
                values, "norm", args=(best["param1"], best["param2"])
            )
        else:
            ks_pvalue = None

        # Bootstrap CIs for lognormal
        ci_p1, ci_p2 = None, None
        if best_name == "lognormal" and len(positive) >= 3:
            ci_p1, ci_p2 = self._bootstrap_lognormal_ci(positive)

        method = (f"{best_name.capitalize()} selected by AIC (n={n}, "
                  f"AIC={best['aic']:.1f})")
        if alt_name:
            method += f" vs {alt_name[0]} AIC={results[alt_name[0]]['aic']:.1f}"
        if is_proxy:
            method += " [proxy: doubled sigma]"

        return FitResult(
            distribution=best_name,
            avg=avg,
            param1=best["param1"],
            param2=best["param2"],
            cv=cv,
            n_values=n,
            aic_selected=best["aic"],
            aic_alternative=results[alt_name[0]]["aic"] if alt_name else None,
            ks_pvalue=float(ks_pvalue) if ks_pvalue is not None else None,
            bootstrap_ci_param1=ci_p1,
            bootstrap_ci_param2=ci_p2,
            method=method,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _lognormal_from_moments(self, mean, cv, n, method="", warnings=None):
        """
        Create a lognormal FitResult from mean and CV.

        For lognormal X:
            sigma_ln^2 = ln(1 + CV^2)
            mu_ln = ln(mean) - sigma_ln^2 / 2
        """
        if mean <= 0:
            # Can't take log of non-positive
            return FitResult(
                distribution="normal",
                avg=mean,
                param1=mean,
                param2=abs(mean) * cv if mean != 0 else 0.01,
                cv=cv,
                n_values=n,
                method=method + " (normal fallback, non-positive mean)",
                warnings=warnings or [],
            )

        sigma_ln_sq = np.log(1 + cv ** 2)
        sigma_ln = float(np.sqrt(sigma_ln_sq))
        mu_ln = float(np.log(mean) - sigma_ln_sq / 2)

        return FitResult(
            distribution="lognormal",
            avg=mean,
            param1=mu_ln,
            param2=sigma_ln,
            cv=cv,
            n_values=n,
            method=method,
            warnings=warnings or [],
        )

    def _bootstrap_lognormal_ci(self, positive_values, alpha=0.05):
        """
        Bootstrap 95% CI on lognormal parameters (mu_ln, sigma_ln).

        Returns:
            (ci_mu_ln, ci_sigma_ln) - each a tuple (lower, upper)
        """
        n = len(positive_values)
        if n < 3:
            return None, None

        mu_boots = np.empty(self.n_bootstrap)
        sigma_boots = np.empty(self.n_bootstrap)

        for i in range(self.n_bootstrap):
            sample = self.rng.choice(positive_values, size=n, replace=True)
            log_sample = np.log(sample)
            mu_boots[i] = np.mean(log_sample)
            sigma_boots[i] = np.std(log_sample, ddof=1)

        lo, hi = alpha / 2, 1 - alpha / 2
        ci_mu = (float(np.percentile(mu_boots, lo * 100)),
                 float(np.percentile(mu_boots, hi * 100)))
        ci_sigma = (float(np.percentile(sigma_boots, lo * 100)),
                    float(np.percentile(sigma_boots, hi * 100)))

        return ci_mu, ci_sigma


def demo():
    """Quick demo of the distribution fitter."""
    fitter = DistributionFitter()

    print("=" * 60)
    print("DISTRIBUTION FITTER DEMO")
    print("=" * 60)

    # n=1 case
    print("\n--- Single value (Kd=15.0) ---")
    r = fitter.fit([15.0], parameter_type="Kd")
    print(f"  {r.distribution}: avg={r.avg:.2f}, param1={r.param1:.4f}, "
          f"param2={r.param2:.4f}, CV={r.cv:.2f}")
    print(f"  Method: {r.method}")

    # n=2 case
    print("\n--- Two values (halfbio=[30, 120]) ---")
    r = fitter.fit([30, 120], parameter_type="halfbio")
    print(f"  {r.distribution}: avg={r.avg:.1f}, param1={r.param1:.1f}, "
          f"param2={r.param2:.1f}, CV={r.cv:.2f}")
    print(f"  Method: {r.method}")

    # n=5 small sample
    print("\n--- Small sample (Kd=[5.2, 12.1, 8.4, 22.0, 3.1]) ---")
    r = fitter.fit([5.2, 12.1, 8.4, 22.0, 3.1], parameter_type="Kd")
    print(f"  {r.distribution}: avg={r.avg:.2f}, param1={r.param1:.4f}, "
          f"param2={r.param2:.4f}, CV={r.cv:.2f}")
    print(f"  KS p-value: {r.ks_pvalue:.3f}")
    print(f"  Bootstrap CI param1: {r.bootstrap_ci_param1}")
    print(f"  Method: {r.method}")

    # n=15 larger sample (simulated lognormal Kd data)
    np.random.seed(42)
    kd_data = np.random.lognormal(mean=2.5, sigma=0.8, size=15)
    print(f"\n--- Large sample (n=15 simulated Kd values) ---")
    r = fitter.fit(kd_data, parameter_type="Kd")
    print(f"  {r.distribution}: avg={r.avg:.2f}, param1={r.param1:.4f}, "
          f"param2={r.param2:.4f}, CV={r.cv:.2f}")
    print(f"  AIC selected: {r.aic_selected:.1f}, AIC alt: {r.aic_alternative:.1f}")
    print(f"  KS p-value: {r.ks_pvalue:.3f}")
    print(f"  Method: {r.method}")

    # Proxy case (doubled CV)
    print("\n--- Proxy case (value=15.0, doubled CV) ---")
    r = fitter.fit([15.0], parameter_type="Kd", is_proxy=True)
    print(f"  {r.distribution}: avg={r.avg:.2f}, param1={r.param1:.4f}, "
          f"param2={r.param2:.4f}, CV={r.cv:.2f}")
    print(f"  Method: {r.method}")


if __name__ == "__main__":
    demo()
