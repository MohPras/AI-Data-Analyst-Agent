# Visualization Testing

Jalankan dari root `backend`:

```bash
export PYTHONPATH=.
../AI\ Data\ Analyst\ Agent/bin/python -m pytest tests/visualization/ -v
../AI\ Data\ Analyst\ Agent/bin/python -m pytest tests/analysis/ -q
../AI\ Data\ Analyst\ Agent/bin/pip check
../AI\ Data\ Analyst\ Agent/bin/python -m compileall app tests
```

Hasil aktual:

- Visualization tests: 25 passed, termasuk 5 dedicated Workflow A-E tests dan
  2 local PNG export tests.
- Existing analysis tests: 87 passed.
- JSON chart export: passed.
- Actual PNG export melalui service/tool: **passed pada terminal lokal pengguna**
  dengan `2 passed in 11.77s`, ukuran file 22,135 bytes, dan PNG signature
  valid. PNG tidak dijalankan ulang di environment Codex.

Workflow coverage:

- Workflow A: dedicated sequential test passed.
- Workflow B: dedicated sequential test passed.
- Workflow C: dedicated sequential test passed.
- Workflow D: dedicated sequential test passed.
- Workflow E: dedicated sequential test passed.
- Workflow F: covered by existing integration and audit tests.

PNG export lokal pengguna: 2 passed in 11.77s, file size 22,135 bytes, dan
PNG signature valid melalui service serta LangChain tool.

Coverage mencakup seluruh 10 chart types, 12 tools, schema/registry, chart
artifact isolation, named result handling, configuration validation, invalid
columns, empty data, Infinity, negative pie values, invalid bins, marker size,
strict JSON, input immutability, filename validation, dan failed operation.
