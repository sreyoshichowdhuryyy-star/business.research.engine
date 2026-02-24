import pandas as pd
import numpy as np

def safe_divide(numerator, denominator):
    """Safely performs division, returning NaN if denominator is zero or invalid."""
    try:
        if isinstance(denominator, (int, float, np.number)) and denominator == 0:
            return np.nan
        result = numerator / denominator
        if np.isinf(result):
            return np.nan
        return result
    except:
        return np.nan

def format_metric(value, format_type="percent"):
    """Formats a numeric value into a string, handles NaN gracefully."""
    if pd.isna(value) or np.isinf(value):
        return "Insufficient data to compute"
    
    if format_type == "percent":
        return f"{value:.2f}%"
    elif format_type == "ratio":
        return f"{value:.2f}x"
    else:
        return f"{value:,.2f}"

def calculate_financials(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculates key financial metrics with error resistance.
    """
    results = df.copy()
    
    # Ensure sorted by Year for growth calculations
    results = results.sort_values('Year')

    # Helper for vectorised safe division
    def v_safe_div(n, d):
        return np.where(d != 0, n / d, np.nan)

    # Growth Metrics (YoY)
    if len(results) > 1:
        results['Revenue Growth (%)'] = results['Revenue'].pct_change() * 100
    else:
        results['Revenue Growth (%)'] = np.nan
    
    # Margin Metrics
    results['Gross Margin (%)'] = v_safe_div(results['Gross Profit'], results['Revenue']) * 100
    results['EBITDA Margin (%)'] = v_safe_div(results['EBITDA'], results['Revenue']) * 100
    results['Net Margin (%)'] = v_safe_div(results['Net Profit'], results['Revenue']) * 100
    
    # Efficiency & Solvency Ratios
    results['Current Ratio'] = v_safe_div(results['Current Assets'], results['Current Liabilities'])
    results['Debt-to-Equity'] = v_safe_div(results['Total Debt'], results['Equity'])
    
    # Cash Flow Metrics
    results['OCF to Net Income'] = v_safe_div(results['Operating Cash Flow'], results['Net Profit'])
    
    # Handle any remaining infs
    results.replace([np.inf, -np.inf], np.nan, inplace=True)
    
    return results

def get_trend_labels(df: pd.DataFrame) -> Dict[str, str]:
    """
    Analyzes multi-year directions to produce semantic trend labels.
    Returns: {Metric: Label (Growing, Declining, Volatile, Stable)}
    """
    trends = {}
    metrics_to_check = {
        'Revenue': 'Revenue',
        'Net Profit': 'Profitability',
        'Total Debt': 'Debt'
    }
    
    if len(df) < 2:
        return {v: "Insufficient data" for v in metrics_to_check.values()}

    for col, label in metrics_to_check.items():
        if col not in df.columns: continue
        
        # Calculate overall direction using first and last available points
        first_val = df[col].iloc[0]
        last_val = df[col].iloc[-1]
        
        if first_val == 0:
            trend = "NEW" 
        else:
            total_change = (last_val - first_val) / abs(first_val)
            
            # Check for volatility (standard deviation relative to mean)
            std_dev = df[col].std()
            mean_val = df[col].mean()
            volatility = (std_dev / abs(mean_val)) if mean_val != 0 else 0
            
            if volatility > 0.5:
                trend = "Volatile"
            elif total_change > 0.05:
                trend = "Growing"
            elif total_change < -0.05:
                trend = "Declining"
            else:
                trend = "Stable"
        
        trends[label] = trend
        
    return trends

def prepare_chart_data(df: pd.DataFrame, columns: List[str]) -> pd.DataFrame:
    """
    Prepares data for Plotly by clamping extreme outliers to ensure readable scales.
    """
    chart_df = df.copy()
    for col in columns:
        if col in chart_df.columns:
            # Simple clamping: cap at 5x the median if the distribution is extremely skewed
            # or use 3x standard deviation for more statistical capping
            median = chart_df[col].median()
            std = chart_df[col].std()
            if not pd.isna(std) and std > 0:
                upper_limit = median + (5 * std)
                lower_limit = median - (5 * std)
                chart_df[col] = chart_df[col].clip(lower=lower_limit, upper=upper_limit)
    return chart_df
