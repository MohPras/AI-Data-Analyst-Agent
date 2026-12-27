# Final Frontend–Backend Integration Testing

## Scope

Dataset Management, Profiling, Original Download, AI Assistant, Markdown/chat
layout, workflow demo boundaries, dan typed preprocessing/analysis/visualization
API clients telah diaudit. Manual Processing Preview UI tidak termasuk scope
karena user-facing processing ditunda sampai Workflow Intelligence.

## Actual results

- `npx eslint .`: passed.
- `npx tsc --noEmit`: passed.
- `npm run build` (Turbopack): failed karena environment melarang Turbopack
  membuat process/port saat memproses CSS `@xyflow/react`; ini environment
  restriction, bukan TypeScript error.
- `npx next build --webpack`: passed, termasuk TypeScript, static generation,
  dan route generation.
- Browser manual validation production mode: 21/21 passed (Dataset Management
  7/7, AI Assistant 8/8, UI & Error Handling 6/6).
- Backend regression baseline: 237 passed non-PNG; tidak diulang pada audit ini.
- Historical evidence: File Download 8/8 manual, Live Gemini 5/5, frontend
  validation sebelumnya 10/10. Evidence tersebut bukan testing baru.

## Font strategy

`next/font/google` dihapus dari root layout karena build membutuhkan network.
Design token sekarang memakai system font stack yang konsisten (`Inter` bila
tersedia di OS, lalu system sans-serif fallback). Tidak ada font asset tidak
terverifikasi dan tidak ada dependency baru untuk font.

## Manual checklist

1. Upload CSV dan XLSX.
2. Dataset list, pagination, detail, preview, schema, profiling, quality, dan statistics.
3. Download original CSV/XLSX dan verifikasi isi file.
4. General AI Chat, statistical tool calling, dataset discovery, quality, dan selected dataset context.
5. Verifikasi Markdown, code block, table, long messages, scroll, Enter/Shift+Enter.
6. Verifikasi loading/error/retry, Request ID, dan backend unavailable.
7. Verifikasi light/dark mode dan responsive layout.
8. Verifikasi workflow canvas serta label demo; pastikan tidak dianggap executor.

## Remaining limitations

Workflow planner, validator, executor,
approval, memory, streaming, persistence, processed artifacts, dan production
security belum tersedia. Turbopack tetap memiliki restriction environment;
Webpack production build berhasil.
