"""Split data by student to prevent data leakage."""

from sklearn.model_selection import StratifiedGroupKFold

from ml.src.preprocessing import GROUP_COLUMN, TARGET_COLUMN


class SplittingError(ValueError):
    pass


def validate_data(dataframe, n_splits):
    if dataframe.empty:
        raise SplittingError("Dataset is empty.")

    if GROUP_COLUMN not in dataframe or TARGET_COLUMN not in dataframe:
        raise SplittingError("Student ID or target column is missing.")

    if dataframe[[GROUP_COLUMN, TARGET_COLUMN]].isnull().values.any():
        raise SplittingError("Student IDs and targets cannot be missing.")

    if not dataframe[TARGET_COLUMN].isin([0, 1]).all():
        raise SplittingError("Target must contain only 0 and 1.")

    if dataframe[TARGET_COLUMN].nunique() != 2:
        raise SplittingError("Both target classes must be present.")

    if n_splits < 2:
        raise SplittingError("At least 2 splits are required.")

    if dataframe[GROUP_COLUMN].nunique() < n_splits:
        raise SplittingError("Not enough distinct students for splitting.")


def create_grouped_holdout(
    dataframe,
    *,
    n_splits=5,
    random_state=42,
):
    """Create development and test datasets with separate students."""

    validate_data(dataframe, n_splits)

    splitter = StratifiedGroupKFold(
        n_splits=n_splits,
        shuffle=True,
        random_state=random_state,
    )

    try:
        train_indices, test_indices = next(
            splitter.split(
                dataframe,
                dataframe[TARGET_COLUMN],
                dataframe[GROUP_COLUMN],
            )
        )
    except ValueError as error:
        raise SplittingError(str(error)) from error

    development = dataframe.iloc[train_indices].reset_index(drop=True)
    test = dataframe.iloc[test_indices].reset_index(drop=True)

    return development, test


def iter_grouped_cv_splits(
    development,
    *,
    n_splits=5,
    random_state=43,
):
    """Create student-separated cross-validation folds."""

    validate_data(development, n_splits)

    splitter = StratifiedGroupKFold(
        n_splits=n_splits,
        shuffle=True,
        random_state=random_state,
    )

    try:
        for train_indices, validation_indices in splitter.split(
            development,
            development[TARGET_COLUMN],
            development[GROUP_COLUMN],
        ):
            train = development.iloc[train_indices].reset_index(drop=True)
            validation = development.iloc[validation_indices].reset_index(drop=True)

            yield train, validation

    except ValueError as error:
        raise SplittingError(str(error)) from error
