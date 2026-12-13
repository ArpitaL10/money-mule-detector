
# Member B - Machine Learning Handoff

## 1. Selected model

Model: XGBoost History - ACH
Features: 52
Validation Average Precision: 0.314924
Test Average Precision: 0.292424

The model uses transaction attributes and historical sender/receiver
activity features. Payment Format ACH was excluded.

The test set was chronological and was not used for model selection
or hyperparameter tuning.

## 2. Dashboard demo files

### demo_transaction_scores.csv
Location: outputs/demo/

Contains 2,000 test transactions:
- 1,000 highest-risk transactions
- 1,000 additional sampled transactions

Important columns:
- Transaction_ID
- Timestamp
- From_Node
- To_Node
- Amount Received
- Amount Paid
- Payment Format
- ML_Risk_Score

### demo_account_risk.csv
Location: outputs/demo/

Contains 1,000 test accounts:
- 500 highest-risk accounts
- 500 additional sampled accounts

Important columns:
- Node_ID
- ML_Account_Risk
- Mean_Incident_Risk
- Incident_Transaction_Count

Do not display Account_Label or Positive_Transaction_Count
in the public-facing dashboard. These are evaluation labels.

### demo_model_comparison.csv
Location: outputs/demo/

Contains validation AP and available test AP results for
the evaluated ML models.

GraphSAGE is a historical subset baseline and must not be
presented as a comparable full-test result.

## 3. Full evaluation files

- outputs/metrics/final_model_evaluation.json
- outputs/metrics/final_test_no_ach_topk.csv
- outputs/metrics/final_test_account_topk.csv
- outputs/metrics/model_1b_shap_importance.csv

## 4. Interpretation

ML_Risk_Score is a model-generated transaction ranking score.
It is not a calibrated probability of criminal activity.

ML_Account_Risk is the maximum incident transaction score
for that account. It is a prioritisation score, not a
confirmed account-level probability.

A positive account label means the account participated in
at least one laundering-labelled transaction. It does not
establish confirmed mule status.

## 5. Test operational results

Transaction-level:
- Top 1% alert precision: 11.70%
- Top 1% alert recall: 66.11%
- Top 5% alert recall: 89.26%

Account-level:
- Top 1% account precision: 25.08%
- Top 1% account recall: 40.65%
- Top 5% account recall: 69.71%

## 6. Dashboard guidance

- Use demo files for the public demo.
- Keep ground-truth labels out of public-facing views.
- Show ML scores as risk rankings, not probabilities.
- Clearly distinguish ML alerts from graph-rule flags.
- Do not describe preliminary graph components as confirmed
  money mule rings.
