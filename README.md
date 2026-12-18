# WDF-Net

WDF-Net is a full-stack workforce demand forecasting platform built for
B.Tech project demonstrations and production-style academic research.

## Features

- JWT registration and login
- Secure CSV upload and dataset validation
- MongoDB persistence with a process-local development fallback
- NumPy Ridge Regression with chronological train/test splitting
- Genuine MAE, RMSE, MAPE, and R² metrics
- Department workforce forecasting and uncertainty ranges
- Employee and department analytics
- PDF, Excel, and CSV report exports
- React, Tailwind CSS, Framer Motion, Recharts, and Lucide interface

## Project structure

```text
WDF-Net/
  frontend/src/pages
  frontend/src/layouts
  frontend/src/services
  backend/app/api
  backend/app/core
  backend/app/database
  backend/app/ml
  backend/app/models
  backend/tests
  dataset/
  ml_models/
  reports/
```

## Dataset requirements

Monthly forecasting requires real historical rows containing:

```text
month,department,required_headcount,attrition_rate,business_growth,new_projects
```

At least eight distinct valid months are required. Employee-level datasets can
be analyzed for distributions, but WDF-Net does not fabricate month values or
demand values from such data. A current workforce total is shown only when
explicit monthly `headcount` values or identifiable employee records with
interpretable employment status are present. Monthly `required_headcount` is
forecast demand, not current workforce.

An organization-wide monthly attrition rate is calculated from the latest
month's reported rates and weighted by explicit department headcount. Without
weights, the overall metric is shown as unavailable when multiple departments
are present. Employee-level attrition labels are reported as an observed share
of distinct employee IDs and are not annualized.

The uploaded repository did not contain
`HR_Workforce_Demand_Forecasting.ipynb`, so the notebook workflow could not be
inspected. The implementation follows the monthly schema described in the
project requirements and provides a flexible column-normalization layer.

## Machine learning methodology

The only forecasting model is a custom Ridge Regression implementation solved
with NumPy. The pipeline:

1. Normalizes column names.
2. Parses monthly dates.
3. Encodes departments numerically.
4. Creates a chronological time index.
5. Splits whole months chronologically into training, validation, and test sets.
6. Fits and imputes candidates using training data only; selects Ridge alpha
   using validation RMSE.
7. Reports MAE, RMSE, MAPE, and R² on the untouched test period.
8. Refits the selected model on all available history for future forecasts and
   saves it with Python pickle.
9. Generates uncertainty bands from the out-of-sample test RMSE.

No Random Forest, XGBoost, ARIMA, or LSTM model is used.

## Run with MongoDB

```powershell
docker compose up -d
Copy-Item backend/.env.example backend/.env
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
cd backend
python -m uvicorn app.main:app --reload
```

Backend: `http://localhost:8000`
API docs: `http://localhost:8000/docs`

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend: `http://localhost:5173`

If MongoDB is unavailable, the backend starts successfully and uses isolated
process-local storage. Restarting the backend clears that development data.

## Train

1. Register or log in.
2. Upload a real monthly CSV in Settings.
3. Open Model Lab and choose Train model.
4. Open Workforce forecasting and run a prediction.

## Test

```powershell
cd backend
pytest -q
```

```powershell
cd frontend
npm run build
```

## API overview

- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/datasets/upload`
- `GET /api/datasets`
- `POST /api/models/train?dataset_id=...`
- `POST /api/forecast?dataset_id=...`
- `GET /api/forecast/history`
- `GET /api/analytics/dashboard?dataset_id=...`
- `GET /api/analytics/employee?dataset_id=...`
- `GET /api/reports/{csv|xlsx|pdf}?dataset_id=...`

## Security note

Replace `JWT_SECRET` in `backend/.env` before deployment. Configure MongoDB
authentication and HTTPS for production use.
