# Hybrid Workflow Testing

Required manual validation: dataset-to-workflow entry point, source node
reference, AI/Manual tab state preservation, sequential node connections,
configuration save/cancel, actual dataset selector, chat context, responsive
canvas, light/dark mode, dan demo boundary labeling.

Backend executor, approval enforcement, and live workflow execution belum diuji
karena belum tersedia.

Automated validation setelah implementasi: ESLint passed dengan dua warning
non-blocking, TypeScript passed, dan Webpack production build passed. Browser
validation belum dilakukan pada sesi ini.

Catalog validation: 32 frontend workflow operations terdaftar dengan mapping
kategori lengkap. Backend 41-tool inventory tetap dipertahankan. Automated
catalog unit test framework belum tersedia; validasi saat ini dilakukan melalui
typed catalog dan TypeScript build.

## Final audit — 27 Desember 2026

- Manual Dataset Source Integration: **9/9 passed** berdasarkan konfirmasi
  pengguna.
- ESLint: passed dengan warning non-blocking yang sudah ada.
- TypeScript: passed.
- Webpack production build: passed.
- Browser validation untuk fitur lain tidak diklaim sebagai pengujian baru.

Metadata kolom dataset kini dimuat saat Dataset Source dipilih, tetapi form
operator yang ada belum merender seluruh metadata tersebut sebagai dynamic
dropdown/multi-select. Koneksi canvas juga belum menegakkan sequential workflow
secara backend. Karena itu sign-off frontend penuh masih ditahan.

## Manual checklist tersisa

- Uji selector numeric, datetime, categorical, dan multi-column dengan CSV/XLSX.
- Ubah source dataset dan pastikan pilihan kolom diperbarui.
- Uji rename/select/drop/calculated-column dan invalid downstream configuration.
- Uji AI Assistant context, light/dark mode, responsive canvas, dan save/cancel.
