"""
Core statistical analysis implementations with full provenance
Each analysis returns results, code, assumptions checked, and warnings
"""

import pandas as pd
import numpy as np
from scipy import stats
from typing import Dict, Any, List, Optional, Tuple
import sys
from datetime import datetime


def get_environment_info() -> Dict[str, Any]:
    """Get Python environment information for reproducibility"""
    import scipy
    import pandas as pd
    import numpy as np

    return {
        "python_version": sys.version.split()[0],
        "packages": {
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scipy": scipy.__version__,
        },
    }


def check_normality(data: pd.Series, alpha: float = 0.05) -> Dict[str, Any]:
    """
    Check normality using Shapiro-Wilk test

    Returns:
        dict with test results and interpretation
    """
    if len(data.dropna()) < 3:
        return {
            "test": "shapiro_wilk",
            "result": "insufficient_data",
            "n": len(data.dropna()),
            "message": "Need at least 3 observations for normality test",
        }

    statistic, p_value = stats.shapiro(data.dropna())

    return {
        "test": "shapiro_wilk",
        "statistic": float(statistic),
        "p_value": float(p_value),
        "is_normal": p_value > alpha,
        "interpretation": (
            f"Data appears normally distributed (p={p_value:.3f})"
            if p_value > alpha
            else f"Data deviates from normality (p={p_value:.3f})"
        ),
    }


def check_equal_variance(group1: pd.Series, group2: pd.Series, alpha: float = 0.05) -> Dict[str, Any]:
    """
    Check equal variance using Levene's test

    Returns:
        dict with test results and interpretation
    """
    statistic, p_value = stats.levene(group1.dropna(), group2.dropna())

    return {
        "test": "levene",
        "statistic": float(statistic),
        "p_value": float(p_value),
        "equal_variance": p_value > alpha,
        "interpretation": (
            f"Variances are equal (p={p_value:.3f})"
            if p_value > alpha
            else f"Variances are unequal (p={p_value:.3f})"
        ),
    }


def calculate_cohens_d(group1: pd.Series, group2: pd.Series) -> float:
    """Calculate Cohen's d effect size"""
    mean_diff = group1.mean() - group2.mean()
    n1, n2 = len(group1), len(group2)

    # Pooled standard deviation
    pooled_std = np.sqrt(((n1 - 1) * group1.std() ** 2 + (n2 - 1) * group2.std() ** 2) / (n1 + n2 - 2))

    return mean_diff / pooled_std if pooled_std > 0 else 0.0


def descriptive_statistics(
    df: pd.DataFrame,
    columns: Optional[List[str]] = None,
    group_by: Optional[str] = None,
    random_seed: int = 42,
) -> Dict[str, Any]:
    """
    Calculate descriptive statistics with full provenance

    Args:
        df: Input dataframe
        columns: Columns to analyze (None = all numeric columns)
        group_by: Optional grouping variable
        random_seed: Random seed for reproducibility

    Returns:
        Complete analysis results with code and metadata
    """
    start_time = datetime.utcnow()
    np.random.seed(random_seed)

    if columns is None:
        columns = df.select_dtypes(include=[np.number]).columns.tolist()

    results = {}
    warnings = []

    for col in columns:
        if col not in df.columns:
            warnings.append(f"Column '{col}' not found in dataset")
            continue

        data = df[col]
        n_missing = data.isna().sum()

        if group_by and group_by in df.columns:
            # Grouped statistics
            grouped_stats = {}
            for group_name, group_data in df.groupby(group_by)[col]:
                grouped_stats[str(group_name)] = {
                    "n": int(len(group_data.dropna())),
                    "mean": float(group_data.mean()) if not group_data.isna().all() else None,
                    "std": float(group_data.std()) if not group_data.isna().all() else None,
                    "median": float(group_data.median()) if not group_data.isna().all() else None,
                    "q25": float(group_data.quantile(0.25)) if not group_data.isna().all() else None,
                    "q75": float(group_data.quantile(0.75)) if not group_data.isna().all() else None,
                    "min": float(group_data.min()) if not group_data.isna().all() else None,
                    "max": float(group_data.max()) if not group_data.isna().all() else None,
                }

            results[col] = {
                "grouped": True,
                "group_by": group_by,
                "statistics": grouped_stats,
                "n_missing": int(n_missing),
            }
        else:
            # Overall statistics
            results[col] = {
                "grouped": False,
                "n": int(len(data.dropna())),
                "n_missing": int(n_missing),
                "mean": float(data.mean()) if not data.isna().all() else None,
                "std": float(data.std()) if not data.isna().all() else None,
                "median": float(data.median()) if not data.isna().all() else None,
                "q25": float(data.quantile(0.25)) if not data.isna().all() else None,
                "q75": float(data.quantile(0.75)) if not data.isna().all() else None,
                "min": float(data.min()) if not data.isna().all() else None,
                "max": float(data.max()) if not data.isna().all() else None,
            }

        if n_missing > 0:
            warnings.append(f"Column '{col}' has {n_missing} missing values ({n_missing / len(data) * 100:.1f}%)")

    # Generate code
    code = f"""# Descriptive Statistics
# Generated: {start_time.isoformat()}

import pandas as pd
import numpy as np

# Set random seed
np.random.seed({random_seed})

# Load data
# df = pd.read_csv('your_data.csv')

# Calculate descriptive statistics
columns = {columns}
"""

    if group_by:
        code += f"""
# Grouped statistics
for col in columns:
    grouped = df.groupby('{group_by}')[col].describe()
    print(f"\\nDescriptive statistics for {{col}} by {group_by}:")
    print(grouped)
"""
    else:
        code += """
# Overall statistics
for col in columns:
    stats = df[col].describe()
    print(f"\\nDescriptive statistics for {col}:")
    print(stats)
"""

    runtime = (datetime.utcnow() - start_time).total_seconds()

    return {
        "analysis_type": "descriptive_statistics",
        "results": results,
        "summary": f"Calculated descriptive statistics for {len(results)} variables",
        "code": code,
        "environment": get_environment_info(),
        "random_seed": random_seed,
        "warnings": warnings if warnings else None,
        "runtime_seconds": runtime,
        "n_observations": len(df),
        "n_excluded": 0,
    }


def independent_t_test(
    df: pd.DataFrame,
    outcome_column: str,
    groups_column: str,
    alpha: float = 0.05,
    equal_var: bool = True,
    alternative: str = "two-sided",
    random_seed: int = 42,
) -> Dict[str, Any]:
    """
    Independent samples t-test with full provenance and assumption checking

    Args:
        df: Input dataframe
        outcome_column: Continuous outcome variable
        groups_column: Grouping variable (must have exactly 2 groups)
        alpha: Significance level
        equal_var: Assume equal variances (True = Student's t-test, False = Welch's t-test)
        alternative: 'two-sided', 'less', or 'greater'
        random_seed: Random seed for reproducibility

    Returns:
        Complete analysis results with assumptions, effect sizes, and code
    """
    start_time = datetime.utcnow()
    np.random.seed(random_seed)

    warnings = []
    assumptions_checked = {}

    # Check columns exist
    if outcome_column not in df.columns:
        raise ValueError(f"Outcome column '{outcome_column}' not found")
    if groups_column not in df.columns:
        raise ValueError(f"Groups column '{groups_column}' not found")

    # Remove missing values
    df_clean = df[[outcome_column, groups_column]].dropna()
    n_excluded = len(df) - len(df_clean)

    if n_excluded > 0:
        warnings.append(f"Excluded {n_excluded} observations with missing values")

    # Check number of groups
    groups = df_clean[groups_column].unique()
    if len(groups) != 2:
        raise ValueError(f"Groups column must have exactly 2 groups, found {len(groups)}: {groups}")

    # Split into groups
    group1_name, group2_name = groups[0], groups[1]
    group1_data = df_clean[df_clean[groups_column] == group1_name][outcome_column]
    group2_data = df_clean[df_clean[groups_column] == group2_name][outcome_column]

    # Check sample sizes
    if len(group1_data) < 2 or len(group2_data) < 2:
        warnings.append(f"Very small sample size: {group1_name}={len(group1_data)}, {group2_name}={len(group2_data)}")

    # Assumption checks
    # 1. Normality
    norm_group1 = check_normality(group1_data, alpha)
    norm_group2 = check_normality(group2_data, alpha)
    assumptions_checked["normality_group1"] = norm_group1
    assumptions_checked["normality_group2"] = norm_group2

    if not norm_group1.get("is_normal") or not norm_group2.get("is_normal"):
        warnings.append(
            "Data deviates from normality. Consider using Mann-Whitney U test instead."
        )

    # 2. Equal variance
    var_test = check_equal_variance(group1_data, group2_data, alpha)
    assumptions_checked["equal_variance"] = var_test

    if not var_test["equal_variance"] and equal_var:
        warnings.append(
            "Variances are unequal. Consider using Welch's t-test (equal_var=False)"
        )

    # Perform t-test
    t_stat, p_value = stats.ttest_ind(group1_data, group2_data, equal_var=equal_var, alternative=alternative)

    # Calculate effect size (Cohen's d)
    cohens_d = calculate_cohens_d(group1_data, group2_data)

    # Confidence interval for mean difference
    mean_diff = group1_data.mean() - group2_data.mean()
    se_diff = np.sqrt(group1_data.var() / len(group1_data) + group2_data.var() / len(group2_data))

    # Degrees of freedom
    if equal_var:
        df_val = len(group1_data) + len(group2_data) - 2
    else:
        # Welch-Satterthwaite equation
        s1_sq = group1_data.var()
        s2_sq = group2_data.var()
        n1, n2 = len(group1_data), len(group2_data)
        df_val = (s1_sq / n1 + s2_sq / n2) ** 2 / (
            (s1_sq / n1) ** 2 / (n1 - 1) + (s2_sq / n2) ** 2 / (n2 - 1)
        )

    t_critical = stats.t.ppf(1 - alpha / 2, df_val)
    ci_lower = mean_diff - t_critical * se_diff
    ci_upper = mean_diff + t_critical * se_diff

    # Results
    results = {
        "test_type": "welch_t_test" if not equal_var else "student_t_test",
        "groups": {
            str(group1_name): {
                "n": int(len(group1_data)),
                "mean": float(group1_data.mean()),
                "std": float(group1_data.std()),
                "median": float(group1_data.median()),
            },
            str(group2_name): {
                "n": int(len(group2_data)),
                "mean": float(group2_data.mean()),
                "std": float(group2_data.std()),
                "median": float(group2_data.median()),
            },
        },
        "t_statistic": float(t_stat),
        "p_value": float(p_value),
        "degrees_of_freedom": float(df_val),
        "mean_difference": float(mean_diff),
        "confidence_interval_95": {
            "lower": float(ci_lower),
            "upper": float(ci_upper),
        },
        "effect_size": {
            "cohens_d": float(cohens_d),
            "interpretation": _interpret_cohens_d(cohens_d),
        },
        "significant": p_value < alpha,
        "alpha": alpha,
        "alternative": alternative,
    }

    # Generate code
    code = f"""# Independent Samples t-test
# Generated: {start_time.isoformat()}

import pandas as pd
import numpy as np
from scipy import stats

# Set random seed
np.random.seed({random_seed})

# Load data
# df = pd.read_csv('your_data.csv')

# Remove missing values
df_clean = df[['{outcome_column}', '{groups_column}']].dropna()
print(f"Excluded {{len(df) - len(df_clean)}} observations with missing values")

# Split into groups
group1 = df_clean[df_clean['{groups_column}'] == '{group1_name}']['{outcome_column}']
group2 = df_clean[df_clean['{groups_column}'] == '{group2_name}']['{outcome_column}']

# Check normality
shapiro_g1 = stats.shapiro(group1)
shapiro_g2 = stats.shapiro(group2)
print(f"Normality test (group 1): p={{shapiro_g1.pvalue:.3f}}")
print(f"Normality test (group 2): p={{shapiro_g2.pvalue:.3f}}")

# Check equal variance
levene_test = stats.levene(group1, group2)
print(f"Equal variance test: p={{levene_test.pvalue:.3f}}")

# Perform t-test
t_stat, p_value = stats.ttest_ind(group1, group2, equal_var={equal_var}, alternative='{alternative}')

# Calculate Cohen's d
mean_diff = group1.mean() - group2.mean()
pooled_std = np.sqrt(((len(group1)-1)*group1.std()**2 + (len(group2)-1)*group2.std()**2) / (len(group1)+len(group2)-2))
cohens_d = mean_diff / pooled_std

print(f"\\nResults:")
print(f"t-statistic: {{t_stat:.3f}}")
print(f"p-value: {{p_value:.4f}}")
print(f"Mean difference: {{mean_diff:.2f}}")
print(f"Cohen's d: {{cohens_d:.3f}}")
"""

    runtime = (datetime.utcnow() - start_time).total_seconds()

    summary = (
        f"{results['test_type'].replace('_', ' ').title()}: "
        f"{group1_name} (M={group1_data.mean():.2f}, SD={group1_data.std():.2f}) vs "
        f"{group2_name} (M={group2_data.mean():.2f}, SD={group2_data.std():.2f}), "
        f"t({df_val:.1f})={t_stat:.2f}, p={p_value:.4f}, d={cohens_d:.2f}"
    )

    return {
        "analysis_type": "independent_t_test",
        "results": results,
        "summary": summary,
        "code": code,
        "environment": get_environment_info(),
        "random_seed": random_seed,
        "assumptions_checked": assumptions_checked,
        "warnings": warnings if warnings else None,
        "runtime_seconds": runtime,
        "n_observations_used": len(df_clean),
        "n_excluded": n_excluded,
        "exclusion_criteria": "missing values in outcome or groups column" if n_excluded > 0 else None,
    }


def _interpret_cohens_d(d: float) -> str:
    """Interpret Cohen's d effect size"""
    abs_d = abs(d)
    if abs_d < 0.2:
        return "negligible"
    elif abs_d < 0.5:
        return "small"
    elif abs_d < 0.8:
        return "medium"
    else:
        return "large"


def mann_whitney_u(
    df: pd.DataFrame,
    outcome_column: str,
    groups_column: str,
    alpha: float = 0.05,
    alternative: str = "two-sided",
    random_seed: int = 42,
) -> Dict[str, Any]:
    """
    Mann-Whitney U test (non-parametric alternative to t-test)

    Args:
        df: Input dataframe
        outcome_column: Outcome variable
        groups_column: Grouping variable (must have exactly 2 groups)
        alpha: Significance level
        alternative: 'two-sided', 'less', or 'greater'
        random_seed: Random seed

    Returns:
        Complete analysis results
    """
    start_time = datetime.utcnow()
    np.random.seed(random_seed)

    warnings = []

    # Remove missing values
    df_clean = df[[outcome_column, groups_column]].dropna()
    n_excluded = len(df) - len(df_clean)

    if n_excluded > 0:
        warnings.append(f"Excluded {n_excluded} observations with missing values")

    # Check number of groups
    groups = df_clean[groups_column].unique()
    if len(groups) != 2:
        raise ValueError(f"Groups column must have exactly 2 groups, found {len(groups)}")

    # Split into groups
    group1_name, group2_name = groups[0], groups[1]
    group1_data = df_clean[df_clean[groups_column] == group1_name][outcome_column]
    group2_data = df_clean[df_clean[groups_column] == group2_name][outcome_column]

    # Perform Mann-Whitney U test
    u_stat, p_value = stats.mannwhitneyu(group1_data, group2_data, alternative=alternative)

    # Calculate rank-biserial correlation (effect size)
    n1, n2 = len(group1_data), len(group2_data)
    rank_biserial = 1 - (2 * u_stat) / (n1 * n2)

    results = {
        "test_type": "mann_whitney_u",
        "groups": {
            str(group1_name): {
                "n": int(n1),
                "median": float(group1_data.median()),
                "iqr": float(group1_data.quantile(0.75) - group1_data.quantile(0.25)),
            },
            str(group2_name): {
                "n": int(n2),
                "median": float(group2_data.median()),
                "iqr": float(group2_data.quantile(0.75) - group2_data.quantile(0.25)),
            },
        },
        "u_statistic": float(u_stat),
        "p_value": float(p_value),
        "effect_size": {
            "rank_biserial": float(rank_biserial),
        },
        "significant": p_value < alpha,
        "alpha": alpha,
    }

    code = f"""# Mann-Whitney U Test
import pandas as pd
import numpy as np
from scipy import stats

np.random.seed({random_seed})

# Remove missing values
df_clean = df[['{outcome_column}', '{groups_column}']].dropna()

# Split into groups
group1 = df_clean[df_clean['{groups_column}'] == '{group1_name}']['{outcome_column}']
group2 = df_clean[df_clean['{groups_column}'] == '{group2_name}']['{outcome_column}']

# Perform Mann-Whitney U test
u_stat, p_value = stats.mannwhitneyu(group1, group2, alternative='{alternative}')

print(f"U-statistic: {{u_stat:.2f}}")
print(f"p-value: {{p_value:.4f}}")
"""

    runtime = (datetime.utcnow() - start_time).total_seconds()

    return {
        "analysis_type": "mann_whitney_u",
        "results": results,
        "summary": f"Mann-Whitney U test: U={u_stat:.2f}, p={p_value:.4f}",
        "code": code,
        "environment": get_environment_info(),
        "random_seed": random_seed,
        "warnings": warnings if warnings else None,
        "runtime_seconds": runtime,
        "n_observations_used": len(df_clean),
        "n_excluded": n_excluded,
    }


def chi_square_test(
    df: pd.DataFrame,
    outcome_column: str,
    predictor_column: str,
    alpha: float = 0.05,
    random_seed: int = 42,
) -> Dict[str, Any]:
    """
    Chi-square test of independence for categorical variables

    Args:
        df: Input dataframe
        outcome_column: First categorical variable
        predictor_column: Second categorical variable
        alpha: Significance level
        random_seed: Random seed

    Returns:
        Complete analysis results with effect sizes
    """
    start_time = datetime.utcnow()
    np.random.seed(random_seed)

    warnings = []

    # Remove missing values
    df_clean = df[[outcome_column, predictor_column]].dropna()
    n_excluded = len(df) - len(df_clean)

    if n_excluded > 0:
        warnings.append(f"Excluded {n_excluded} observations with missing values")

    # Create contingency table
    contingency_table = pd.crosstab(df_clean[outcome_column], df_clean[predictor_column])

    # Perform chi-square test
    chi2, p_value, dof, expected = stats.chi2_contingency(contingency_table)

    # Check assumptions (expected counts >= 5)
    min_expected = expected.min()
    if min_expected < 5:
        pct_below_5 = (expected < 5).sum() / expected.size * 100
        warnings.append(
            f"{pct_below_5:.1f}% of cells have expected count < 5. "
            "Consider using Fisher's exact test instead."
        )

    # Calculate effect sizes
    n = len(df_clean)
    cramers_v = np.sqrt(chi2 / (n * (min(contingency_table.shape) - 1)))

    # Odds ratios for 2x2 tables
    odds_ratios = None
    if contingency_table.shape == (2, 2):
        a, b = contingency_table.iloc[0, 0], contingency_table.iloc[0, 1]
        c, d = contingency_table.iloc[1, 0], contingency_table.iloc[1, 1]

        if b > 0 and c > 0:
            or_value = (a * d) / (b * c)
            # Calculate confidence interval (Woolf method)
            log_or = np.log(or_value)
            se_log_or = np.sqrt(1 / a + 1 / b + 1 / c + 1 / d)
            ci_lower = np.exp(log_or - 1.96 * se_log_or)
            ci_upper = np.exp(log_or + 1.96 * se_log_or)

            odds_ratios = {
                "odds_ratio": float(or_value),
                "confidence_interval_95": {
                    "lower": float(ci_lower),
                    "upper": float(ci_upper),
                },
            }

    results = {
        "test_type": "chi_square",
        "contingency_table": contingency_table.to_dict(),
        "chi_square_statistic": float(chi2),
        "p_value": float(p_value),
        "degrees_of_freedom": int(dof),
        "effect_size": {
            "cramers_v": float(cramers_v),
            "interpretation": _interpret_cramers_v(cramers_v, min(contingency_table.shape) - 1),
        },
        "odds_ratios": odds_ratios,
        "significant": p_value < alpha,
        "alpha": alpha,
    }

    code = f"""# Chi-Square Test of Independence
import pandas as pd
import numpy as np
from scipy import stats

np.random.seed({random_seed})

# Remove missing values
df_clean = df[['{outcome_column}', '{predictor_column}']].dropna()

# Create contingency table
contingency = pd.crosstab(df_clean['{outcome_column}'], df_clean['{predictor_column}'])
print("Contingency Table:")
print(contingency)

# Perform chi-square test
chi2, p_value, dof, expected = stats.chi2_contingency(contingency)

# Calculate Cramér's V
n = len(df_clean)
cramers_v = np.sqrt(chi2 / (n * (min(contingency.shape) - 1)))

print(f"\\nChi-square: {{chi2:.2f}}")
print(f"p-value: {{p_value:.4f}}")
print(f"Cramér's V: {{cramers_v:.3f}}")
"""

    runtime = (datetime.utcnow() - start_time).total_seconds()

    return {
        "analysis_type": "chi_square",
        "results": results,
        "summary": f"Chi-square test: χ²({dof})={chi2:.2f}, p={p_value:.4f}, V={cramers_v:.3f}",
        "code": code,
        "environment": get_environment_info(),
        "random_seed": random_seed,
        "warnings": warnings if warnings else None,
        "runtime_seconds": runtime,
        "n_observations_used": len(df_clean),
        "n_excluded": n_excluded,
    }


def _interpret_cramers_v(v: float, df_min: int) -> str:
    """Interpret Cramér's V effect size"""
    # Interpretation depends on degrees of freedom
    if df_min == 1:
        if v < 0.1:
            return "negligible"
        elif v < 0.3:
            return "small"
        elif v < 0.5:
            return "medium"
        else:
            return "large"
    else:  # df > 1
        if v < 0.07:
            return "negligible"
        elif v < 0.21:
            return "small"
        elif v < 0.35:
            return "medium"
        else:
            return "large"
