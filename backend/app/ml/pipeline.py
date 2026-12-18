import pickle
from dataclasses import dataclass
from math import ceil
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from app.ml.ridge import NumPyRidge


def metrics(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float | None]:
    actual = np.asarray(actual, dtype=float).reshape(-1)
    predicted = np.asarray(predicted, dtype=float).reshape(-1)
    if actual.size == 0:
        raise ValueError("Metrics require at least one observation.")
    errors = actual - predicted
    mae = float(np.mean(np.abs(errors)))
    rmse = float(np.sqrt(np.mean(errors ** 2)))
    nonzero = actual != 0
    mape = float(np.mean(np.abs(errors[nonzero] / actual[nonzero])) * 100) if nonzero.any() else None
    denominator = float(np.sum((actual - actual.mean()) ** 2))
    r2 = float(1 - np.sum(errors ** 2) / denominator) if denominator else None
    return {"mae": mae, "rmse": rmse, "mape": mape, "r2": r2}


def chronological_month_splits(months: pd.Series) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]:
    periods = pd.PeriodIndex(months, freq="M")
    unique_periods = periods.unique().sort_values()
    period_count = len(unique_periods)
    test_count = max(2, ceil(period_count * 0.2))
    validation_count = max(2, ceil(period_count * 0.2))
    training_count = period_count - validation_count - test_count
    if training_count < 3:
        raise ValueError("At least 8 distinct valid months are required for chronological train, validation, and test splits.")

    train_periods = unique_periods[:training_count]
    validation_periods = unique_periods[training_count:training_count + validation_count]
    test_periods = unique_periods[training_count + validation_count:]
    period_values = periods.to_numpy()
    train_mask = np.isin(period_values, train_periods)
    validation_mask = np.isin(period_values, validation_periods)
    test_mask = np.isin(period_values, test_periods)
    split_info = {
        "train_months": int(len(train_periods)),
        "validation_months": int(len(validation_periods)),
        "test_months": int(len(test_periods)),
        "train_rows": int(train_mask.sum()),
        "validation_rows": int(validation_mask.sum()),
        "test_rows": int(test_mask.sum()),
        "train_start": str(train_periods[0]),
        "train_end": str(train_periods[-1]),
        "validation_start": str(validation_periods[0]),
        "validation_end": str(validation_periods[-1]),
        "test_start": str(test_periods[0]),
        "test_end": str(test_periods[-1]),
    }
    return train_mask, validation_mask, test_mask, split_info


def _column_name(columns, candidates: tuple[str, ...]) -> str | None:
    return next((name for name in candidates if name in columns), None)


def _status_flag(value: Any, positive: set[str], negative: set[str]) -> bool | None:
    if pd.isna(value):
        return None
    normalized = str(value).strip().lower()
    if normalized in positive:
        return True
    if normalized in negative:
        return False
    return None


def workforce_summary(frame: pd.DataFrame) -> dict[str, Any]:
    df = frame.copy()
    df.columns = [str(column).strip().lower().replace(" ", "_") for column in df.columns]
    result: dict[str, Any] = {
        "total_workforce": None,
        "workforce_basis": None,
        "workforce_limitation": None,
        "department_distribution": [],
        "department_distribution_type": "records",
        "attrition_rate": None,
        "attrition_basis": None,
        "attrition_limitation": None,
    }
    department = _column_name(df.columns, ("department", "department_name", "business_unit"))
    month = _column_name(df.columns, ("month", "period"))
    headcount = _column_name(df.columns, ("headcount", "employee_count", "workforce_count"))

    if month and department:
        dates = pd.to_datetime(df[month], errors="coerce")
        dated = df.assign(_date=dates).dropna(subset=["_date", department])
        latest_period = dated["_date"].dt.to_period("M").max() if not dated.empty else None
        latest = dated[dated["_date"].dt.to_period("M") == latest_period].copy() if latest_period is not None else dated
        if headcount:
            headcount_rows = latest.copy()
            headcount_rows["_headcount"] = pd.to_numeric(headcount_rows[headcount], errors="coerce")
            headcount_rows = headcount_rows.dropna(subset=["_headcount"])
            if headcount_rows.empty:
                result["workforce_limitation"] = f"No valid {headcount} values are available for the latest month."
            elif headcount_rows.duplicated(subset=[department]).any():
                result["workforce_limitation"] = (
                    "Latest-month headcount has multiple rows for a department; aggregate the source to one row per department and month."
                )
            elif (headcount_rows["_headcount"] < 0).any():
                result["workforce_limitation"] = "Negative headcount values prevent a reliable workforce total."
            else:
                distribution = headcount_rows.groupby(department, dropna=True)["_headcount"].sum()
                result["total_workforce"] = int(round(float(distribution.sum())))
                result["workforce_basis"] = f"Sum of explicit {headcount} values for {latest_period}."
                result["department_distribution"] = [
                    {"name": str(name), "value": int(round(float(value)))}
                    for name, value in distribution.items()
                ]
                result["department_distribution_type"] = "headcount"
        elif not latest.empty:
            result["department_distribution"] = [
                {"name": str(name), "value": int(value)}
                for name, value in latest[department].value_counts().items()
            ]
            result["department_distribution_type"] = "records"
            result["workforce_limitation"] = "The monthly dataset has no explicit headcount column."
        else:
            result["workforce_limitation"] = "No valid monthly department records are available."

        rate_column = _column_name(df.columns, ("attrition_rate",))
        if rate_column and not latest.empty:
            rate_rows = latest.copy()
            rate_rows["_attrition_rate"] = pd.to_numeric(rate_rows[rate_column], errors="coerce")
            rate_rows = rate_rows.dropna(subset=["_attrition_rate"])
            if not rate_rows.empty:
                rates = rate_rows["_attrition_rate"].astype(float)
                if (rates < 0).any() or (rates > 100).any():
                    result["attrition_limitation"] = "Attrition rates must be between 0 and 100 percent (or between 0 and 1 as a fraction)."
                elif ((rates > 0) & (rates < 1)).any() and (rates > 1).any():
                    result["attrition_limitation"] = "Mixed fractional and percentage attrition_rate units cannot be aggregated safely."
                else:
                    scale = 100 if ((rates > 0) & (rates < 1)).any() else 1
                    normalized_rates = rates * scale
                    if len(rate_rows) == 1:
                        result["attrition_rate"] = float(normalized_rates.iloc[0])
                        result["attrition_basis"] = f"Reported attrition_rate for {latest_period}; fractional rates were converted to percent."
                    elif (
                        len(rate_rows) == latest[department].nunique()
                        and
                        headcount
                        and not rate_rows.duplicated(subset=[department]).any()
                        and pd.to_numeric(rate_rows[headcount], errors="coerce").gt(0).all()
                    ):
                        weights = pd.to_numeric(rate_rows[headcount], errors="coerce")
                        result["attrition_rate"] = float(np.average(normalized_rates, weights=weights))
                        result["attrition_basis"] = f"Headcount-weighted reported attrition_rate for {latest_period}; fractional rates were converted to percent."
                    else:
                        result["attrition_limitation"] = (
                            "Department attrition rates cannot be combined into an organization-wide rate without unique, positive headcount weights."
                        )
            else:
                result["attrition_limitation"] = "No valid attrition_rate values are available for the latest month."
        else:
            result["attrition_limitation"] = "The monthly dataset does not include reported attrition_rate values."
        return result

    employee_id = _column_name(
        df.columns,
        ("employee_id", "employeeid", "employee_number", "employeenumber", "employee_no", "emp_id"),
    )
    if department:
        result["department_distribution"] = [
            {"name": str(name), "value": int(value)}
            for name, value in df[department].fillna("Unknown").value_counts().items()
        ]

    if not employee_id:
        result["workforce_limitation"] = "A current headcount requires an explicit monthly headcount or employee identifier and employment status."
        result["attrition_limitation"] = "An attrition rate requires a reported attrition_rate or identifiable employee attrition records."
        return result

    status_column = _column_name(
        df.columns,
        ("employment_status", "employee_status", "status", "is_active", "active"),
    )
    attrition_column = _column_name(df.columns, ("attrition", "attrition_status", "left_company"))
    status_positive = {"active", "employed", "current", "yes", "true", "1"}
    status_negative = {"inactive", "terminated", "departed", "left", "no", "false", "0"}
    attrited_positive = {"yes", "true", "1", "left", "terminated", "departed", "attrited"}
    attrited_negative = {"no", "false", "0", "active", "employed", "current", "retained"}

    if status_column or attrition_column:
        state_column = status_column or attrition_column
        is_attrition = state_column == attrition_column
        positive = attrited_positive if is_attrition else status_positive
        negative = attrited_negative if is_attrition else status_negative
        values = df[[employee_id, state_column] + ([department] if department else [])].dropna(subset=[employee_id]).copy()
        values["_flag"] = values[state_column].map(lambda value: _status_flag(value, positive, negative))
        values = values.dropna(subset=["_flag"])
        employee_count = int(df[employee_id].dropna().nunique())
        classified_count = int(values[employee_id].nunique())
        if classified_count != employee_count:
            result["workforce_limitation"] = "Employment status is missing or unrecognized for some employee identifiers."
            if is_attrition:
                result["attrition_limitation"] = result["workforce_limitation"]
            return result
        if values.duplicated(subset=[employee_id]).any():
            conflicts = values.groupby(employee_id)["_flag"].nunique().gt(1)
            if conflicts.any():
                result["workforce_limitation"] = "Conflicting employment states exist for duplicate employee identifiers."
                result["attrition_limitation"] = result["workforce_limitation"]
                return result
            values = values.drop_duplicates(subset=[employee_id])

        if is_attrition:
            result["attrition_rate"] = float(values["_flag"].mean() * 100) if not values.empty else None
            result["attrition_basis"] = (
                "Observed attrition share of distinct employee IDs; this is not annualized."
                if not values.empty else None
            )
            active = values[~values["_flag"]]
            result["workforce_basis"] = "Distinct employees not marked attrited in the supplied records."
        else:
            active = values[values["_flag"]]
            if attrition_column:
                attrition_values = df[[employee_id, attrition_column]].dropna(subset=[employee_id]).copy()
                attrition_values["_attrited"] = attrition_values[attrition_column].map(
                    lambda value: _status_flag(value, attrited_positive, attrited_negative)
                )
                attrition_values = attrition_values.dropna(subset=["_attrited"])
                if attrition_values.groupby(employee_id)["_attrited"].nunique().gt(1).any():
                    result["attrition_limitation"] = "Conflicting attrition labels exist for duplicate employee identifiers."
                elif attrition_values[employee_id].nunique() != employee_count:
                    result["attrition_limitation"] = "Attrition status is missing or unrecognized for some employee identifiers."
                else:
                    attrition_values = attrition_values.drop_duplicates(subset=[employee_id])
                    result["attrition_rate"] = float(attrition_values["_attrited"].mean() * 100)
                    result["attrition_basis"] = "Observed attrition share of distinct employee IDs; this is not annualized."
        result["total_workforce"] = int(active[employee_id].nunique())
        result["workforce_basis"] = result["workforce_basis"] or "Distinct employees marked active in the supplied records."
        result["department_distribution_type"] = "employee_count"
        if department and not active.empty:
            result["department_distribution"] = [
                {"name": str(name), "value": int(value)}
                for name, value in active.groupby(department)[employee_id].nunique().items()
            ]
        if result["attrition_rate"] is None:
            result["attrition_limitation"] = "No interpretable attrition labels were present."
        return result

    result["workforce_limitation"] = "Employee identifiers are present, but no employment status is available to identify current employees."
    result["attrition_limitation"] = "No interpretable attrition status is available."
    return result


@dataclass
class DatasetSummary:
    rows: int
    columns: int
    missing: dict[str, int]
    duplicate_rows: int
    invalid_values: dict[str, int]
    cleaning_summary: dict[str, int]
    departments: dict[str, int]
    correlations: dict[str, float]
    suitable_monthly_forecast: bool
    limitation: str | None


def validate_and_summarize(df: pd.DataFrame) -> DatasetSummary:
    numeric = df.select_dtypes(include=[np.number])
    correlations: dict[str, float] = {}
    if numeric.shape[1] >= 2:
        corr = numeric.corr(numeric_only=True)
        target = "required_headcount" if "required_headcount" in corr else None
        if target:
            correlations = {
                str(col): float(value)
                for col, value in corr[target].drop(labels=[target]).items()
                if pd.notna(value)
            }

    invalid: dict[str, int] = {}
    value_ranges = {
        "attrition_rate": (0, 100),
        "business_growth": (-100, 500),
        "new_projects": (0, None),
        "required_headcount": (0, None),
        "headcount": (0, None),
    }
    for column, (minimum, maximum) in value_ranges.items():
        if column in df:
            numeric_values = pd.to_numeric(df[column], errors="coerce")
            invalid[column] = int(
                (numeric_values.isna() & df[column].notna()).sum()
                + (numeric_values < minimum).sum()
                + ((numeric_values > maximum).sum() if maximum is not None else 0)
            )

    department_column = "department" if "department" in df else None
    departments = {}
    if department_column:
        departments = {str(k): int(v) for k, v in df[department_column].value_counts(dropna=False).items()}

    lower = {str(c).strip().lower().replace(" ", "_") for c in df.columns}
    monthly_columns = {"month", "department", "required_headcount"}
    suitable = monthly_columns.issubset(lower)
    limitation = None
    if suitable:
        valid_month = pd.to_datetime(df["month"], errors="coerce") if "month" in df else pd.Series(dtype="float64")
        suitable = valid_month.dt.to_period("M").nunique() >= 8
        if not suitable:
            limitation = "At least 8 distinct valid months are required for chronological train, validation, and test splits."
    else:
        limitation = "The dataset does not contain a valid monthly required_headcount schema. No forecast is produced until monthly historical demand is available."

    cleaning = {
        "rows_removed": 0,
        "missing_values": int(df.isna().sum().sum()),
        "duplicate_rows_found": int(df.duplicated().sum()),
    }
    return DatasetSummary(
        rows=int(len(df)),
        columns=int(len(df.columns)),
        missing={str(k): int(v) for k, v in df.isna().sum().items()},
        duplicate_rows=int(df.duplicated().sum()),
        invalid_values=invalid,
        cleaning_summary=cleaning,
        departments=departments,
        correlations=correlations,
        suitable_monthly_forecast=bool(suitable),
        limitation=limitation,
    )


class ForecastEngine:
    def __init__(self, model_dir: str = "ml_models"):
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(parents=True, exist_ok=True)
        self.models: dict[str, dict[str, Any]] = {}
        self.datasets: dict[str, pd.DataFrame] = {}

    def load_dataset(self, dataset_id: str, df: pd.DataFrame) -> DatasetSummary:
        df = df.copy()
        df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
        self.datasets[dataset_id] = df
        return validate_and_summarize(df)

    def train(self, dataset_id: str) -> dict[str, Any]:
        df = self.datasets.get(dataset_id)
        if df is None:
            raise ValueError("Dataset is not loaded")

        required = {"month", "department", "required_headcount"}
        if not required.issubset(set(df.columns)):
            raise ValueError("Monthly schema requires month, department, and required_headcount.")

        df = df.copy()
        df["month"] = pd.to_datetime(df["month"], errors="coerce")
        df["required_headcount"] = pd.to_numeric(df["required_headcount"], errors="coerce")
        df = df.dropna(subset=["month", "department", "required_headcount"]).sort_values(["month", "department"])
        if (df["required_headcount"] < 0).any():
            raise ValueError("required_headcount cannot contain negative values.")
        duplicate_rows_removed = int(df.duplicated().sum())
        df = df.drop_duplicates().copy()
        if df.duplicated(subset=["month", "department"]).any():
            raise ValueError("Monthly data must contain at most one distinct row per month and department.")

        train_mask, validation_mask, test_mask, split_info = chronological_month_splits(df["month"])

        departments = sorted(df["department"].astype(str).unique())
        department_codes = {name: index for index, name in enumerate(departments)}
        df["department_code"] = df["department"].astype(str).map(department_codes)
        df["time_index"] = ((df["month"] - df["month"].min()).dt.days / 30.4375).astype(float)

        feature_columns = [column for column in ("department_code", "time_index", "attrition_rate", "business_growth", "new_projects") if column in df]
        raw_features = df[feature_columns].apply(pd.to_numeric, errors="coerce")
        y = df["required_headcount"].to_numpy(dtype=float)
        x_train_frame = raw_features.loc[train_mask]
        train_medians = x_train_frame.median().fillna(0.0)
        x_train = x_train_frame.fillna(train_medians).to_numpy(dtype=float)
        y_train = y[train_mask]
        x_validation = raw_features.loc[validation_mask].fillna(train_medians).to_numpy(dtype=float)
        y_validation = y[validation_mask]
        y_test = y[test_mask]

        best_alpha = None
        best_validation_metrics = None
        candidates = []
        for alpha in (0.001, 0.01, 0.1, 1.0, 10.0, 100.0):
            model = NumPyRidge(alpha).fit(x_train, y_train)
            validation_predictions = model.predict(x_validation)
            validation_result = metrics(y_validation, validation_predictions)
            candidates.append({"name": "NumPy Ridge", "alpha": alpha, **validation_result})
            if best_validation_metrics is None or validation_result["rmse"] < best_validation_metrics["rmse"]:
                best_alpha = alpha
                best_validation_metrics = validation_result

        train_validation_mask = train_mask | validation_mask
        x_train_validation_frame = raw_features.loc[train_validation_mask]
        train_validation_medians = x_train_validation_frame.median().fillna(0.0)
        x_train_validation = x_train_validation_frame.fillna(train_validation_medians).to_numpy(dtype=float)
        x_test = raw_features.loc[test_mask].fillna(train_validation_medians).to_numpy(dtype=float)
        test_model = NumPyRidge(best_alpha).fit(x_train_validation, y[train_validation_mask])
        test_predictions = test_model.predict(x_test)
        test_metrics = metrics(y_test, test_predictions)

        actual_vs_predicted = [
            {"month": str(month), "department": department, "actual": float(actual), "predicted": float(pred)}
            for month, department, actual, pred in zip(
                df.loc[test_mask, "month"].dt.strftime("%Y-%m"),
                df.loc[test_mask, "department"],
                y_test,
                test_predictions,
            )
        ]

        full_medians = raw_features.median().fillna(0.0)
        x_full = raw_features.fillna(full_medians).to_numpy(dtype=float)
        final_model = NumPyRidge(best_alpha).fit(x_full, y)
        state = {
            "model": final_model,
            "department_codes": department_codes,
            "feature_columns": feature_columns,
            "feature_medians": full_medians.to_dict(),
            "minimum_month": df["month"].min(),
            "maximum_month": df["month"].max(),
            "departments": departments,
            "test_metrics": test_metrics,
        }
        self.models[dataset_id] = state
        with open(self.model_dir / f"{dataset_id}.pkl", "wb") as file:
            pickle.dump(state, file)

        return {
            "trained": True,
            "model": "NumPy Ridge",
            "model_type": "ridge",
            "metrics": test_metrics,
            "test_metrics": test_metrics,
            "validation_metrics": best_validation_metrics,
            "candidate_comparison": candidates,
            "hyperparameter_selection": "Lowest validation RMSE; test data was not used for selection.",
            "departments": departments,
            "rows": int(len(df)),
            "duplicate_rows_removed": duplicate_rows_removed,
            "split_info": split_info,
            "selected_alpha": best_alpha,
            "actual_vs_predicted": actual_vs_predicted,
            "feature_columns": feature_columns,
        }

    def forecast(self, dataset_id: str, department: str, months: int, business_growth: float, attrition_rate: float, new_projects: int) -> dict[str, Any]:
        state = self.models.get(dataset_id)
        if state is None:
            model_path = self.model_dir / f"{dataset_id}.pkl"
            if model_path.exists():
                with open(model_path, "rb") as file:
                    state = pickle.load(file)
                self.models[dataset_id] = state
            else:
                raise ValueError("No trained model exists for this dataset.")

        if department not in state["department_codes"]:
            raise ValueError("Department is not present in the training dataset.")

        model: NumPyRidge = state["model"]
        features = state["feature_columns"]
        last_time = float(((state["maximum_month"] - state["minimum_month"]).days / 30.4375))
        department_code = state["department_codes"][department]
        trend = []
        uncertainty = []
        baseline = None
        for step in range(1, months + 1):
            values = {
                "department_code": department_code,
                "time_index": last_time + step,
                "attrition_rate": attrition_rate,
                "business_growth": business_growth,
                "new_projects": new_projects,
            }
            row = np.array([[values[column] for column in features]], dtype=float)
            headcount = max(0.0, float(model.predict(row)[0]))
            if baseline is None:
                baseline = headcount
            trend.append(headcount)
            evaluation_metrics = state.get("test_metrics", state.get("validation_metrics", {}))
            rmse = float(evaluation_metrics.get("rmse") or 0.0)
            uncertainty.append(rmse * (1 + step * 0.08))

        start = state["maximum_month"]
        forecast_rows = []
        for step, (value, error) in enumerate(zip(trend, uncertainty), start=1):
            forecast_month = start + pd.DateOffset(months=step)
            forecast_rows.append({
                "month": forecast_month.strftime("%Y-%m"),
                "predicted": round(value),
                "lower": max(0, round(value - 1.96 * error)),
                "upper": round(value + 1.96 * error),
            })

        return {
            "department": department,
            "predicted_headcount": round(trend[-1]),
            "baseline_headcount": round(baseline),
            "forecast": forecast_rows,
            "uncertainty": {"method": "1.96 x test RMSE", "source": "Chronological test holdout (out-of-sample)"},
            "metrics": state.get("test_metrics", state.get("validation_metrics")),
            "explanation": (
                f"The NumPy Ridge model uses time index and department, plus business growth, "
                f"attrition rate, and new projects where those columns were present."
            ),
        }
