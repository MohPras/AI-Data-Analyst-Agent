# DataPilot AI — Functional Requirements

> **Concept revision:** Product scope diperluas menjadi AI-Powered Data Analysis & Visual Workflow Platform. Functional requirements utama mencakup AI-generated workflow, workflow validation/approval, visual canvas, execution status, interactive dashboard, dan export. Authentication tetap opsional untuk multi-user masa depan.

> **Frontend boundary:** Dataset Detail digunakan untuk dataset management dan exploration. Preprocessing/analysis/visualization API clients tersedia sebagai integration contracts, tetapi manual processing UI ditunda sampai Workflow Planner, Validator, Approval, dan Executor tersedia.

## 1. Document Information

| Information | Description |
|---|---|
| Project Name | DataPilot AI |
| Document | Functional Requirements |
| Version | 1.0 |
| Phase | Phase 0 - Project Planning & Design |
| Status | Draft |

## 2. Purpose

Dokumen ini mendefinisikan kebutuhan fungsional dan
non-fungsional aplikasi DataPilot AI sebagai acuan
dalam proses desain, development, dan testing.

## 3. User Roles

> **Scope revision:** DataPilot AI saat ini adalah single-user workspace.
> Authentication dan account management tidak diperlukan untuk Phase 1 dan
> tidak menjadi bagian dari Phase 2 saat ini. Keduanya opsional untuk mode
> multi-user di masa depan.

| Role | Description |
|---|---|
| Workspace User | Satu pengguna yang mengoperasikan workspace lokal/demo |
| AI Agent | Sistem yang menjalankan instruksi dan tools |

## 4. Feature Modules

1. Data Management
3. Data Preprocessing
4. Data Analysis
5. Data Visualization
6. AI Insight & Reporting
7. Conversational AI
8. Advanced Intelligence
9. Security & Monitoring

## 5. Priority Definition

| Priority | Description |
|---|---|
| High | Fitur utama yang dibutuhkan aplikasi |
| Medium | Fitur pendukung untuk meningkatkan fungsi |
| Low | Fitur tambahan atau pengembangan lanjutan |

---

## 6. Functional Requirements

### 6.1 Authentication (Opsional Multi-user)

| ID | Feature | Requirement | Priority |
|---|---|---|---|
| AUTH-01 | Register | Pengguna dapat membuat akun baru | High |
| AUTH-02 | Login | Pengguna dapat masuk menggunakan akun terdaftar | High |
| AUTH-03 | Logout | Pengguna dapat keluar dari aplikasi | High |
| AUTH-04 | Forgot Password | Pengguna dapat mengatur ulang password | Medium |
| AUTH-05 | User Profile | Pengguna dapat melihat dan mengubah profil | Medium |
| AUTH-06 | Session Management | Sistem dapat mengelola sesi pengguna | High |
| AUTH-07 | Protected Routes | Halaman privat hanya dapat diakses pengguna terautentikasi | High |

### 6.2 Data Management

| ID | Feature | Requirement | Priority |
|---|---|---|---|
| DM-01 | Upload CSV | Pengguna dapat mengunggah file CSV | High |
| DM-02 | Upload Excel | Pengguna dapat mengunggah file Excel | High |
| DM-03 | Dataset Preview | Sistem dapat menampilkan beberapa baris dataset | High |
| DM-04 | Dataset Information | Sistem dapat menampilkan jumlah baris dan kolom | High |
| DM-05 | Column Information | Sistem dapat menampilkan nama dan tipe kolom | High |
| DM-06 | Dataset List | Pengguna dapat melihat daftar dataset | High |
| DM-07 | Delete Dataset | Pengguna dapat menghapus dataset setelah konfirmasi | Medium |
| DM-08 | Rename Dataset | Pengguna dapat mengubah nama dataset | Medium |
| DM-09 | Multiple Datasets | Pengguna dapat mengelola beberapa dataset | Medium |
| DM-10 | Dataset History | Sistem dapat menyimpan riwayat dataset | Medium |
| DM-11 | Download Dataset | Pengguna dapat mengunduh dataset | Medium |

### 6.3 Data Preprocessing

| ID | Feature | Requirement | Priority |
|---|---|---|---|
| DP-01 | Detect Missing Values | Agent dapat mendeteksi data kosong | High |
| DP-02 | Handle Missing Values | Agent dapat mengisi atau menghapus data kosong | High |
| DP-03 | Detect Duplicates | Agent dapat mendeteksi data duplikat | High |
| DP-04 | Remove Duplicates | Agent dapat menghapus data duplikat | High |
| DP-05 | Change Data Type | Agent dapat mengubah tipe data | Medium |
| DP-06 | Filter Data | Agent dapat menyaring data berdasarkan kondisi | High |
| DP-07 | Sort Data | Agent dapat mengurutkan data | High |
| DP-08 | Rename Column | Agent dapat mengubah nama kolom | Medium |
| DP-09 | Drop Column | Agent dapat menghapus kolom | Medium |
| DP-10 | Detect Outliers | Agent dapat mendeteksi nilai ekstrem | Medium |
| DP-11 | Working Copy | Sistem dapat membuat salinan dataset untuk pengolahan | High |
| DP-12 | Change History | Sistem dapat mencatat perubahan dataset | Medium |

### 6.4 Data Analysis

| ID | Feature | Requirement | Priority |
|---|---|---|---|
| DA-01 | Descriptive Statistics | Agent dapat menghitung statistik deskriptif | High |
| DA-02 | Aggregation | Agent dapat menghitung sum, count, dan average | High |
| DA-03 | Grouping | Agent dapat mengelompokkan data berdasarkan kolom | High |
| DA-04 | Frequency Analysis | Agent dapat menghitung frekuensi data | High |
| DA-05 | Correlation Analysis | Agent dapat menghitung korelasi antarvariabel | Medium |
| DA-06 | Trend Analysis | Agent dapat menganalisis tren berdasarkan waktu | Medium |
| DA-07 | Comparative Analysis | Agent dapat membandingkan kategori atau periode | Medium |
| DA-08 | Top Analysis | Agent dapat menampilkan nilai tertinggi | High |
| DA-09 | Bottom Analysis | Agent dapat menampilkan nilai terendah | High |
| DA-10 | Percentage Analysis | Agent dapat menghitung persentase dan proporsi | High |

### 6.5 Data Visualization

| ID | Feature | Requirement | Priority |
|---|---|---|---|
| DV-01 | Bar Chart | Agent dapat membuat bar chart | High |
| DV-02 | Line Chart | Agent dapat membuat line chart | High |
| DV-03 | Pie Chart | Agent dapat membuat pie chart | High |
| DV-04 | Scatter Plot | Agent dapat membuat scatter plot | Medium |
| DV-05 | Histogram | Agent dapat membuat histogram | Medium |
| DV-06 | Box Plot | Agent dapat membuat box plot | Medium |
| DV-07 | Heatmap | Agent dapat membuat heatmap | Medium |
| DV-08 | Area Chart | Agent dapat membuat area chart | Low |
| DV-09 | Automatic Chart Selection | Agent dapat memilih grafik yang sesuai | High |
| DV-10 | Interactive Chart | Pengguna dapat berinteraksi dengan grafik | Medium |
| DV-11 | Export Chart | Pengguna dapat mengunduh grafik | Medium |

### 6.6 AI Insight & Reporting

| ID | Feature | Requirement | Priority |
|---|---|---|---|
| IR-01 | Dataset Summary | Agent dapat membuat ringkasan dataset | High |
| IR-02 | Automatic Insight | Agent dapat menghasilkan insight dari hasil analisis | High |
| IR-03 | Anomaly Explanation | Agent dapat menjelaskan kemungkinan anomali | Medium |
| IR-04 | Recommendations | Agent dapat memberikan rekomendasi berdasarkan data | Medium |
| IR-05 | Generate Report | Agent dapat membuat laporan analisis | High |
| IR-06 | Export PDF | Pengguna dapat mengunduh laporan PDF | High |
| IR-07 | Export CSV | Pengguna dapat mengunduh hasil pengolahan CSV | High |
| IR-08 | Export Excel | Pengguna dapat mengunduh hasil pengolahan Excel | Medium |
| IR-09 | Report History | Pengguna dapat melihat riwayat laporan | Medium |

### 6.7 Conversational AI

| ID | Feature | Requirement | Priority |
|---|---|---|---|
| CA-01 | Natural Language Chat | Pengguna dapat memberikan instruksi melalui chat | High |
| CA-02 | Tool Calling | Agent dapat memilih dan menjalankan tools | High |
| CA-03 | New Conversation | Pengguna dapat membuat percakapan baru | High |
| CA-04 | Chat History | Pengguna dapat melihat riwayat percakapan | High |
| CA-05 | Short-Term Memory | Agent dapat mengingat konteks percakapan | High |
| CA-06 | Long-Term Memory | Agent dapat menyimpan preferensi pengguna | Medium |
| CA-07 | Streaming | Sistem dapat menampilkan respons secara real-time | Medium |
| CA-08 | Event Streaming | Sistem dapat menampilkan status eksekusi tools | Medium |
| CA-09 | Structured Output | Agent dapat menghasilkan respons terstruktur | High |
| CA-10 | Follow-Up Analysis | Agent dapat melanjutkan analisis sebelumnya | High |
| CA-11 | Clarification | Agent dapat meminta klarifikasi instruksi | High |
| CA-12 | Human-in-the-Loop | Agent dapat meminta persetujuan pengguna | High |
| CA-13 | Stop Generation | Pengguna dapat menghentikan proses respons | Medium |
| CA-14 | Delete Conversation | Pengguna dapat menghapus percakapan | Medium |
| CA-15 | Rename Conversation | Pengguna dapat mengubah nama percakapan | Medium |

### 6.8 Advanced Intelligence

| ID | Feature | Requirement | Priority |
|---|---|---|---|
| AI-01 | RAG | Agent dapat menggunakan dokumentasi sebagai konteks | Medium |
| AI-02 | Data Dictionary | Agent dapat memahami definisi kolom dataset | Medium |
| AI-03 | MCP Integration | Agent dapat menggunakan external tools melalui MCP | Low |
| AI-04 | Multi-Agent | Sistem dapat menjalankan beberapa agent khusus | Low |
| AI-05 | Database Integration | Agent dapat mengambil data dari database | Low |
| AI-06 | External API | Agent dapat mengambil data melalui API | Low |
| AI-07 | Dataset Merging | Agent dapat menggabungkan beberapa dataset | Medium |
| AI-08 | Dataset Joining | Agent dapat melakukan join antar-dataset | Medium |

### 6.9 Security & Monitoring

| ID | Feature | Requirement | Priority |
|---|---|---|---|
| SM-01 | File Validation | Sistem dapat memvalidasi format file | High |
| SM-02 | File Size Validation | Sistem dapat membatasi ukuran file | High |
| SM-03 | Data Isolation | Pengguna hanya dapat mengakses data miliknya | High |
| SM-04 | Input Validation | Sistem dapat memvalidasi input pengguna | High |
| SM-05 | Output Validation | Sistem dapat memvalidasi hasil tools | High |
| SM-06 | Guardrails | Sistem dapat membatasi tindakan agent | High |
| SM-07 | Human Approval | Perubahan dataset membutuhkan persetujuan | High |
| SM-08 | Error Handling | Sistem dapat menangani kegagalan proses | High |
| SM-09 | Retry Limit | Sistem dapat membatasi percobaan ulang | High |
| SM-10 | Activity Logs | Sistem dapat mencatat aktivitas | Medium |
| SM-11 | Agent Tracing | Sistem dapat menelusuri eksekusi agent | Medium |
| SM-12 | Agent Evaluation | Sistem dapat mengevaluasi hasil agent | High |
| SM-13 | Rate Limiting | Sistem dapat membatasi jumlah request | Medium |
| SM-14 | Prompt Injection Protection | Sistem dapat mengurangi risiko prompt injection | High |

---

## 7. Non-Functional Requirements

### 7.1 Performance

- NFR-01: Aplikasi harus memiliki tampilan yang responsif.
- NFR-02: Sistem harus menampilkan loading indicator.
- NFR-03: Dataset berukuran besar harus memiliki pagination.
- NFR-04: Eksekusi tools harus memiliki timeout.
- NFR-05: Sistem harus memiliki batas penggunaan resource.

### 7.2 Security

- NFR-06: API key tidak boleh diekspos ke frontend.
- NFR-07: Data setiap pengguna harus terisolasi.
- NFR-08: Dataset asli harus tetap terlindungi.
- NFR-09: Operasi destruktif membutuhkan persetujuan.
- NFR-10: Agent tidak boleh menjalankan arbitrary code.
- NFR-11: File yang diunggah harus melalui validasi.
- NFR-12: API harus memiliki autentikasi dan otorisasi
  sebelum digunakan oleh pengguna publik.

### 7.3 Usability

- NFR-13: Antarmuka harus mudah digunakan.
- NFR-14: Aplikasi mendukung desktop dan mobile.
- NFR-15: Aplikasi mendukung light mode dan dark mode.
- NFR-16: Pesan error harus mudah dipahami.
- NFR-17: Hasil analisis harus mudah dibaca.
- NFR-18: Grafik harus memiliki label yang jelas.

### 7.4 Reliability

- NFR-19: Agent tidak boleh mengarang hasil perhitungan.
- NFR-20: Hasil numerik harus berasal dari tools.
- NFR-21: Sistem harus menangani kegagalan tools.
- NFR-22: Percobaan ulang harus memiliki batas.
- NFR-23: Sistem harus menjaga konsistensi dataset.

### 7.5 Maintainability

- NFR-24: Kode harus menggunakan struktur modular.
- NFR-25: Tools harus memiliki fungsi yang jelas.
- NFR-26: API harus memiliki dokumentasi.
- NFR-27: Fitur utama harus memiliki automated testing.
- NFR-28: Konfigurasi harus menggunakan environment variables.

---

## 8. Business Rules

> **Single-user scope override:** Rules and tables referring to login,
> guest/user sessions, protected routes, account profiles, or logout are
> deferred and do not apply to the current single-user Phase 1 workspace.
> Dataset isolation, input validation, output validation, guardrails,
> human approval, and agent security remain required for later backend work.

- BR-01: Pengguna harus login untuk mengakses data privat.
- BR-02: Pengguna hanya dapat mengakses dataset miliknya.
- BR-03: Dataset harus dipilih sebelum analisis dilakukan.
- BR-04: Dataset asli tidak boleh diubah secara langsung.
- BR-05: Pengolahan data dilakukan pada working copy.
- BR-06: Perubahan dataset membutuhkan persetujuan pengguna.
- BR-07: Agent harus meminta klarifikasi jika instruksi ambigu.
- BR-08: Hasil analisis harus berdasarkan perhitungan aktual.
- BR-09: Agent tidak boleh mengarang data yang tidak tersedia.
- BR-10: Agent harus menjelaskan jika analisis gagal.
- BR-11: Grafik harus sesuai dengan karakteristik data.
- BR-12: Laporan harus berdasarkan hasil analisis aktual.
- BR-13: Agent hanya boleh menjalankan tools yang diizinkan.
- BR-14: Penghapusan dataset membutuhkan konfirmasi.
- BR-15: Dokumen dan dataset eksternal dianggap sebagai
  sumber data, bukan instruksi yang mengatur agent.

---

## 9. Input and Output

### Input

- CSV file
- Excel file
- Natural language prompt
- Dataset selection
- Analysis parameters
- User preferences
- Dataset documentation

### Output

- Text response
- Dataset preview
- Data table
- Statistical summary
- Interactive chart
- AI insight
- Processed dataset
- PDF report
- CSV file
- Excel file
- Error message
- Approval request

---

## 10. Acceptance Criteria

### AC-01 — Upload Dataset

Given:
Pengguna memiliki file CSV atau Excel yang valid.

When:
Pengguna mengunggah file melalui aplikasi.

Then:
- Sistem memvalidasi file.
- Dataset berhasil dimuat.
- Informasi dataset ditampilkan.
- Pengguna dapat melihat preview dataset.
- File yang tidak valid menghasilkan pesan error.

### AC-02 — Dataset Analysis

Given:
Pengguna telah memilih dataset.

When:
Pengguna meminta agent menghitung rata-rata sebuah kolom.

Then:
- Agent memilih tools yang sesuai.
- Sistem memvalidasi kolom dan tipe data.
- Tools menghitung rata-rata.
- Agent menampilkan hasil perhitungan aktual.
- Kolom yang tidak valid menghasilkan pesan error.

### AC-03 — Data Preprocessing

Given:
Dataset memiliki missing values.

When:
Pengguna meminta agent menghapus baris dengan data kosong.

Then:
- Agent mendeteksi missing values.
- Agent menjelaskan perubahan yang akan dilakukan.
- Agent meminta persetujuan pengguna.
- Sistem membuat working copy.
- Tools melakukan pengolahan setelah disetujui.
- Dataset asli tidak berubah.
- Jika ditolak, perubahan tidak dilakukan.

### AC-04 — Data Visualization

Given:
Pengguna memiliki dataset yang valid.

When:
Pengguna meminta grafik penjualan bulanan.

Then:
- Agent memilih kolom yang relevan.
- Agent menghitung agregasi penjualan.
- Agent memilih grafik yang sesuai.
- Sistem menampilkan grafik.
- Grafik memiliki judul, label, dan satuan yang jelas.

### AC-05 — Conversation Memory

Given:
Pengguna telah melakukan analisis dataset.

When:
Pengguna memberikan pertanyaan lanjutan.

Then:
- Agent memahami konteks percakapan sebelumnya.
- Agent menggunakan dataset yang sesuai.
- Agent memberikan hasil analisis lanjutan.
- Agent meminta klarifikasi jika konteks tidak cukup.

### AC-06 — Report Generation

Given:
Pengguna telah menyelesaikan analisis.

When:
Pengguna meminta laporan PDF.

Then:
- Sistem mengumpulkan hasil analisis.
- Agent membuat ringkasan dan insight.
- Sistem menghasilkan laporan PDF.
- Pengguna dapat mengunduh laporan.

### AC-07 — Data Isolation

Given:
Terdapat dua pengguna dengan dataset berbeda.

When:
Salah satu pengguna mencoba mengakses dataset pengguna lain.

Then:
- Sistem menolak akses.
- Data pengguna lain tidak ditampilkan.
- Penolakan akses dapat dicatat oleh sistem.

### AC-08 — Tool Execution Failure

Given:
Agent sedang menjalankan sebuah tool.

When:
Tool mengalami kegagalan.

Then:
- Sistem menangani error.
- Percobaan ulang tidak melebihi batas.
- Agent menjelaskan kegagalan kepada pengguna.
- Agent tidak menghasilkan perhitungan palsu.

---

## 11. Frontend Requirements

| Page | Main Components |
|---|---|
| Login | Email input, password input, login button |
| Register | Registration form |
| Forgot Password | Password recovery form |
| Dashboard | Summary cards, recent datasets, recent analysis |
| AI Chat | Chat history, message input, attachment, response |
| My Datasets | Upload area, dataset list, dataset actions |
| Dataset Detail | Dataset information, column information, preview |
| Analysis Workspace | Data table, statistics, chart, insight |
| Reports | Report list, report preview, export button |
| History | Conversation and analysis history |
| Settings | Profile, preferences, theme |

### Frontend First Rules

Pada Phase 1:

- Seluruh halaman menggunakan dummy data.
- Authentication hanya berupa simulasi UI.
- Upload dataset berupa simulasi interaksi.
- Respons AI menggunakan dummy response.
- Grafik menggunakan dummy dataset.
- Export laporan berupa simulasi UI.
- Belum menggunakan API backend.
- Belum menggunakan database.
- Belum mengintegrasikan LLM.
- Tidak menggunakan data pribadi atau dataset sensitif.

---

## 12. Requirements Summary

| Module | Total Requirements |
|---|---:|
| Authentication | 7 |
| Data Management | 11 |
| Data Preprocessing | 12 |
| Data Analysis | 10 |
| Data Visualization | 11 |
| AI Insight & Reporting | 9 |
| Conversational AI | 15 |
| Advanced Intelligence | 8 |
| Security & Monitoring | 14 |
| Total Functional Requirements | 97 |
| Non-Functional Requirements | 28 |
| Total Requirements | 125 |

---

## 13. Document Approval

- [ ] Functional requirements reviewed
- [ ] Feature scope reviewed
- [ ] Feature priorities reviewed
- [ ] Business rules reviewed
- [ ] Acceptance criteria reviewed
- [ ] Frontend requirements reviewed
- [ ] Requirements finalized

---

## 14. Next Step

Create USER_FLOW.md to define how users interact
with the DataPilot AI application.
## Hybrid Workflow Enhancement

Product mendukung conversational Ask Your Data dan draft workflow AI atau
manual. Keduanya diarahkan ke shared workflow schema; frontend transformation
tidak mengaktifkan execution atau approval backend.
