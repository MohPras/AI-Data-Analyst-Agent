# Data Visualization Tools

## Architecture

`visualization_service.py` berisi business logic Plotly tanpa LangChain. Service
memvalidasi chart type, kolom, numeric values, configuration, membuat Plotly
specification, dan mengekspor JSON/PNG. `visualization.py` menyediakan 12
LangChain wrappers dan registry.

Chart types MVP: bar, horizontal bar, line, area, pie, donut, scatter,
histogram, box, dan heatmap.

Chart artifact disimpan pada `PreprocessingContext` dan berisi `chart_id`,
`chart_type`, `title`, `data`, `layout`, `config`, serta `metadata`. Full
artifact disimpan internal; tool response hanya bounded summary.

## Tool inventory

Tools: `create_bar_chart`, `create_horizontal_bar_chart`, `create_line_chart`,
`create_area_chart`, `create_pie_chart`, `create_donut_chart`,
`create_scatter_plot`, `create_histogram`, `create_box_plot`, `create_heatmap`,
`update_chart_configuration`, dan `export_chart`.

Chart selection guidance:

- Category comparison: Bar atau Horizontal Bar.
- Time series: Line atau Area.
- Composition: Pie atau Donut.
- Numeric relationship: Scatter.
- Numeric distribution: Histogram atau Box Plot.
- Correlation/matrix: Heatmap.

Visualization tools belum diregistrasikan ke active Data Analyst Agent.

## Export

JSON export telah tervalidasi sebagai strict JSON. Actual PNG export melalui
Visualization Service dan LangChain `export_chart` telah berhasil di terminal
lokal pengguna: 2 tests passed, file 22,135 bytes, dan PNG signature valid.
Environment audit Codex tetap tidak dapat menjalankan Chrome, sehingga PNG
tidak dijalankan ulang di sini.

Dedicated sequential end-to-end tests Workflow A-E tersedia pada
`test_sequential_visualization_workflows.py`. Workflow F tetap tercakup oleh
existing integration/audit tests.

## Limitations

Belum ada API integration, frontend integration, workflow executor, persistence,
approval enforcement, resource limit, atau timeout.
