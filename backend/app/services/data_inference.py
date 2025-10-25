"""
Data type inference and variable clarification service
Helps identify column types and match them to research context
"""

import pandas as pd
from typing import Dict, List, Optional, Any
import numpy as np
from datetime import datetime


def infer_column_types(df: pd.DataFrame) -> Dict[str, str]:
    """
    Infer data types for each column with detailed classification

    Returns:
        Dictionary mapping column names to inferred types:
        - numeric: Continuous numerical data
        - categorical_numeric: Integers with low cardinality
        - categorical: String/object with low cardinality
        - text: String/object with high cardinality
        - datetime: Date/time data
        - boolean: Binary true/false
        - identifier: Likely unique identifier
        - unknown: Cannot determine type
    """
    type_mapping = {}

    for col in df.columns:
        # Skip if all null
        if df[col].isna().all():
            type_mapping[col] = "unknown"
            continue

        n_unique = df[col].nunique()
        n_total = len(df[col].dropna())

        # Check for identifier (high uniqueness)
        if n_unique == n_total and n_total > 10:
            # Check if column name suggests it's an ID
            col_lower = col.lower()
            if any(keyword in col_lower for keyword in ['id', 'key', 'index', 'uuid']):
                type_mapping[col] = "identifier"
                continue

        # Check for numeric
        if pd.api.types.is_numeric_dtype(df[col]):
            # Boolean disguised as 0/1
            if n_unique == 2 and set(df[col].dropna().unique()).issubset({0, 1, 0.0, 1.0}):
                type_mapping[col] = "boolean"
            # Low cardinality integer - likely categorical
            elif n_unique <= 10 and df[col].dtype in ['int64', 'int32', 'int16', 'int8']:
                type_mapping[col] = "categorical_numeric"
            else:
                type_mapping[col] = "numeric"

        # Check for datetime
        elif pd.api.types.is_datetime64_any_dtype(df[col]):
            type_mapping[col] = "datetime"

        # Check for boolean
        elif pd.api.types.is_bool_dtype(df[col]):
            type_mapping[col] = "boolean"

        # Check for object/string
        else:
            # Try to parse as datetime
            if _is_datetime_string(df[col]):
                type_mapping[col] = "datetime"
            # Boolean strings
            elif _is_boolean_string(df[col]):
                type_mapping[col] = "boolean"
            # Low cardinality - categorical
            elif n_unique <= 20 or (n_unique / n_total < 0.05):
                type_mapping[col] = "categorical"
            else:
                type_mapping[col] = "text"

    return type_mapping


def _is_datetime_string(series: pd.Series) -> bool:
    """Check if a string series can be parsed as datetime"""
    try:
        # Sample a few values
        sample = series.dropna().head(10)
        if len(sample) == 0:
            return False

        # Try parsing
        pd.to_datetime(sample, errors='coerce')
        # If most parse successfully, it's datetime
        parsed = pd.to_datetime(sample, errors='coerce')
        return parsed.notna().sum() / len(sample) > 0.8
    except:
        return False


def _is_boolean_string(series: pd.Series) -> bool:
    """Check if a string series represents boolean values"""
    unique_lower = {str(v).lower().strip() for v in series.dropna().unique()}
    boolean_sets = [
        {'true', 'false'},
        {'yes', 'no'},
        {'y', 'n'},
        {'t', 'f'},
        {'1', '0'},
    ]
    return unique_lower in boolean_sets


def calculate_missing_data(df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
    """
    Calculate detailed missing data summary

    Returns:
        Dictionary with missing data info per column
    """
    missing_summary = {}

    for col in df.columns:
        n_missing = df[col].isna().sum()
        n_total = len(df[col])

        if n_missing > 0:
            missing_summary[col] = {
                "n_missing": int(n_missing),
                "n_total": int(n_total),
                "percent_missing": float(n_missing / n_total * 100),
                "severity": _categorize_missing_severity(n_missing / n_total),
            }

    return missing_summary


def _categorize_missing_severity(percent: float) -> str:
    """Categorize missing data severity"""
    if percent < 0.05:
        return "minimal"
    elif percent < 0.20:
        return "moderate"
    elif percent < 0.50:
        return "substantial"
    else:
        return "severe"


def generate_clarification_questions(
    df: pd.DataFrame,
    inferred_types: Dict[str, str],
    missing_data: Dict[str, Dict[str, Any]],
    project_context: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """
    Generate questions to clarify variable types and roles

    Args:
        df: The dataframe
        inferred_types: Inferred column types
        missing_data: Missing data summary
        project_context: Optional project context to match variables

    Returns:
        List of clarification questions
    """
    questions = []

    for col in df.columns:
        col_type = inferred_types.get(col, "unknown")

        # Question about unknown types
        if col_type == "unknown":
            questions.append({
                "column": col,
                "type": "type_clarification",
                "question": f"Column '{col}' has all missing values. What type of data should this be?",
                "options": ["numeric", "categorical", "datetime", "text", "exclude"],
                "priority": "high",
            })

        # Question about identifiers
        elif col_type == "identifier":
            questions.append({
                "column": col,
                "type": "identifier_confirmation",
                "question": f"Is '{col}' a unique identifier that should be excluded from analysis?",
                "options": ["yes_exclude", "no_include_as_categorical"],
                "priority": "medium",
            })

        # Question about categorical_numeric - could be ordinal
        elif col_type == "categorical_numeric":
            unique_vals = sorted(df[col].dropna().unique())
            questions.append({
                "column": col,
                "type": "categorical_interpretation",
                "question": f"Column '{col}' has values {unique_vals}. How should this be interpreted?",
                "options": [
                    "ordinal_categorical",
                    "nominal_categorical",
                    "continuous_numeric",
                ],
                "priority": "high",
            })

        # Question about high missing data
        if col in missing_data and missing_data[col]["severity"] in ["substantial", "severe"]:
            pct = missing_data[col]["percent_missing"]
            questions.append({
                "column": col,
                "type": "missing_data_handling",
                "question": f"Column '{col}' has {pct:.1f}% missing data. How should this be handled?",
                "options": [
                    "exclude_rows_with_missing",
                    "impute_mean",
                    "impute_median",
                    "impute_mode",
                    "keep_as_missing_category",
                    "exclude_column",
                ],
                "priority": "high" if missing_data[col]["severity"] == "severe" else "medium",
                "metadata": missing_data[col],
            })

    # Match to project context if available
    if project_context and project_context.get("variables"):
        variables = project_context["variables"]

        # Try to match primary outcome
        if "primary_outcome" in variables:
            outcome_name = variables["primary_outcome"]
            if outcome_name not in df.columns:
                # Suggest potential matches
                potential_matches = _fuzzy_match_column(outcome_name, df.columns)
                if potential_matches:
                    questions.append({
                        "column": None,
                        "type": "variable_matching",
                        "question": f"Primary outcome '{outcome_name}' not found. Did you mean one of these?",
                        "options": potential_matches + ["none_of_these"],
                        "priority": "high",
                        "metadata": {"variable_role": "primary_outcome"},
                    })

        # Try to match independent variable
        if "independent_variable" in variables:
            ind_var = variables["independent_variable"]
            if ind_var not in df.columns:
                potential_matches = _fuzzy_match_column(ind_var, df.columns)
                if potential_matches:
                    questions.append({
                        "column": None,
                        "type": "variable_matching",
                        "question": f"Independent variable '{ind_var}' not found. Did you mean one of these?",
                        "options": potential_matches + ["none_of_these"],
                        "priority": "high",
                        "metadata": {"variable_role": "independent_variable"},
                    })

    # Sort by priority
    priority_order = {"high": 0, "medium": 1, "low": 2}
    questions.sort(key=lambda q: priority_order.get(q.get("priority", "low"), 2))

    return questions


def _fuzzy_match_column(target: str, columns: List[str], max_matches: int = 3) -> List[str]:
    """Simple fuzzy matching for column names"""
    target_lower = target.lower().replace("_", "").replace(" ", "")

    matches = []
    for col in columns:
        col_lower = col.lower().replace("_", "").replace(" ", "")
        if target_lower in col_lower or col_lower in target_lower:
            matches.append(col)

    return matches[:max_matches]


def analyze_data_quality(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Comprehensive data quality analysis

    Returns:
        Dictionary with data quality metrics and warnings
    """
    quality_report = {
        "n_rows": len(df),
        "n_columns": len(df.columns),
        "duplicate_rows": int(df.duplicated().sum()),
        "columns_all_missing": [],
        "columns_all_unique": [],
        "warnings": [],
    }

    for col in df.columns:
        # All missing
        if df[col].isna().all():
            quality_report["columns_all_missing"].append(col)

        # All unique (potential identifier)
        elif df[col].nunique() == len(df[col].dropna()):
            quality_report["columns_all_unique"].append(col)

        # Check for numeric outliers
        if pd.api.types.is_numeric_dtype(df[col]):
            q1 = df[col].quantile(0.25)
            q3 = df[col].quantile(0.75)
            iqr = q3 - q1
            outliers = ((df[col] < (q1 - 3 * iqr)) | (df[col] > (q3 + 3 * iqr))).sum()

            if outliers > 0:
                quality_report["warnings"].append({
                    "column": col,
                    "type": "outliers",
                    "message": f"{outliers} potential outliers detected in '{col}' (>3 IQR from quartiles)",
                    "n_outliers": int(outliers),
                })

    # Overall warnings
    if quality_report["duplicate_rows"] > 0:
        quality_report["warnings"].append({
            "type": "duplicates",
            "message": f"{quality_report['duplicate_rows']} duplicate rows detected",
        })

    if len(quality_report["columns_all_missing"]) > 0:
        quality_report["warnings"].append({
            "type": "empty_columns",
            "message": f"{len(quality_report['columns_all_missing'])} columns have no data",
            "columns": quality_report["columns_all_missing"],
        })

    return quality_report
