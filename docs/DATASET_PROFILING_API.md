# Dataset Profiling API

Read-only profiling menggunakan shared `dataset_profiling_service`.

Endpoints: `/api/v1/datasets/{filename}/profile`, `/quality`, `/statistics`,
dan `/columns/profile`. Profile mencakup overview, quality issues, column
profiles, dan numeric statistics. Missing percentage memakai missing
cells/total cells; duplicate percentage memakai `duplicated(keep="first")`.
Numeric statistics memakai finite values dan population `ddof=0`; categorical
frequencies dibatasi 10 item. Response strict JSON-safe dengan Pydantic schemas.

Final audit: E2E CSV/XLSX dan profiling validation berhasil; combined non-PNG
suite mencapai **177 passed**. Parsing timeout, granular memory quota, dan
pre-parse streaming limit belum tersedia sehingga fitur belum production-ready
security.

Existing LangChain `get_dataset_quality` memakai shared service tanpa mengubah
contract. Parsing timeout, granular memory quota, dan pre-parse streaming limit
belum tersedia; profiling belum production-ready security.
