# Analysis Testing

Jalankan dari root `backend`:

```bash
export PYTHONPATH=.
../AI\ Data\ Analyst\ Agent/bin/python -m pytest tests/analysis/ -v
for test in tests/preprocessing/*.py tests/dataset/*.py tests/foundation/test_tools.py; do
  PYTHONPATH=. ../AI\ Data\ Analyst\ Agent/bin/python "$test"
done
../AI\ Data\ Analyst\ Agent/bin/pip check
../AI\ Data\ Analyst\ Agent/bin/python -m compileall app tests
```

Hasil aktual final audit Phase 2.7: `87 passed` pada `tests/analysis/`.
Baseline sebelum audit adalah `65 passed` (termasuk 62 existing test cases);
audit menambahkan 22 test bermakna.
Preprocessing tests tetap dijalankan sebagai regression suite. Pengujian live
agent dan Gemini tidak dijalankan karena tidak diperlukan untuk service/tool
offline dan dapat memanggil external LLM.

Validasi mencakup seluruh operation matrix untuk calculated columns, grouping,
correlation, trend frequency, outlier, ranking, frequency, dan pivot; invalid
input, missing values, constant values, division by zero, invalid dates, JSON
serialization, context/named-result isolation, tool schema, bounded response,
sequential operation, failed-operation atomicity, serta Workflow A, B, C, dan D.

Regression tambahan yang berhasil:

- Preprocessing standalone scripts, dataset scripts, dan statistical tools.
- FastAPI `/`, `/health`, dan `/openapi.json` HTTP 200.
- `pip check` dan `compileall app tests`.
- SHA-256 original datasets tetap identik sebelum dan sesudah testing.
