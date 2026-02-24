# Business Research Engine

A production-ready financial analysis tool built with Streamlit, Pandas, and Plotly.

## Features
- **Data Upload**: Supports CSV and Excel files.
- **Column Mapping**: Handles real-world datasets with different column names.
- **Financial Metrics**: Calculates Revenue Growth, Margins, Current Ratio, Debt-to-Equity, and more.
- **Risk Engine**: Identifies red flags (e.g., OCF divergence, high debt growth, declining margins).
- **Interactive Visualization**: Multi-year trend charts for key financial indicators.
- **Risk Scoring**: Categorizes companies as Low, Moderate, or High risk with explanations.

## Setup Instructions

1. **Clone/Download** the project directory.
2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Run the Application**:
   ```bash
   streamlit run app.py
   ```

## Project structure
- `app.py`: Main Streamlit application.
- `engine/`: Core logic package.
  - `metrics.py`: Financial ratio calculations.
  - `risk_engine.py`: Red flag detection logic.
  - `processor.py`: Data loading and column mapping.
- `utils/`: UI helpers.
  - `charts.py`: Plotly visualization logic.
- `sample_data.csv`: Example dataset with intentional red flags for demo.

## Sample Data
You can use the provided `sample_data.csv` to test the application. It contains 4 years of data and triggers several "Red Flags" (High Risk) to demonstrate the engine's capability.
