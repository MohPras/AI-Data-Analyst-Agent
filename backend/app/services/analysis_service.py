
import pandas as pd
import math

from app.services.preprocessing_service import validate_columns


def validate_dataframe(df: pd.DataFrame) -> None:
    """Memastikan DataFrame valid dan tidak kosong."""

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Dataset harus berupa DataFrame.")

    if df.empty:
        raise ValueError("Dataset tidak boleh kosong.")

    if not df.columns.is_unique:
        raise ValueError("Nama kolom tidak boleh duplikat.")


def validate_numeric_columns(
    df: pd.DataFrame,
    columns: list[str]
) -> None:
    """Memastikan seluruh kolom yang dipilih bertipe numerik."""

    validate_dataframe(df)

    if not columns:
        raise ValueError("Kolom tidak boleh kosong.")

    validate_columns(df, columns)

    invalid_columns = [
        column
        for column in columns
        if (
            not pd.api.types.is_numeric_dtype(df[column])
            or pd.api.types.is_bool_dtype(df[column])
            or pd.api.types.is_complex_dtype(df[column])
        )
    ]

    if invalid_columns:
        raise ValueError(
            f"Kolom harus bertipe numerik: {invalid_columns}"
        )


def get_numeric_columns(
    df: pd.DataFrame
) -> list[str]:
    """Mendapatkan daftar kolom numerik."""

    validate_dataframe(df)

    return [
        column
        for column in df.columns
        if (
            pd.api.types.is_numeric_dtype(df[column])
            and not pd.api.types.is_bool_dtype(df[column])
            and not pd.api.types.is_complex_dtype(df[column])
        )
    ]


def get_categorical_columns(
    df: pd.DataFrame
) -> list[str]:
    """Mendapatkan daftar kolom kategorikal."""

    validate_dataframe(df)

    return df.select_dtypes(
        include=["object", "string", "category", "bool"]
    ).columns.tolist()


def get_analysis_summary(
    df: pd.DataFrame
) -> dict:
    """Mendapatkan ringkasan dataset untuk analisis."""

    validate_dataframe(df)

    numeric_columns = get_numeric_columns(df)
    categorical_columns = get_categorical_columns(df)

    datetime_columns = [
        column
        for column in df.columns
        if pd.api.types.is_datetime64_any_dtype(df[column])
    ]

    return {
        "total_rows": int(df.shape[0]),
        "total_columns": int(df.shape[1]),
        "column_names": df.columns.tolist(),
        "numeric_columns": numeric_columns,
        "categorical_columns": categorical_columns,
        "datetime_columns": datetime_columns,
        "total_missing_values": int(
            df.isna().sum().sum()
        ),
        "duplicate_rows": int(
            df.duplicated().sum()
        ),
        "data_types": {
            column: str(dtype)
            for column, dtype in df.dtypes.items()
        }
    }


def descriptive_statistics(
    df: pd.DataFrame,
    columns: list[str] | None = None,
    ddof: int = 0
) -> dict:
    """
    Menghasilkan descriptive statistics
    untuk kolom numerik.

    ddof:
        0 untuk population statistics.
        1 untuk sample statistics.
    """

    validate_dataframe(df)

    if ddof not in {0, 1}:
        raise ValueError("ddof harus 0 atau 1.")

    if columns is None:
        columns = get_numeric_columns(df)

    validate_numeric_columns(df, columns)

    if len(columns) != len(set(columns)):
        raise ValueError("Kolom tidak boleh duplikat.")

    def safe_number(value):
        """Mengubah hasil numerik menjadi JSON-safe."""

        if pd.isna(value):
            return None

        if not math.isfinite(float(value)):
            return None

        if hasattr(value, "item"):
            return value.item()

        return value

    statistics = {}

    for column in columns:

        series = df[column]

        valid = series.dropna()

        if not all(
            math.isfinite(float(value))
            for value in valid
        ):
            raise ValueError(
                f"Kolom '{column}' memiliki nilai Infinity."
            )

        q1 = valid.quantile(0.25)
        q2 = valid.quantile(0.50)
        q3 = valid.quantile(0.75)

        minimum = valid.min()
        maximum = valid.max()

        statistics[column] = {
            "count": int(valid.count()),
            "missing": int(series.isna().sum()),
            "sum": safe_number(
                valid.sum(min_count=1)
            ),
            "mean": safe_number(valid.mean()),
            "median": safe_number(valid.median()),
            "mode": [
                safe_number(value)
                for value in valid.mode().tolist()
            ],
            "min": safe_number(minimum),
            "max": safe_number(maximum),
            "range": safe_number(
                maximum - minimum
            ),
            "variance": safe_number(
                valid.var(ddof=ddof)
            ),
            "std": safe_number(
                valid.std(ddof=ddof)
            ),
            "q1": safe_number(q1),
            "q2": safe_number(q2),
            "q3": safe_number(q3),
            "iqr": safe_number(q3 - q1),
            "skewness": safe_number(
                valid.skew()
            ),
            "kurtosis": safe_number(
                valid.kurt()
            )
        }

    return {
        "analysis_type": "descriptive_statistics",
        "total_rows": int(df.shape[0]),
        "analyzed_columns": columns,
        "ddof": ddof,
        "statistics": statistics
    }


SUPPORTED_AGGREGATIONS = {
    "sum",
    "count",
    "size",
    "mean",
    "median",
    "min",
    "max",
    "std",
    "var",
    "nunique",
    "first",
    "last"
}


NUMERIC_AGGREGATIONS = {
    "sum",
    "mean",
    "median",
    "std",
    "var"
}


def to_json_safe(value):
    """Mengubah scalar value menjadi JSON-safe."""

    if pd.isna(value):
        return None

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, float):
        if not math.isfinite(value):
            return None

    return value


def aggregate_dataset(
    df: pd.DataFrame,
    aggregations: list[dict[str, str]],
    ddof: int = 0
) -> dict:
    """
    Menjalankan satu atau beberapa operasi aggregation
    terhadap dataset.

    aggregations:
        Daftar konfigurasi yang berisi:
        - column
        - operation
        - alias (opsional)

    ddof:
        0 untuk population statistics.
        1 untuk sample statistics.
    """

    validate_dataframe(df)

    if not aggregations:
        raise ValueError(
            "Aggregation tidak boleh kosong."
        )

    if ddof not in {0, 1}:
        raise ValueError("ddof harus 0 atau 1.")

    results = {}

    executed_aggregations = []

    for aggregation in aggregations:

        if not isinstance(aggregation, dict):
            raise ValueError(
                "Konfigurasi aggregation harus berupa dictionary."
            )

        column = aggregation.get("column")

        operation = aggregation.get("operation")

        if not isinstance(column, str) or not column:
            raise ValueError(
                "Column wajib diisi."
            )

        if not isinstance(operation, str):
            raise ValueError(
                "Operation wajib berupa string."
            )

        if operation not in SUPPORTED_AGGREGATIONS:
            raise ValueError(
                f"Aggregation '{operation}' tidak didukung."
            )

        validate_columns(df, [column])

        alias = aggregation.get(
            "alias",
            f"{column}_{operation}"
        )

        if not isinstance(alias, str) or not alias.strip():
            raise ValueError(
                "Alias tidak boleh kosong."
            )

        if alias in results:
            raise ValueError(
                f"Alias '{alias}' tidak boleh duplikat."
            )

        if operation in NUMERIC_AGGREGATIONS:
            validate_numeric_columns(df, [column])

        series = df[column]

        valid = series.dropna()

        if (
            operation in NUMERIC_AGGREGATIONS
            or operation in {"min", "max"}
            and column in get_numeric_columns(df)
        ):
            if not all(
                math.isfinite(float(value))
                for value in valid
            ):
                raise ValueError(
                    f"Kolom '{column}' memiliki nilai Infinity."
                )

        if operation == "sum":
            value = valid.sum(min_count=1)

        elif operation == "count":
            value = valid.count()

        elif operation == "size":
            value = len(series)

        elif operation == "mean":
            value = valid.mean()

        elif operation == "median":
            value = valid.median()

        elif operation == "min":
            value = valid.min()

        elif operation == "max":
            value = valid.max()

        elif operation == "std":
            value = valid.std(ddof=ddof)

        elif operation == "var":
            value = valid.var(ddof=ddof)

        elif operation == "nunique":
            value = valid.nunique()

        elif operation == "first":
            value = (
                valid.iloc[0]
                if not valid.empty
                else None
            )

        elif operation == "last":
            value = (
                valid.iloc[-1]
                if not valid.empty
                else None
            )

        results[alias] = to_json_safe(value)

        executed_aggregations.append({
            "column": column,
            "operation": operation,
            "alias": alias
        })

    return {
        "analysis_type": "aggregation",
        "total_rows": int(df.shape[0]),
        "total_aggregations": len(results),
        "ddof": ddof,
        "aggregations": executed_aggregations,
        "results": results
    }


def _validate_analysis_columns(df, columns, allow_empty=False):
    validate_dataframe(df)
    if not columns and not allow_empty:
        raise ValueError("Kolom tidak boleh kosong.")
    if columns and len(columns) != len(set(columns)):
        raise ValueError("Kolom tidak boleh duplikat.")
    validate_columns(df, columns or [])


def group_by_analysis(df, group_columns, aggregations, dropna=True, sort=True, ddof=0):
    _validate_analysis_columns(df, group_columns)
    if ddof not in {0, 1}:
        raise ValueError("ddof harus 0 atau 1.")
    if not aggregations:
        raise ValueError("Aggregation tidak boleh kosong.")
    for item in aggregations:
        if not isinstance(item, dict) or item.get("column") in group_columns:
            raise ValueError("Konfigurasi aggregation tidak valid.")
        if item.get("operation") not in SUPPORTED_AGGREGATIONS:
            raise ValueError("Aggregation tidak didukung.")
        if item.get("alias", f"{item.get('column')}_{item.get('operation')}") in group_columns:
            raise ValueError("Alias tidak boleh sama dengan group column.")
    aliases = [item.get("alias", f"{item['column']}_{item['operation']}") for item in aggregations]
    if len(aliases) != len(set(aliases)):
        raise ValueError("Alias aggregation tidak boleh duplikat.")
    grouped = df.groupby(group_columns, dropna=dropna, sort=sort)
    output = grouped.size().reset_index(name="__size__")
    output = output.drop(columns=["__size__"])
    for item, alias in zip(aggregations, aliases):
        column, operation = item["column"], item["operation"]
        if operation in NUMERIC_AGGREGATIONS:
            validate_numeric_columns(df, [column])
        values = getattr(grouped[column], operation)(ddof=ddof) if operation in {"std", "var"} else getattr(grouped[column], operation)()
        values = values.reset_index(name=alias)
        output = output.merge(values, on=group_columns, how="left", sort=False)
    return output


def _operand(df, operand):
    if not isinstance(operand, dict) or operand.get("type") not in {"column", "constant"}:
        raise ValueError("Operand harus berupa column atau constant.")
    value = operand.get("value")
    if operand["type"] == "column":
        validate_columns(df, [value])
        series = df[value]
        if not pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
            raise ValueError("Operand column harus numerik.")
        return series
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise ValueError("Operand constant harus numerik finite.")
    return value


def create_calculated_column(df, new_column, operation, left, right=None, overwrite=False, decimals=None):
    validate_dataframe(df)
    if not isinstance(new_column, str) or not new_column.strip():
        raise ValueError("Nama kolom baru tidak valid.")
    if new_column in df.columns and not overwrite:
        raise ValueError("Kolom sudah ada; overwrite harus eksplisit.")
    if operation not in {"add", "subtract", "multiply", "divide", "floor_divide", "modulo", "power", "percentage", "absolute", "round", "square_root", "logarithm"}:
        raise ValueError("Operation tidak didukung.")
    left_value = _operand(df, left)
    if operation in {"absolute", "square_root", "logarithm", "round"}:
        result = left_value.abs() if operation == "absolute" else (left_value.round(int(right.get("value", 0)) if isinstance(right, dict) else 0) if operation == "round" else (left_value.pow(0.5) if operation == "square_root" else left_value.map(lambda x: math.log(x) if x > 0 else math.nan)))
    else:
        right_value = _operand(df, right)
        if operation == "add": result = left_value + right_value
        elif operation == "subtract": result = left_value - right_value
        elif operation == "multiply": result = left_value * right_value
        elif operation == "divide": result = left_value / right_value
        elif operation == "floor_divide": result = left_value // right_value
        elif operation == "modulo": result = left_value % right_value
        elif operation == "power": result = left_value ** right_value
        else: result = (left_value / right_value) * 100
    if decimals is not None:
        if not isinstance(decimals, int) or decimals < 0: raise ValueError("decimals tidak valid.")
        result = result.round(decimals)
    if hasattr(result, "replace"):
        result = result.replace([math.inf, -math.inf], math.nan)
    output = df.copy(deep=True)
    output[new_column] = result
    return output


def correlation_analysis(df, columns=None, method="pearson", min_periods=2):
    validate_dataframe(df)
    if method not in {"pearson", "spearman"} or min_periods < 1: raise ValueError("Parameter correlation tidak valid.")
    columns = columns or get_numeric_columns(df)
    validate_numeric_columns(df, columns)
    if len(columns) < 2: raise ValueError("Minimal dua numeric columns.")
    matrix = df[columns].corr(method=method, min_periods=min_periods)
    counts = df[columns].notna().astype(int).T.dot(df[columns].notna().astype(int))
    pairs = []
    for i, a in enumerate(columns):
        for b in columns[i + 1:]:
            coefficient = to_json_safe(matrix.loc[a, b])
            pairs.append({"column_a": a, "column_b": b, "coefficient": coefficient, "absolute_coefficient": None if coefficient is None else abs(coefficient), "observation_count": int(counts.loc[a, b]), "direction": None if coefficient is None else ("positive" if coefficient > 0 else "negative" if coefficient < 0 else "none")})
    return {"analysis_type": "correlation", "method": method, "analyzed_columns": columns, "correlation_matrix": {a: {b: to_json_safe(matrix.loc[a,b]) for b in columns} for a in columns}, "pairwise_observation_counts": counts.astype(int).to_dict(), "correlation_pairs": pairs}


def trend_analysis(df, date_column, value_column, frequency, aggregation="sum", date_format=None, include_change=True):
    validate_dataframe(df); validate_columns(df, [date_column, value_column]); validate_numeric_columns(df, [value_column])
    aliases = {"daily":"D", "weekly":"W", "monthly":"M", "quarterly":"Q", "yearly":"Y"}
    if frequency not in aliases or aggregation not in {"sum", "mean", "median", "count", "min", "max"}: raise ValueError("Frequency atau aggregation tidak didukung.")
    dates = pd.to_datetime(df[date_column], format=date_format, errors="coerce")
    valid = df.loc[dates.notna(), [value_column]].copy(); valid["period"] = dates[dates.notna()].dt.to_period(aliases[frequency]).dt.to_timestamp()
    grouped = valid.groupby("period")[value_column].agg(aggregation).reset_index(name="value").sort_values("period")
    if include_change:
        grouped["absolute_change"] = grouped["value"].diff(); grouped["percentage_change"] = grouped["value"].pct_change().replace([math.inf, -math.inf], math.nan) * 100
    return grouped.reset_index(drop=True)


def detect_outliers(df, columns, method="iqr", iqr_multiplier=1.5, zscore_threshold=3.0):
    validate_numeric_columns(df, columns)
    if method not in {"iqr", "zscore"} or iqr_multiplier <= 0 or zscore_threshold <= 0: raise ValueError("Parameter outlier tidak valid.")
    mask = pd.Series(False, index=df.index); summary = {}
    for column in columns:
        series = df[column].replace([math.inf, -math.inf], math.nan); valid = series.dropna()
        if valid.empty: lower = upper = None; current = pd.Series(False, index=df.index)
        elif method == "iqr":
            q1, q3 = valid.quantile(.25), valid.quantile(.75); spread = q3-q1; lower, upper = q1-iqr_multiplier*spread, q3+iqr_multiplier*spread; current = (series < lower) | (series > upper)
        else:
            mean, std = valid.mean(), valid.std(ddof=0); lower, upper = mean-zscore_threshold*std, mean+zscore_threshold*std; current = abs(series-mean) > zscore_threshold*std if std else pd.Series(False, index=df.index)
        current = current.fillna(False); mask |= current
        summary[column] = {"valid_count": int(valid.count()), "outlier_count": int(current.sum()), "outlier_percentage": float(current.sum()/len(valid)*100) if len(valid) else 0, "lower_bound": to_json_safe(lower), "upper_bound": to_json_safe(upper)}
    preview = df.loc[mask].head(20).copy().where(lambda x: x.notna(), None).to_dict(orient="records")
    return {"analysis_type":"outlier_detection", "method":method, "analyzed_columns":columns, "total_rows":len(df), "outlier_summary":summary, "total_outlier_rows":int(mask.sum()), "outlier_percentage":float(mask.sum()/len(df)*100), "bounded_outlier_preview":preview}


def ranking_analysis(df, column, top_n=10, direction="top", rank_method="dense", include_rank=True):
    validate_numeric_columns(df, [column])
    if not isinstance(top_n, int) or top_n < 1 or direction not in {"top", "bottom"} or rank_method not in {"average","min","max","first","dense"}: raise ValueError("Parameter ranking tidak valid.")
    output = df.dropna(subset=[column]).copy(); output["rank"] = output[column].rank(method=rank_method, ascending=direction == "bottom")
    output = output.sort_values(["rank", column], ascending=[True, direction == "bottom"], kind="mergesort").head(top_n)
    if not include_rank: output = output.drop(columns=["rank"])
    return output.reset_index(drop=True)


def frequency_analysis(df, column, dropna=True, sort=True, ascending=False, top_n=None):
    validate_dataframe(df); validate_columns(df, [column]);
    series = df[column].dropna() if dropna else df[column]
    counts = series.value_counts(dropna=dropna, sort=sort, ascending=ascending); total = len(series)
    output = pd.DataFrame({"value": counts.index, "frequency": counts.values}); output["percentage"] = output["frequency"] / total * 100 if total else 0; output["cumulative_percentage"] = output["percentage"].cumsum()
    return output.head(top_n).reset_index(drop=True) if top_n is not None and top_n >= 0 else output.reset_index(drop=True)


def pivot_table_analysis(df, index, columns, values, aggregation="sum", fill_value=None, margins=False):
    _validate_analysis_columns(df, index); _validate_analysis_columns(df, columns); _validate_analysis_columns(df, values)
    if aggregation not in {"sum","mean","median","count","min","max"}: raise ValueError("Aggregation pivot tidak didukung.")
    result = pd.pivot_table(df, index=index, columns=columns, values=values, aggfunc=aggregation, fill_value=fill_value, margins=margins, dropna=False).reset_index()
    if isinstance(result.columns, pd.MultiIndex): result.columns = ["_".join(str(part) for part in col if str(part) not in {"", "None"}) for col in result.columns]
    result.columns = pd.Index(result.columns).map(str); return result

