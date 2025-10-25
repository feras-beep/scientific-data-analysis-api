"""
Analysis suggestion engine
Suggests appropriate statistical analyses based on research context and data types
"""

from typing import Dict, List, Any, Optional
import pandas as pd


def suggest_analyses(
    project_context: Dict[str, Any],
    dataset_metadata: Dict[str, Any],
    confirmed_types: Optional[Dict[str, str]] = None,
) -> List[Dict[str, Any]]:
    """
    Suggest appropriate analyses based on research design and data types

    Args:
        project_context: Project information (research question, study design, variables)
        dataset_metadata: Dataset metadata (columns, inferred types, etc.)
        confirmed_types: User-confirmed column types

    Returns:
        List of suggested analyses with rationale and parameters
    """
    suggestions = []

    # Extract key information
    study_design = project_context.get("study_design", "").lower()
    variables = project_context.get("variables", {})
    research_question = project_context.get("research_question", "")

    column_types = confirmed_types or dataset_metadata.get("inferred_types", {})

    # Always suggest descriptive statistics
    suggestions.append({
        "priority": "high",
        "analysis_type": "descriptive_statistics",
        "title": "Descriptive Statistics",
        "rationale": "Essential first step - understand your data distribution",
        "creates": "Summary statistics table with mean, median, SD, quartiles, missing counts",
        "parameters": {},  # Empty parameters - will use defaults (all numeric columns)
    })

    # Table 1 generation - not implemented yet, skip for now
    # Will be added in future update

    # Primary analysis based on outcome and predictor types
    outcome = variables.get("primary_outcome")
    predictor = variables.get("independent_variable")

    if outcome and predictor:
        outcome_type = column_types.get(outcome, "unknown")
        predictor_type = column_types.get(predictor, "unknown")

        primary_analysis = _suggest_primary_analysis(
            outcome,
            outcome_type,
            predictor,
            predictor_type,
            study_design,
            research_question,
        )

        if primary_analysis:
            suggestions.append(primary_analysis)

    # Secondary analyses
    secondary_suggestions = _suggest_secondary_analyses(
        variables,
        column_types,
        study_design,
    )
    suggestions.extend(secondary_suggestions)

    # NOTE: assumption_checks and visualizations not implemented yet
    # Will be added in future updates

    return suggestions


def _find_grouping_variable(column_types: Dict[str, str]) -> Optional[str]:
    """Find a likely grouping/treatment variable"""
    for col, col_type in column_types.items():
        if col_type in ["categorical", "boolean"]:
            col_lower = col.lower()
            if any(keyword in col_lower for keyword in ["group", "treatment", "arm", "condition"]):
                return col
    return None


def _suggest_primary_analysis(
    outcome: str,
    outcome_type: str,
    predictor: str,
    predictor_type: str,
    study_design: str,
    research_question: str,
) -> Optional[Dict[str, Any]]:
    """Suggest primary analysis based on variable types"""

    # Continuous outcome + Categorical predictor
    if outcome_type == "numeric" and predictor_type in ["categorical", "boolean"]:
        return {
            "priority": "high",
            "analysis_type": "independent_t_test",
            "title": f"Compare {outcome} between {predictor} groups",
            "rationale": f"Your research question compares a continuous outcome ({outcome}) between groups ({predictor})",
            "assumptions_to_check": ["normality", "equal_variance", "independence"],
            "alternative_if_violated": "mann_whitney_u_test",
            "parameters": {
                "outcome_column": outcome,
                "groups_column": predictor,
                "alpha": 0.05,
                "equal_var": True,  # Can be adjusted after assumption check
                "alternative": "two-sided",
            },
            "creates": "t-statistic, p-value, mean difference, 95% CI, Cohen's d",
        }

    # Categorical outcome + Categorical predictor
    elif outcome_type in ["categorical", "boolean"] and predictor_type in ["categorical", "boolean"]:
        return {
            "priority": "high",
            "analysis_type": "chi_square_test",
            "title": f"Association between {outcome} and {predictor}",
            "rationale": f"Chi-square test for association between categorical variables",
            "assumptions_to_check": ["expected_cell_counts"],
            "alternative_if_violated": "fisher_exact",
            "parameters": {
                "outcome_column": outcome,
                "predictor_column": predictor,
                "alpha": 0.05,
            },
            "creates": "Chi-square statistic, p-value, Cramér's V, odds ratios",
        }

    # NOTE: ANOVA, correlation, and regression not implemented yet
    # For now, only t-test and chi-square are supported

    return None


def _suggest_secondary_analyses(
    variables: Dict[str, Any],
    column_types: Dict[str, str],
    study_design: str,
) -> List[Dict[str, Any]]:
    """Suggest secondary/exploratory analyses"""
    # NOTE: Regression and subgroup analyses not implemented yet
    # Will be added in future updates
    return []


def _suggest_visualizations(
    outcome: Optional[str],
    predictor: Optional[str],
    column_types: Dict[str, str],
) -> List[Dict[str, Any]]:
    """Suggest appropriate visualizations"""
    # NOTE: Visualizations not implemented yet
    # Will be added in future updates
    return []


def match_analysis_to_study_design(study_design: str) -> List[Dict[str, Any]]:
    """
    Provide study-design-specific recommendations

    Args:
        study_design: Type of study (RCT, cohort, case-control, etc.)

    Returns:
        List of design-specific recommendations
    """
    design_recommendations = {
        "rct": [
            {
                "item": "CONSORT Flow Diagram",
                "description": "Track participant flow through trial",
                "required": True,
            },
            {
                "item": "Intention-to-treat analysis",
                "description": "Analyze all randomized participants in assigned groups",
                "required": True,
            },
            {
                "item": "Baseline characteristics table (Table 1)",
                "description": "Show balance between treatment arms",
                "required": True,
            },
            {
                "item": "Per-protocol analysis",
                "description": "Sensitivity analysis excluding protocol deviations",
                "required": False,
            },
        ],
        "cohort": [
            {
                "item": "Survival analysis",
                "description": "Account for time-to-event and censoring",
                "required": True,
            },
            {
                "item": "Kaplan-Meier curves",
                "description": "Visualize survival probabilities over time",
                "required": True,
            },
            {
                "item": "Cox proportional hazards",
                "description": "Estimate hazard ratios adjusting for covariates",
                "required": False,
            },
        ],
        "case_control": [
            {
                "item": "Odds ratios",
                "description": "Primary effect measure for case-control studies",
                "required": True,
            },
            {
                "item": "Logistic regression",
                "description": "Adjust for confounders",
                "required": True,
            },
            {
                "item": "Matching analysis",
                "description": "If cases and controls were matched",
                "required": False,
            },
        ],
        "cross_sectional": [
            {
                "item": "Prevalence estimates",
                "description": "Calculate prevalence with 95% CIs",
                "required": True,
            },
            {
                "item": "Association tests",
                "description": "Chi-square or correlation as appropriate",
                "required": True,
            },
        ],
    }

    design_lower = study_design.lower().replace("_", "").replace("-", "")

    for key in design_recommendations:
        if key in design_lower or design_lower in key:
            return design_recommendations[key]

    return []
