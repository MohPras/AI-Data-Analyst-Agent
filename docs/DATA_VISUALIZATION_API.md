# Data Visualization API

## Endpoint

`POST /api/v1/visualization/preview` menghasilkan Plotly-compatible chart
specifications secara stateless. Request memiliki isolated dataset, analysis
result registry, dan chart artifact registry. Tidak ada chart file persistent.

Request dapat berisi preprocessing opsional, analysis opsional, dan ordered
visualizations. Sepuluh chart types didukung: bar, horizontal bar, line, area,
pie, donut, scatter, histogram, box, dan heatmap. Chart dapat mengambil working
DataFrame atau named analysis result melalui `source_reference`.

Contoh singkat:

```json
{
  "filename": "sales.csv",
  "analysis": [{
    "operation": "group_by_analysis",
    "result_name": "by_product",
    "parameters": {"group_columns": ["product"], "aggregations": [
      {"column": "price", "operation": "sum", "alias": "total_price"}
    ]}
  }],
  "visualizations": [{
    "operation": "create_bar_chart",
    "parameters": {"x_column": "product", "y_column": "total_price",
      "source_reference": "by_product"}
  }]
}
```

Response berisi `charts` dengan `chart_id`, `chart_type`, Plotly `data`,
`layout`, `config`, dan metadata source/columns/row counts, plus operation
history dan bounded working preview. Maksimal 20 preprocessing, analysis, atau
visualization operations per request dan 20 preview rows. Parameter operation
dan chart configuration memakai allowlist; arbitrary JavaScript/Python,
`eval`, dan `exec` ditolak/tidak digunakan.

`update_chart_configuration` tersedia melalui request-scoped chart reference,
sedangkan export JSON/PNG tetap hanya melalui existing service/tool dan belum
diekspos sebagai persistent API endpoint.

## Security and limitations

Original dataset read-only, path/symlink validation memakai Dataset Service,
dan chart artifacts dibuang setelah request. Parsing timeout, computation
timeout, granular memory quota, persistent export/download, workflow approval,
dan production security masih deferred.

## Testing aktual

- Dedicated visualization API tests: **12 passed**.
- Dedicated CSV/XLSX visualization E2E: **2 passed**.
- Full backend non-PNG regression: **215 passed**.
- `pip check`: no broken requirements.
- `compileall app`: passed.
- PNG export tests tidak diulang karena persistent export bukan scope endpoint.
