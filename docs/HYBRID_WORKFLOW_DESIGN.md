# Hybrid Workflow Design

## Frontend Completed

- AI Workflow dan Manual Builder memakai shared workflow draft.
- Dataset Source memakai API aktual dan meneruskan konteks ke AI Assistant.
- Node Library expandable memiliki 5 kategori dan 32 workflow operations.
- Drag-and-drop, node connections, dan dynamic Node Configuration Dialog tersedia.
- Single-column dan multi-column selectors memakai metadata serta column type filtering.
- Upstream schema prediction mengikuti edges dan saved parameters.
- Downstream configuration validation menampilkan Valid, Invalid, Incomplete, dan Pending Validation.
- Configuration tersimpan dalam draft state selama workspace aktif.
- Light/dark mode dan responsive workflow canvas telah divalidasi pengguna.
- Actual workflow execution masih planned.

Operator ditampilkan di bawah kategori Dataset Source (1), Preprocessing (8),
Analysis (10), Visualization (11), dan Output (2). Setiap node mewakili satu operator.
Dataset Source menyimpan stored filename. Predicted schema mengikuti koneksi,
terpisah dari posisi visual. Perubahan form berlaku setelah Save dan Cancel
mempertahankan konfigurasi tersimpan. Parameter yang menjadi invalid tetap disimpan.
Schema yang belum diketahui ditampilkan sebagai Pending Validation.

Frontend acceptance criteria Passed berdasarkan manual testing 29/29 dan automated
20/20. Evidence lengkap tersedia pada [HYBRID_WORKFLOW_TESTING.md](HYBRID_WORKFLOW_TESTING.md).

## Pengembangan lanjutan

Pada saat frontend sign-off, kemampuan berikut masih direncanakan. Sejak itu,
shared schema, centralized registry, planner, dan deterministic static validator
telah selesai pada Phase 3.2–3.5.

- Workflow State & Execution Context dan Sequential Workflow Executor.
- LangGraph integration, Memory & Persistence.
- Backend approval enforcement dan actual workflow execution.
- Runtime validation untuk named analysis results yang schema-nya belum diketahui.

Phase 3.6 Workflow State & Execution Context telah selesai sebagai fondasi MVP.
Phase 3.7 Sequential Workflow Executor adalah tahap berikutnya dan belum dimulai.
