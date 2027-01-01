"""Prepare data for withdrawal prediction."""

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

TARGET_COLUMN = "withdrawal_risk"
GROUP_COLUMN = "student_key"

NUMERIC_FEATURES = [
    "total_clicks",
    "active_days",
    "unique_resources",
    "activity_type_diversity",
    "average_daily_clicks",
    "week_1_clicks",
    "week_2_clicks",
    "week_3_clicks",
    "week_4_clicks",
    "registration_day",
    "previous_attempts",
    "studied_credits",
    "module_duration",
]

CATEGORICAL_FEATURES = [
    "code_module",
    "code_presentation",
    "age_band",
    "highest_education",
]

FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES
REQUIRED_COLUMNS = FEATURE_COLUMNS + [GROUP_COLUMN, TARGET_COLUMN]


class PreprocessingError(ValueError):
    pass


def extract_features_target_groups(dataframe):
    if dataframe.empty:
        raise PreprocessingError("Dataset is empty.")

    missing = set(REQUIRED_COLUMNS) - set(dataframe.columns)
    if missing:
        raise PreprocessingError(f"Missing columns: {sorted(missing)}")

    data = dataframe[REQUIRED_COLUMNS]

    if data.isnull().values.any():
        raise PreprocessingError("Dataset contains missing values.")

    if not data[TARGET_COLUMN].isin([0, 1]).all():
        raise PreprocessingError("Target must contain only 0 and 1.")

    return (
        data[FEATURE_COLUMNS].copy(),
        data[TARGET_COLUMN].copy(),
        data[GROUP_COLUMN].copy(),
    )


def build_preprocessor():
    return ColumnTransformer(
        [
            ("numeric", StandardScaler(), NUMERIC_FEATURES),
            (
                "categorical",
                OneHotEncoder(handle_unknown="ignore"),
                CATEGORICAL_FEATURES,
            ),
        ]
    )
