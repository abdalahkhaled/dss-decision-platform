# Decision Support System (DSS) Platform

An interactive Decision Support System platform that solves any user-defined business decision problem using two complementary techniques:
1. **Analytic Hierarchy Process (AHP)** — pairwise criteria comparison, Consistency Ratio (`CR < 0.10`) check, weighted scoring, and sensitivity analysis.
2. **Decision Analysis under Uncertainty & Risk (EMV)** — financial Payoff Table, Opportunity Loss (Regret) Table, `EMV`, `Maximax`, `Maximin`, `Laplace`, `Hurwicz`, and `Minimax Regret`.

When both techniques are run on the same problem, the platform compares their outcomes, diagnoses why they agree or differ, and generates actionable recommendations.

---

## Project Structure

- **`app.py`** — Main **Streamlit** web application (multi-step wizard UI, Plotly visualizations, Nile Paper theme, CSV & Executive Report export).
- **`dss_platform.py`** — Core calculation engine (`run_ahp`, `run_uncertainty_emv`, `compare_techniques`) and standalone **Terminal CLI**.
- **`.streamlit/config.toml`** — Custom color palette (`Nile paper`) configuration for Streamlit.

*(Legacy prototypes kept for reference: `ahp_dynamic.py`, `Uncertainity & EMV.py`)*

---

## How to Run

### 1. Install Dependencies
```bash
pip install numpy pandas streamlit plotly
```

### 2. Run the Web Application (Recommended)
```bash
streamlit run app.py
```

### 3. Run the Terminal CLI Version
```bash
python dss_platform.py
```
