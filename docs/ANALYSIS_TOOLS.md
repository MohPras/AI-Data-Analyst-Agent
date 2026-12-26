# Data Analysis Tools

## Architecture

`Analysis Service` berisi business logic Pandas/NumPy tanpa ketergantungan
LangChain. `app/tools/analysis.py` menyediakan wrapper `@tool`, factory, dan
name-based registry. Tools menggunakan `PreprocessingContext` yang sama dengan
preprocessing workflow.

Sepuluh tools yang tersedia:

1. `descriptive_statistics`
2. `aggregate_dataset`
3. `group_by_analysis`
4. `create_calculated_column`
5. `correlation_analysis`
6. `trend_analysis`
7. `detect_outliers`
8. `ranking_analysis`
9. `frequency_analysis`
10. `pivot_table_analysis`

Read-only analysis tidak mengganti working DataFrame. DataFrame-producing
results disimpan sebagai named result secara in-memory. Satu-satunya analysis
transformation saat ini adalah `create_calculated_column`, yang menggunakan
operation allowlist dan tidak memakai `eval` atau `exec`.

## Result handling

Tool response memiliki `status`, `operation`, `parameters`, `result_type`,
`result`, dan `metadata`. DataFrame result disimpan penuh secara internal dan
response menggunakan records yang JSON-safe. Invalid operation gagal sebelum
context atau history berubah.

## Known limitations

Belum tersedia Workflow Executor, API integration, persistence, visualization,
backend approval, resource limits, timeout, dan formula-injection sanitization.
Analysis tools belum diberikan ke active Data Analyst Agent.
