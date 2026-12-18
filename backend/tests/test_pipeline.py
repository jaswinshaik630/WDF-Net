import pandas as pd

from app.ml.pipeline import ForecastEngine, chronological_month_splits, workforce_summary


def test_ridge_trains_with_monthly_schema(tmp_path):
    frame = pd.DataFrame({
        "month": [f"2025-{month:02d}-01" for month in range(1, 13)],
        "department": ["Engineering"] * 12,
        "required_headcount": list(range(100, 112)),
        "attrition_rate": [3.0] * 12,
        "business_growth": [5.0] * 12,
        "new_projects": list(range(12)),
    })
    engine = ForecastEngine(str(tmp_path))
    summary = engine.load_dataset("test", frame)
    assert summary.suitable_monthly_forecast
    result = engine.train("test")
    assert result["trained"]
    assert result["metrics"] == result["test_metrics"]
    assert result["split_info"]["train_months"] + result["split_info"]["validation_months"] + result["split_info"]["test_months"] == 12
    assert result["split_info"]["train_end"] < result["split_info"]["validation_start"]
    assert result["split_info"]["validation_end"] < result["split_info"]["test_start"]
    assert len(result["actual_vs_predicted"]) == result["split_info"]["test_rows"]
    assert result["hyperparameter_selection"].startswith("Lowest validation RMSE")
    forecast = engine.forecast("test", "Engineering", 3, 5.0, 3.0, 2)
    assert forecast["predicted_headcount"] >= 0
    assert forecast["metrics"] == result["test_metrics"]


def test_splits_keep_all_departments_in_the_same_month_partition():
    months = pd.to_datetime(
        [f"2025-{month:02d}-01" for month in range(1, 13)] * 2
    )
    train, validation, test, info = chronological_month_splits(pd.Series(months))
    for mask in (train, validation, test):
        assert mask.sum() % 2 == 0
    assert info["train_rows"] + info["validation_rows"] + info["test_rows"] == len(months)
    assert not (train & validation).any()
    assert not (validation & test).any()


def test_workforce_summary_requires_actual_headcount_not_monthly_record_count():
    frame = pd.DataFrame({
        "month": ["2025-01-01", "2025-01-01"],
        "department": ["Engineering", "Sales"],
        "required_headcount": [100, 50],
        "attrition_rate": [4.0, 8.0],
    })
    summary = workforce_summary(frame)
    assert summary["total_workforce"] is None
    assert summary["department_distribution_type"] == "records"
    assert summary["attrition_rate"] is None


def test_monthly_headcount_and_attrition_are_weighted_from_latest_month():
    frame = pd.DataFrame({
        "month": ["2025-01-01", "2025-01-01", "2025-02-01", "2025-02-01"],
        "department": ["Engineering", "Sales", "Engineering", "Sales"],
        "headcount": [90, 280, 100, 300],
        "required_headcount": [95, 290, 105, 310],
        "attrition_rate": [10, 20, 10, 20],
    })
    summary = workforce_summary(frame)
    assert summary["total_workforce"] == 400
    assert summary["attrition_rate"] == 17.5
    assert summary["department_distribution_type"] == "headcount"
    assert {item["name"]: item["value"] for item in summary["department_distribution"]} == {
        "Engineering": 100,
        "Sales": 300,
    }


def test_dataset_without_monthly_forecast_columns_is_not_forecastable(tmp_path):
    frame = pd.DataFrame({"department": []})
    engine = ForecastEngine(str(tmp_path))
    summary = engine.load_dataset("not-monthly", frame)
    assert not summary.suitable_monthly_forecast
