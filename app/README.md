# Money Mule Detector

ML-based financial fraud detection dashboard built with Streamlit.

## Run locally

From the project root, activate your virtual environment and run:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app/app.py
```

Open the local URL printed by Streamlit (usually `http://localhost:8501`).

## Project structure

```text
Money_Mule_Detector/
├── app/
│   ├── app.py
│   ├── pages/
│   │   ├── overview.py
│   │   ├── transaction_alerts.py
│   │   ├── account_investigation.py
│   │   ├── ring_visualisation.py
│   │   ├── ai_explanation.py
│   │   └── model_comparison.py
│   └── utils/
│       └── data_loader.py
├── outputs/
│   ├── demo/
│   │   ├── demo_transaction_scores.csv
│   │   ├── demo_account_risk_public.csv
│   │   └── demo_model_comparison.csv
│   └── metrics/
│       └── model_1b_shap_importance.csv
└── ML_HANDOFF.md
```

## Data interpretation and safeguards

- The transaction CSV is a curated 2,000-record test sample: 1,000 highest-risk transactions and 1,000 additional sampled transactions. Dashboard counts and charts describe this sample only.
- The public account file is `demo_account_risk_public.csv`. Ground-truth/evaluation labels are not loaded or displayed.
- `ML_Risk_Score` is a ranking score, not a calibrated probability.
- `ML_Account_Risk` is a prioritisation score (maximum incident transaction score for the account), not a confirmed account-level probability.
- Incoming and outgoing monetary amounts are grouped by currency. Values in different currencies are not added together because no FX conversion output was supplied.
- Model Comparison shows test AP only for models with an available full-test evaluation. GraphSAGE is labelled as a historical subset baseline.
- AI Explanation displays global SHAP summaries. Per-transaction SHAP contributions were not included in the supplied outputs.
- Ring Visualisation remains pending until Member C's V2 graph outputs are finalised and verified. The page does not display fabricated graph data.

## Refreshing data

Replace the CSV files in the same `outputs/demo/` and `outputs/metrics/` locations, then use Streamlit's **Rerun** or restart the app to reload cached data.
