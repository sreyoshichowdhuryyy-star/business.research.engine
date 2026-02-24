import streamlit as st
import pandas as pd
import numpy as np
import time
from engine.processor import load_data, validate_and_map_columns, get_suggested_mapping, CORE_FIELDS
from financials import calculate_financials, format_metric, get_trend_labels, prepare_chart_data
from data_quality import check_data_quality
from engine.risk_engine import detect_red_flags, get_risk_assessment
from app_utils import get_logger, ui_error, ui_warning, ui_info, set_custom_styles
from app_utils.charts import (
    create_revenue_profit_chart, 
    create_margin_chart, 
    create_debt_equity_chart, 
    create_cash_flow_chart
)

logger = get_logger()

st.set_page_config(page_title="Business Research Engine", layout="wide")

# Apply custom corporate styles
set_custom_styles()

def display_hero():
    st.markdown("""
        <div class="hero-section">
            <h1 class="hero-title">Business Research Engine</h1>
            <p class="hero-subtitle">
                Automated Financial Intelligence for Professional Analysts.
                Upload messy datasets and receive structured, high-integrity insights in seconds.
            </p>
            <div class="hero-badge">
                ✨ Powered by Advanced Anomaly Detection
            </div>
        </div>
        
        <div style="text-align: center; margin-bottom: 3rem;">
            <h3>How it Works</h3>
            <p style="color: #666;">Three steps to deep financial clarity.</p>
        </div>
    """, unsafe_allow_html=True)

def display_how_it_works():
    c1, c2, c3 = st.columns(3)
    
    with c1:
        st.markdown("""
            <div class="glass-card">
                <div class="step-number">01</div>
                <h4>Seamless Ingestion</h4>
                <p style="font-size: 0.95rem; color: #444;">
                    Upload CSV or Excel files. Our engine automatically scrubs messy artifacts and maps 
                    complex headers to a standardized core schema.
                </p>
            </div>
        """, unsafe_allow_html=True)
        
    with c2:
        st.markdown("""
            <div class="glass-card">
                <div class="step-number">02</div>
                <h4>Integrity Scoring</h4>
                <p style="font-size: 0.95rem; color: #444;">
                    Data is run through <b>Deep Diagnostic Layers</b>—detecting unit mismatches, 
                    balance sheet parity issues, and structural volatility before analysis.
                </p>
            </div>
        """, unsafe_allow_html=True)
        
    with c3:
        st.markdown("""
            <div class="glass-card">
                <div class="step-number">03</div>
                <h4>Smart Intelligence</h4>
                <p style="font-size: 0.95rem; color: #444;">
                    Receive instant trend signals, risk assessments, and outlier-protected visualizations 
                    that reveal the true financial health of any target.
                </p>
            </div>
        """, unsafe_allow_html=True)

# Sidebar for file upload
st.sidebar.header("📁 Data Source")
uploaded_file = st.sidebar.file_uploader("Upload Financial Statements", type=["csv", "xlsx", "xls"])

if uploaded_file:
    try:
        # 1. Load Data with Spinner
        with st.spinner("📦 Loading and parsing file..."):
            raw_df, error = load_data(uploaded_file)
        
        if error:
            ui_error(f"Rejected: {error}")
        elif raw_df is None or raw_df.empty:
            ui_error("The uploaded file is empty or could not be read.")
        else:
            # Cache mapping across reruns
            if 'last_mapping' not in st.session_state:
                st.session_state.last_mapping = get_suggested_mapping(raw_df.columns.tolist())

            # 2. Column Mapping Step
            with st.expander("🛠️ Column Mapping & Validation", expanded=True):
                st.info("Ensure all fields are correctly mapped to our engine's core requirements.")
                
                mapping = {}
                cols = st.columns(2)
                input_cols = raw_df.columns.tolist()
                
                for i, field in enumerate(CORE_FIELDS):
                    col_idx = i % 2
                    with cols[col_idx]:
                        current_suggestion = st.session_state.last_mapping.get(field, "")
                        mapping[field] = st.selectbox(
                            f"Target Field: {field}",
                            options=[""] + input_cols,
                            index=(input_cols.index(current_suggestion) + 1) if current_suggestion in input_cols else 0,
                            key=f"map_{field}"
                        )
                
                run_analysis = st.button("🚀 Analyze Financials", type="primary", use_container_width=True)

            if run_analysis:
                st.session_state.last_mapping = mapping
                
                # 3. Process and Validate
                with st.spinner("⚙️ Running Validation & Analysis..."):
                    processed_df, missing = validate_and_map_columns(raw_df, mapping)
                    
                    if missing:
                        ui_error(f"Submission Stopped: Missing required fields: {', '.join(missing)}. Please update mapping.")
                    else:
                        # 4. Data Quality Check
                        dq_results = check_data_quality(processed_df)
                        
                        # Log anomalies for debugging as requested
                        if dq_results['anomalies'] or dq_results['warnings']:
                            logger.info(f"Data Health Scan - Status: {dq_results['status']}, Score: {dq_results['score']}")
                            for issue in dq_results['errors'] + dq_results['warnings'] + dq_results['anomalies']:
                                logger.warning(f"Diagnostic Hit: {issue}")
                        
                        # 5. Financials & Risks
                    fin_df = calculate_financials(processed_df)
                    trends = get_trend_labels(fin_df)
                    flags = detect_red_flags(fin_df)
                    risk_info = get_risk_assessment(flags)

                    # --- UI DASHBOARD ---
                    
                    # 1. New Professional Data Health Panel
                    st.markdown("---")
                    st.markdown("### 🏥 Data Health Diagnostic")
                    
                    # Define color based on status
                    health_color = "green" if dq_results['status'] == "Good" else "orange" if dq_results['status'] == "Needs Review" else "red"
                    
                    # Dashboard Hero for Health
                    st.markdown(f"""
                        <div style="background-color: #f0f2f6; padding: 20px; border-radius: 10px; border-left: 10px solid {health_color};">
                            <h2 style="margin: 0; color: #1f77b4;">Health Score: {dq_results['score']}/100</h2>
                            <p style="font-size: 1.1rem; color: #31333F;">Status: <strong>{dq_results['status']}</strong></p>
                            <p style="font-style: italic; color: #555;">{dq_results['summary']}</p>
                        </div>
                    """, unsafe_allow_html=True)
                    
                    # Detailed Issues/Warnings
                    with st.expander("🔍 View Detailed Diagnostic Log", expanded=(dq_results['status'] != "Good")):
                        if dq_results['errors']:
                            st.error("**Critical Issues Detected:**")
                            for err in dq_results['errors']:
                                st.markdown(f"- {err}")
                        
                        if dq_results['warnings']:
                            st.warning("**Diagnostic Warnings:**")
                            for warn in dq_results['warnings'] + dq_results['anomalies']:
                                st.markdown(f"- {warn}")
                                
                        st.info(f"**Volatility Assessment:** Data is classified as **{dq_results['volatility']}** based on margin consistency.")

                    st.markdown("---")

                    # 2. Key Insights & Trend Signals
                    st.subheader("💡 Strategic Trends")
                    tc1, tc2, tc3 = st.columns(3)
                    
                    def get_trend_color(label):
                        if "Growing" in label: return "green"
                        if "Declining" in label: return "red"
                        if "Volatile" in label: return "orange"
                        return "gray"

                    with tc1:
                        st.markdown(f"**Revenue Trend**")
                        st.markdown(f":{get_trend_color(trends['Revenue'])}[{trends['Revenue']}]")
                    with tc2:
                        st.markdown(f"**Profitability**")
                        st.markdown(f":{get_trend_color(trends['Profitability'])}[{trends['Profitability']}]")
                    with tc3:
                        st.markdown(f"**Debt Exposure**")
                        st.markdown(f":{get_trend_color(trends['Debt'])}[{trends['Debt']}]")
                    
                    st.divider()

                    # 3. Risk Assessment Summary
                    st.subheader("⚠️ Risk Profile")
                    
                    risk_map = {
                        "Low": ":green[Low]", 
                        "Moderate": ":orange[Moderate]", 
                        "High": ":red[High]"
                    }
                    display_risk = risk_map.get(risk_info['level'], risk_info['level'])
                    st.markdown(f"#### Overall Risk: {display_risk}")
                    
                    if risk_info['level'] == "Low":
                        st.success(risk_info['summary'])
                    elif risk_info['level'] == "Moderate":
                        st.warning(risk_info['summary'])
                    else:
                        st.error(risk_info['summary'])
                            
                    if flags:
                        st.markdown("### Financial Red Flags Detected")
                        for flag in flags:
                            with st.container():
                                st.markdown(f"**:red[{flag['rule']}]**")
                                st.markdown(f"_{flag['description']}_")
                                st.divider()
                    
                    # Tabs for Visualization
                    tab1, tab2, tab3 = st.tabs(["📊 Financial Visuals", "📋 Metric Table", "🔬 Processed Source"])
                    
                    with tab1:
                        if len(fin_df) < 2:
                            ui_warning("Visualizations require at least 2 years of data.")
                        else:
                            # Prepare outlier-safe data for charts
                            chart_data = prepare_chart_data(fin_df, 
                                ['Revenue', 'Net Profit', 'Total Debt', 'Equity', 'Operating Cash Flow'])
                            
                            c1, c2 = st.columns(2)
                            with c1:
                                st.plotly_chart(create_revenue_profit_chart(chart_data), use_container_width=True)
                                st.plotly_chart(create_debt_equity_chart(chart_data), use_container_width=True)
                            with c2:
                                st.plotly_chart(create_margin_chart(fin_df), use_container_width=True) # Margins are usually % and capped already
                                st.plotly_chart(create_cash_flow_chart(chart_data), use_container_width=True)
                        
                        with tab2:
                            # Clean display table
                            display_df = fin_df.copy()
                            # Format for display
                            for col in display_df.columns:
                                if col == 'Year': continue
                                display_df[col] = display_df[col].apply(lambda x: format_metric(x, 
                                    "percent" if "%" in col else ("ratio" if "Ratio" in col or "to" in col else "amount")))
                            
                            st.dataframe(display_df.set_index('Year'), use_container_width=True)
                        
                        with tab3:
                            st.dataframe(processed_df, use_container_width=True)

    except Exception as e:
        logger.error("Global UI failure", exc_info=True)
        ui_error("We could not process this request. Please check your data format or mapping.")
else:
    # Landing state
    display_hero()
    display_how_it_works()
    
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.info("💡 **Pro-Tip:** Check out the `/test_data` folder for samples showcasing how the engine detects high volatility and unit mismatches.")
