# MVP Workflow API

Base URL: `/api/v1/workflows`

API ini memakai in-memory server state untuk portfolio MVP single-user. State
hilang saat backend restart; persistence Supabase tidak termasuk scope ini.

## Endpoints

- `GET /operators` — seluruh metadata operator dari centralized registry.
- `GET /operators/{operator_id}` — metadata satu operator.
- `POST /generate` — generate workflow melalui LangGraph Agent.
- `POST /submit` — submit canonical `WorkflowDefinition` manual.
- `POST /{workflow_id}/{revision}/approve` — server-controlled approval.
- `POST /{workflow_id}/{revision}/execute` — jalankan approved revision.
- `GET /{workflow_id}/{revision}/results` — summary, named results, chart artifacts,
  dan runtime references yang bounded.
- `POST /{workflow_id}/{revision}/regenerate` — regenerate revision menggunakan
  existing `WorkflowRegeneration`; base revision tetap immutable.
- `GET /{workflow_id}/{revision}/charts/{chart_id}/download` — download chart
  artifact JSON yang terdaftar pada execution context.
- `GET /{workflow_id}/{revision}/processed/{filename}` — download processed
  CSV/XLSX hanya jika filename terdaftar pada execution context.

Contoh generate:

```json
{"message":"Hitung revenue berdasarkan product","dataset_filename":"sales_dirty.csv"}
```

Contoh manual submit menggunakan canonical workflow:

```json
{"workflow":{"schema_version":"1.0","workflow_id":"wf_demo","revision":1,"origin":"manual","metadata":{"name":"Demo"},"dataset":{"filename":"sales_dirty.csv"},"nodes":[...],"edges":[...]}}
```

Execution selalu menolak workflow yang belum di-approve, stale revision, atau
validation yang tidak cocok. Endpoint ini tidak menerima frontend approval flag;
approval dibuat server-side dan diikat ke workflow fingerprint serta validation
fingerprint.

Flow: generate atau submit → validate dan initialize proposal → approve →
execute → results/download. Error menggunakan HTTP status 400/403/404/409/422
dengan detail aman; absolute filesystem paths tidak dikembalikan.
