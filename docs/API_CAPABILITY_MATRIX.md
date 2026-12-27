# API Capability Matrix

Foundation audit status: API contracts dan backend regression tervalidasi.
Phase 2.11 dan Phase 2 — Foundation Completed. Local PNG export 2/2 berhasil
pada environment pengguna; dua kegagalan sebelumnya pada environment audit
Chrome/Kaleido tetap dicatat sebagai limitation. Production security tetap tidak
diklaim.

| Capability | Status |
|---|---|
| Dataset upload/management | Implemented |
| Dataset profiling | Implemented |
| Stateless preprocessing/analysis/visualization preview APIs | Implemented (backend/client contracts) |
| Original dataset download | Implemented |
| Agent Chat dan existing tool calling | Implemented; live validated manually |
| Conversation memory | Deferred |
| Streaming | Deferred |
| AI workflow generation | Deferred |
| Workflow validation/execution | Deferred |
| Human-in-the-loop approval | Deferred |
| Persistent artifacts | Deferred |
| Supabase persistence | Deferred |
| Multi-user authorization | Deferred |
| Production security | Deferred |

Final API audit: endpoint inventory, contracts, request isolation, error
handling, dan CSV/XLSX cross-API E2E telah divalidasi. Phase 2.9 telah menjadi
dependency yang terintegrasi dalam scope frontend saat ini. Manual Processing
Preview UI dihapus; typed processing API clients tetap tersedia. Actual workflow
integration ditunda sampai Workflow Intelligence tersedia.
