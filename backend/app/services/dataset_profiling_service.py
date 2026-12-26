"""Read-only dataset profiling service."""
import math
from app.services import dataset_service


def _safe(value):
    if value is None: return None
    if isinstance(value, float) and not math.isfinite(value): return None
    if hasattr(value, "item"): return _safe(value.item())
    if hasattr(value, "isoformat") and not isinstance(value, str): return value.isoformat()
    return value


def _profile_dataframe(filename, df):
    metadata = {key: _safe(value) for key, value in dataset_service.get_dataset_metadata(filename).items()}
    total_rows, total_columns = df.shape
    numeric = [str(c) for c in df.select_dtypes(include="number").columns if not df[c].dtype == "bool"]
    boolean = [str(c) for c in df.select_dtypes(include="bool").columns]
    datetime = [str(c) for c in df.select_dtypes(include="datetime").columns]
    categorical = [str(c) for c in df.select_dtypes(include=["object", "string", "category"]).columns]
    missing = df.isna().sum(); nonfinite = {}
    for column in numeric:
        nonfinite[column] = int((~df[column].map(lambda x: math.isfinite(float(x)) if x is not None and not (isinstance(x, float) and math.isnan(x)) else True)).sum())
    total_cells = total_rows * total_columns
    duplicate_rows = int(df.duplicated(keep="first").sum())
    issues = []
    if int(missing.sum()) > 0: issues.append({"issue_type":"missing_values","severity":"warning","affected_columns":[str(c) for c in missing[missing > 0].index],"affected_count":int(missing.sum()),"description":"Dataset contains missing cells."})
    if duplicate_rows > 0: issues.append({"issue_type":"duplicate_rows","severity":"warning","affected_columns":[],"affected_count":duplicate_rows,"description":"Dataset contains duplicate rows."})
    overview = {**metadata, "total_rows":int(total_rows), "total_columns":int(total_columns), "column_names":[str(c) for c in df.columns], "data_types":{str(c):str(t) for c,t in df.dtypes.items()}, "numeric_columns":numeric, "categorical_columns":categorical, "datetime_columns":datetime, "boolean_columns":boolean, "memory_usage_bytes":int(df.memory_usage(deep=True).sum())}
    quality = {"total_rows":int(total_rows),"total_columns":int(total_columns),"total_cells":int(total_cells),"total_missing_values":int(missing.sum()),"missing_percentage":float(missing.sum()/total_cells*100) if total_cells else 0.0,"missing_values_per_column":{str(c):int(v) for c,v in missing.items()},"duplicate_rows":duplicate_rows,"duplicate_percentage":float(duplicate_rows/total_rows*100) if total_rows else 0.0,"complete_rows":int(df.notna().all(axis=1).sum()),"incomplete_rows":int(df.isna().any(axis=1).sum()),"constant_columns":[str(c) for c in df.columns if df[c].nunique(dropna=False) <= 1],"entirely_missing_columns":[str(c) for c in df.columns if df[c].isna().all()],"non_finite_values_per_column":nonfinite,"issues":issues}
    profiles=[]; statistics={}
    for column in df.columns:
        s=df[column]; name=str(column); valid=s.dropna(); category="boolean" if name in boolean else "numeric" if name in numeric else "datetime" if name in datetime else "categorical"
        item={"name":name,"data_type":str(s.dtype),"inferred_category":category,"total_count":int(len(s)),"non_null_count":int(s.notna().sum()),"missing_count":int(s.isna().sum()),"missing_percentage":float(s.isna().mean()*100),"unique_count":int(s.nunique(dropna=True)),"unique_percentage":float(s.nunique(dropna=True)/len(s)*100) if len(s) else 0.0,"is_constant":bool(s.nunique(dropna=False)<=1),"is_entirely_missing":bool(s.isna().all())}
        if category=="numeric":
            finite=valid.map(lambda x: math.isfinite(float(x))); values=valid[finite].astype(float); item.update({"min":_safe(values.min()) if len(values) else None,"max":_safe(values.max()) if len(values) else None,"mean":_safe(values.mean()) if len(values) else None,"median":_safe(values.median()) if len(values) else None,"standard_deviation":_safe(values.std(ddof=0)) if len(values) else None,"zero_count":int((values==0).sum()),"negative_count":int((values<0).sum()),"non_finite_count":int((~finite).sum())}); statistics[name]={"count":int(len(values)),"missing":int(s.isna().sum()),"sum":_safe(values.sum()) if len(values) else None,"mean":_safe(values.mean()) if len(values) else None,"median":_safe(values.median()) if len(values) else None,"mode":[_safe(x) for x in values.mode().head(10).tolist()],"min":_safe(values.min()) if len(values) else None,"max":_safe(values.max()) if len(values) else None,"range":_safe(values.max()-values.min()) if len(values) else None,"variance":_safe(values.var(ddof=0)) if len(values) else None,"standard_deviation":_safe(values.std(ddof=0)) if len(values) else None,"q1":_safe(values.quantile(.25)) if len(values) else None,"q2":_safe(values.quantile(.5)) if len(values) else None,"q3":_safe(values.quantile(.75)) if len(values) else None,"iqr":_safe(values.quantile(.75)-values.quantile(.25)) if len(values) else None,"skewness":_safe(values.skew()) if len(values)>2 else None,"kurtosis":_safe(values.kurt()) if len(values)>3 else None}
        elif category=="categorical":
            counts=s.value_counts(dropna=True).head(10); item["most_frequent_values"]=[{"value":_safe(k),"frequency":int(v),"percentage":float(v/len(s)*100)} for k,v in counts.items()]
        elif category=="datetime" and len(valid): item.update({"earliest":_safe(valid.min()),"latest":_safe(valid.max())})
        profiles.append(item)
    return {"overview":overview,"quality":quality,"column_profiles":profiles,"statistics":statistics}


def get_dataset_profile(filename):
    return _profile_dataframe(filename, dataset_service.load_dataset(filename))


def get_dataset_quality(filename):
    return get_dataset_profile(filename)["quality"]


def get_column_profiles(filename):
    return get_dataset_profile(filename)["column_profiles"]


def get_dataset_statistics(filename):
    return get_dataset_profile(filename)["statistics"]
