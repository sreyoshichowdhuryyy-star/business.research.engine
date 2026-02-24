import pandas as pd
import numpy as np
from typing import Dict, Any, List
from app_utils import get_logger

logger = get_logger()

def check_data_quality(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Performs deep data quality diagnostics and produces a structured integrity profile.
    Returns:
        score: int (0-100)
        status: str (Good, Needs Review, Unreliable)
        summary: str (Plain-English summary)
        warnings: list
        errors: list
        volatility: str (Stable, Moderate, Highly Volatile)
        anomalies: list
    """
    warnings = []
    errors = []
    anomalies = []
    
    # 1. Critical Errors (Binary Failures)
    if df['Year'].duplicated().any():
        errors.append("Duplicate years detected. Each fiscal year must be unique.")
    
    # 2. Completeness & Continuity
    years = sorted(df['Year'].unique())
    if years:
        expected_range = list(range(min(years), max(years) + 1))
        missing_years = set(expected_range) - set(years)
        if missing_years:
            warnings.append(f"Sequence gap: Missing data for years {sorted(list(missing_years))}.")

    # 3. Numeric Purity & Logical Validity Check
    critical_negative_cols = ['Revenue', 'Total Assets', 'Current Assets']
    suspicious_negatives = [col for col in critical_negative_cols if col in df.columns and (df[col] < 0).any()]
    if suspicious_negatives:
        warnings.append(f"Structural anomaly: Negative values detected in {', '.join(suspicious_negatives)}.")

    # 4. Balance Sheet Integrity (Assets = Debt + Equity)
    bs_mismatch_years = []
    if all(col in df.columns for col in ['Total Assets', 'Total Debt', 'Equity']):
        for _, row in df.iterrows():
            total_le = row['Total Debt'] + row['Equity']
            diff = abs(row['Total Assets'] - total_le)
            # Use 1% tolerance for rounding or small mismatches
            if diff > (0.01 * row['Total Assets']) and row['Total Assets'] > 0:
                bs_mismatch_years.append(int(row['Year']))
        if bs_mismatch_years:
            msg = f"Balance sheet mismatch in years: {bs_mismatch_years}."
            warnings.append(msg)
            logger.warning(f"Integrity Warning: {msg}")

    # 5. Unit Mismatch Detection (Heuristic)
    # Checks if values jump by >100x between years, suggesting unit conversion errors
    if len(df) >= 2:
        unit_mismatches = []
        for col in ['Revenue', 'Total Assets']:
            if col in df.columns:
                ratios = df[col].pct_change().abs()
                if (ratios > 99).any(): # 100x jump
                    unit_mismatches.append(col)
        if unit_mismatches:
            msg = f"Potential unit mismatch (e.g., thousands vs millions) suspected in {', '.join(unit_mismatches)}."
            warnings.append(msg)
            logger.warning(f"Integrity Warning: {msg}")

    # 6. Anomaly Detection (YoY Jumps & Volatility)
    volatility_status = "Stable"
    if len(df) >= 2:
        # Extreme Growth
        growth = df['Revenue'].pct_change()
        extreme_growth_years = df['Year'][growth.abs() > 2.0].tolist()
        if extreme_growth_years:
            msg = f"Abnormal revenue movement (>200%) in {extreme_growth_years}."
            anomalies.append(msg)
            logger.warning(f"Anomaly Detected: {msg}")

        # Margin Volatility (Calculate internally)
        if 'Net Profit' in df.columns and 'Revenue' in df.columns:
            # Safe divide internal calculation
            margins = np.where(df['Revenue'] != 0, (df['Net Profit'] / df['Revenue']) * 100, np.nan)
            margin_std = np.nanstd(margins)
            
            if not np.isnan(margin_std):
                if margin_std > 15:
                    volatility_status = "Highly Volatile"
                elif margin_std > 5:
                    volatility_status = "Moderate"
                
                if volatility_status != "Stable":
                    msg = f"High financial volatility detected ({volatility_status})."
                    warnings.append(msg)
                    logger.warning(f"Diagnostic Warning: {msg}")

    # --- SCORING FRAMEWORK ---
    score = 100
    if errors: score -= 50
    score -= len(warnings) * 10
    score -= len(anomalies) * 5
    score = max(0, score)

    # Status Mapping
    if score >= 85: status = "Good"
    elif score >= 60: status = "Needs Review"
    else: status = "Unreliable"

    # Plain-English Summary
    if status == "Good":
        summary = "The data appears structurally sound and consistent across the reported periods."
    elif status == "Needs Review":
        summary = "Several logical inconsistencies or high volatility markers were detected. Manual verification is advised."
    else:
        summary = "Significant integrity issues detected. Financial analysis may be decoupled from reality."

    return {
        "score": score,
        "status": status,
        "summary": summary,
        "warnings": warnings,
        "errors": errors,
        "anomalies": anomalies,
        "volatility": volatility_status
    }
