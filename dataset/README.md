# Dataset format

Upload a real CSV through the WDF-Net Settings page. The notebook
`HR_Workforce_Demand_Forecasting.ipynb` was not present in this repository,
so no notebook-specific assumptions were used beyond the documented monthly
schema.

## Monthly forecasting CSV

Required columns:

- `month`
- `department`
- `required_headcount`

Optional supported columns:

- `attrition_rate`
- `business_growth`
- `new_projects`

At least eight valid monthly rows are required for chronological training.
Employee-level datasets are accepted for analytics, but the system does not
invent historical month values or workforce demand.
