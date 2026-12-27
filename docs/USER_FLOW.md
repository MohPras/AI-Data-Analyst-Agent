# DataPilot AI — User Flow

> **Concept revision:** Flow aktif adalah upload/select dataset -> profiling -> prompt -> AI workflow planning -> validation -> visual canvas -> approval -> execution -> dashboard, insight, report, dan export. Flow authentication dan halaman chat terpisah adalah legacy reference.

> **Implementation boundary:** Dataset exploration selesai pada Dataset Detail. User-facing preprocessing, analysis, dan visualization dijalankan melalui AI-generated workflow setelah planner/validator/executor tersedia; API preview clients tidak diekspos sebagai manual processing UI.

## 1. Document Information

| Information | Description |
|---|---|
| Project Name | DataPilot AI |
| Document | User Flow |
| Version | 1.0 |
| Phase | Phase 0 - Project Planning & Design |
| Status | Draft |

---

## 2. Purpose

Dokumen ini mendefinisikan alur interaksi pengguna
dengan aplikasi DataPilot AI, mulai dari autentikasi,
pengelolaan dataset, analisis data menggunakan AI Agent,
hingga pembuatan dan pengunduhan laporan.

Dokumen ini menjadi acuan dalam pengembangan UI/UX,
frontend, backend, dan AI Agent.

---

## 3. User Roles

| Role | Description |
|---|---|
| Guest | Pengguna yang belum login |
| User | Pengguna yang telah login |
| AI Agent | Sistem yang menjalankan instruksi pengguna |

---

## 4. Application Navigation

> **Scope revision:** User flow aktif dimulai langsung dari single-user
> workspace. Login, register, password recovery, logout, dan session guard
> tidak digunakan. Authentication hanya opsi untuk pengembangan multi-user.

```mermaid
flowchart TD
    A[DataPilot AI] --> B[Public Pages]
    A --> C[Protected Pages]

    B --> B1[Login]
    B --> B2[Register]
    B --> B3[Forgot Password]

    C --> C1[Dashboard]
    C --> C2[AI Chat]
    C --> C3[My Datasets]
    C --> C4[Analysis Workspace]
    C --> C5[Reports]
    C --> C6[History]
    C --> C7[Settings]

    C3 --> D[Dataset Detail]
    C5 --> E[Report Detail]
```

### Sidebar Navigation — Single-user Workspace

- Dashboard
- AI Chat
- My Datasets
- Analysis Workspace
- Reports
- History
- Settings

---

## 5. Main User Flow

```mermaid
flowchart TD
    A([Start]) --> B[Open DataPilot AI]
    B --> C{Authenticated?}

    C -->|No| D[Login or Register]
    D --> E{Authentication Successful?}
    E -->|No| D
    E -->|Yes| F[Dashboard]

    C -->|Yes| F

    F --> G[Upload or Select Dataset]
    G --> H[Dataset Validation]

    H --> I{Valid Dataset?}
    I -->|No| J[Display Error]
    J --> G

    I -->|Yes| K[Dataset Preview]
    K --> L[Open AI Chat]
    L --> M[Enter User Prompt]
    M --> N[AI Agent Processing]
    N --> O[Display Analysis Result]

    O --> P{Next Action}

    P -->|Follow-up Analysis| M
    P -->|Generate Report| Q[Generate Report]
    P -->|New Dataset| G
    P -->|Finish| S[Return to Dashboard]

    Q --> R[Download Report]
    R --> S

    S --> T([End])
```

---

## 6. Authentication Flow (Opsional Multi-user)

Bagian authentication pada dokumen lama hanya menjadi referensi opsi
pengembangan multi-user. Flow aktif Phase 1 tidak menggunakan bagian ini.

### 6.1 Registration Flow

```mermaid
flowchart TD
    A[Open Register Page] --> B[Enter Full Name]
    B --> C[Enter Email]
    C --> D[Enter Password]
    D --> E[Confirm Password]
    E --> F[Submit Registration]

    F --> G{Valid Input?}

    G -->|No| H[Display Validation Error]
    H --> B

    G -->|Yes| I[Create Account]
    I --> J[Email Verification if Required]
    J --> K[Login Page]
```

### 6.2 Login Flow

```mermaid
flowchart TD
    A[Open Login Page] --> B[Enter Email and Password]
    B --> C[Click Login]
    C --> D{Valid Credentials?}

    D -->|No| E[Display Error Message]
    E --> B

    D -->|Yes| F[Create User Session]
    F --> G[Redirect to Dashboard]
```

### 6.3 Forgot Password Flow

```mermaid
flowchart TD
    A[Login Page] --> B[Forgot Password]
    B --> C[Enter Email]
    C --> D[Submit Request]
    D --> E[Display Generic Confirmation]
    E --> F[Receive Reset Link if Account Exists]
    F --> G[Enter New Password]
    G --> H[Confirm Password]
    H --> I[Reset Password]
    I --> J[Return to Login]
```

### 6.4 Logout Flow

```mermaid
flowchart TD
    A[Authenticated User] --> B[Click Logout]
    B --> C[Destroy User Session]
    C --> D[Redirect to Login Page]
```

---

## 7. Dashboard Flow

```mermaid
flowchart TD
    A[Dashboard] --> B[View Dataset Summary]
    A --> C[View Recent Analysis]
    A --> D[View Recent Conversations]
    A --> E[View Recent Reports]
    A --> F[Quick Actions]

    F --> G[Upload Dataset]
    F --> H[Start New Chat]
    F --> I[View Datasets]
    F --> J[View Reports]
```

### Dashboard Components

- Welcome message
- Total datasets
- Total conversations
- Total analyses
- Total reports
- Recent datasets
- Recent conversations
- Recent analysis
- Quick actions

---

## 8. Dataset Management Flow

### 8.1 Upload Dataset

```mermaid
flowchart TD
    A[My Datasets] --> B[Click Upload Dataset]
    B --> C[Select CSV or Excel File]
    C --> D[Validate File]

    D --> E{Valid File?}

    E -->|No| F[Display Validation Error]
    F --> C

    E -->|Yes| G[Load Dataset]
    G --> H[Generate Dataset Profile]
    H --> I[Save Dataset]
    I --> J[Display Dataset Detail]
    J --> K[Start Analysis]
```

### 8.2 Dataset Detail

```mermaid
flowchart TD
    A[My Datasets] --> B[Select Dataset]
    B --> C[Dataset Detail]

    C --> D[Dataset Information]
    C --> E[Data Preview]
    C --> F[Column Information]
    C --> G[Missing Values Summary]
    C --> H[Duplicate Summary]
    C --> I[Dataset Actions]

    I --> J[Analyze Dataset]
    I --> K[Rename Dataset]
    I --> L[Download Dataset]
    I --> M[Delete Dataset]
```

### 8.3 Delete Dataset

```mermaid
flowchart TD
    A[Select Dataset] --> B[Click Delete]
    B --> C[Confirmation Dialog]
    C --> D{Confirmed?}

    D -->|No| E[Cancel Operation]
    D -->|Yes| F[Delete Dataset]
    F --> G[Update Dataset List]
```

---

## 9. AI Chat Flow

```mermaid
flowchart TD
    A[Open AI Chat] --> B[New or Existing Conversation]
    B --> C{Dataset Selected?}

    C -->|No| D[Upload or Select Dataset]
    D --> E[Enter User Prompt]

    C -->|Yes| E

    E --> F[Send Message]
    F --> G[AI Agent Understands Intent]

    G --> H{Need Clarification?}

    H -->|Yes| I[Ask Clarification]
    I --> E

    H -->|No| J[Select Tools]
    J --> K[Execute Agent Workflow]
    K --> L[Validate Result]

    L --> M{Successful?}

    M -->|No| N[Display Error or Retry Within Limit]
    N --> E

    M -->|Yes| O[Generate Response]
    O --> P[Display Analysis Result]
    P --> Q[Save Conversation History]

    Q --> R{Continue Conversation?}

    R -->|Yes| E
    R -->|No| S([End])
```

### Example User Prompts

- Tampilkan informasi dataset ini.
- Berapa jumlah baris dan kolom?
- Apakah terdapat missing values?
- Hitung rata-rata penjualan.
- Tampilkan lima produk terlaris.
- Buat grafik penjualan per bulan.
- Bandingkan penjualan setiap kategori.
- Buat ringkasan hasil analisis.
- Buat laporan dalam format PDF.

---

## 10. Data Preprocessing Flow

```mermaid
flowchart TD
    A[User Requests Data Cleaning]
    A --> B[Agent Inspects Dataset]
    B --> C[Identify Data Issues]
    C --> D[Prepare Cleaning Plan]
    D --> E[Display Proposed Changes]
    E --> F[Request User Approval]

    F --> G{Approved?}

    G -->|No| H[Cancel Operation]
    G -->|Yes| I[Create Working Copy]

    I --> J[Execute Preprocessing]
    J --> K[Validate Processed Data]

    K --> L{Valid Result?}

    L -->|No| M[Discard Failed Changes]
    M --> N[Display Error]

    L -->|Yes| O[Save Processed Dataset]
    O --> P[Display Before and After Summary]
    P --> Q[Return Analysis Result]
```

### Business Rules

- Dataset asli tidak boleh diubah secara langsung.
- Agent harus menjelaskan perubahan yang akan dilakukan.
- Pengguna harus menyetujui perubahan dataset.
- Pengolahan dilakukan pada working copy.
- Jika proses gagal, dataset sebelumnya tetap tersedia.

---

## 11. Data Analysis Flow

```mermaid
flowchart TD
    A[User Requests Analysis]
    A --> B[Identify Analysis Intent]
    B --> C[Identify Relevant Columns]
    C --> D[Validate Data Types]

    D --> E{Valid Parameters?}

    E -->|No| F[Request Clarification]
    F --> A

    E -->|Yes| G[Select Analysis Tool]

    G --> H[Execute Calculation]
    H --> I[Validate Calculation Result]

    I --> J{Valid Result?}

    J -->|No| K[Display Error]
    J -->|Yes| L[Generate Insight]

    L --> M[Display Statistics]
    L --> N[Display Data Table]
    L --> O[Display Explanation]

    M --> P[Save Analysis History]
    N --> P
    O --> P
```

### Supported Analysis

- Descriptive statistics
- Aggregation
- Grouping
- Frequency analysis
- Correlation analysis
- Trend analysis
- Comparative analysis
- Top and bottom analysis
- Percentage analysis

---

## 12. Data Visualization Flow

```mermaid
flowchart TD
    A[User Requests Visualization]
    A --> B[Identify Visualization Objective]
    B --> C[Identify Relevant Data]
    C --> D[Prepare Data]
    D --> E[Select Chart Type]
    E --> F[Generate Chart]
    F --> G[Validate Chart]
    G --> H[Display Interactive Chart]

    H --> I{Next Action}

    I -->|Change Chart Type| E
    I -->|Download Chart| J[Export Chart]
    I -->|Further Analysis| K[Return to AI Chat]
    I -->|Finish| L([End])
```

### Supported Charts

- Bar chart
- Line chart
- Pie chart
- Scatter plot
- Histogram
- Box plot
- Heatmap
- Area chart

---

## 13. Analysis Workspace Flow

```mermaid
flowchart TD
    A[Open Analysis Workspace]
    A --> B[Select Dataset]
    B --> C[Select Analysis Result]

    C --> D[Data Table]
    C --> E[Statistical Summary]
    C --> F[Chart Visualization]
    C --> G[AI Insight]

    D --> H[Explore Analysis]
    E --> H
    F --> H
    G --> H

    H --> I[Continue Analysis]
    H --> J[Generate Report]
    H --> K[Export Processed Dataset]
```

### Workspace Components

- Dataset selector
- Dataset information
- Interactive data table
- Statistical summary
- Chart visualization
- AI insight panel
- Analysis actions
- Export actions

---

## 14. Report Generation Flow

```mermaid
flowchart TD
    A[User Requests Report]
    A --> B[Select Analysis Result]
    B --> C[Collect Analysis Data]
    C --> D[Generate Summary]
    D --> E[Include Statistics]
    E --> F[Include Charts]
    F --> G[Include AI Insights]
    G --> H[Generate Report Preview]

    H --> I{Approved?}

    I -->|No| J[Revise Report]
    J --> H

    I -->|Yes| K[Generate PDF]
    K --> L[Save Report]
    L --> M[Download Report]
```

### Report Contents

- Report title
- Dataset information
- Analysis objective
- Statistical summary
- Data visualization
- Key findings
- AI insights
- Recommendations
- Conclusion
- Generated date

---

## 15. Export Dataset Flow

```mermaid
flowchart TD
    A[Select Processed Dataset]
    A --> B[Click Export]
    B --> C[Select File Format]

    C -->|CSV| D[Generate CSV]
    C -->|Excel| E[Generate Excel]

    D --> F[Download File]
    E --> F
```

---

## 16. History Flow

```mermaid
flowchart TD
    A[Open History Page]
    A --> B[Conversation History]
    A --> C[Analysis History]

    B --> D[Select Conversation]
    D --> E[Restore Conversation]
    E --> F[Continue AI Chat]

    C --> G[Select Analysis]
    G --> H[View Analysis Result]
    H --> I[Open Analysis Workspace]
```

---

## 17. Settings Flow

```mermaid
flowchart TD
    A[Open Settings]
    A --> B[Profile Settings]
    A --> C[Appearance Settings]
    A --> D[Account Settings]
    A --> E[AI Preferences]

    B --> F[Update Profile]
    C --> G[Select Light or Dark Mode]
    D --> H[Change Password]
    E --> I[Update Analysis Preferences]

    F --> J[Save Changes]
    G --> J
    H --> J
    I --> J
```

---

## 18. Error Handling Flow

```mermaid
flowchart TD
    A[Operation Requested]
    A --> B[Execute Operation]
    B --> C{Successful?}

    C -->|Yes| D[Display Result]
    C -->|No| E[Identify Error]

    E --> F{Retryable Error?}

    F -->|No| G[Display Error Message]
    F -->|Yes| H{Retry Limit Reached?}

    H -->|No| B
    H -->|Yes| G

    G --> I[Allow User to Correct Input or Retry]
```

### Error Scenarios

| Scenario | Expected Behavior |
|---|---|
| Invalid file format | Display validation error |
| File exceeds size limit | Reject upload |
| Empty dataset | Display error |
| Dataset not selected | Request dataset selection |
| Column not found | Request valid column |
| Invalid data type | Explain incompatibility |
| Ambiguous prompt | Request clarification |
| Tool execution failure | Explain error |
| API connection failure | Display connection error |
| Unauthorized access | Reject request |
| Report generation failure | Display error and allow retry |

---

## 19. User Interface States

Setiap halaman dan komponen utama harus memiliki
state yang sesuai dengan kondisi aplikasi.

| State | Description |
|---|---|
| Default | Tampilan awal komponen |
| Empty | Belum terdapat data |
| Loading | Sistem sedang memproses |
| Success | Operasi berhasil |
| Error | Operasi gagal |
| Disabled | Aksi tidak tersedia |
| Confirmation | Membutuhkan konfirmasi pengguna |
| Approval | Membutuhkan persetujuan pengguna |

### AI Chat States

- Empty conversation
- User typing
- Message sent
- Agent processing
- Tool executing
- Waiting for approval
- Streaming response
- Response completed
- Response stopped
- Error response

### Dataset States

- No dataset
- Uploading
- Validating
- Processing
- Ready
- Upload failed
- Processing failed

### Report States

- No report
- Generating
- Preview
- Ready to download
- Generation failed

---

## 20. Frontend Route Mapping

| Page | Route | Access |
|---|---|---|
| Login | /login | Public |
| Register | /register | Public |
| Forgot Password | /forgot-password | Public |
| Reset Password | /reset-password | Recovery |
| Dashboard | /dashboard | Protected |
| AI Chat | /chat | Protected |
| Conversation Detail | /chat/[id] | Protected |
| My Datasets | /datasets | Protected |
| Dataset Detail | /datasets/[id] | Protected |
| Analysis Workspace | /workspace | Protected |
| Reports | /reports | Protected |
| Report Detail | /reports/[id] | Protected |
| History | /history | Protected |
| Settings | /settings | Protected |

---

## 21. Example User Journey

### Scenario: Monthly Sales Analysis

1. Pengguna membuka DataPilot AI.
2. Pengguna melakukan login.
3. Pengguna masuk ke dashboard.
4. Pengguna mengunggah sales_data.csv.
5. Sistem memvalidasi dataset.
6. Sistem menampilkan dataset preview.
7. Pengguna membuka AI Chat.
8. Pengguna memilih dataset penjualan.
9. Pengguna memasukkan prompt:

   "Analisis penjualan setiap bulan dan tampilkan
   grafik tren penjualannya."

10. Agent memahami instruksi pengguna.
11. Agent memilih tools analisis.
12. Tools menghitung total penjualan setiap bulan.
13. Agent menghasilkan line chart.
14. Agent memberikan insight berdasarkan hasil aktual.
15. Pengguna membuka Analysis Workspace.
16. Pengguna melihat statistik dan grafik.
17. Pengguna meminta laporan PDF.
18. Sistem menghasilkan report preview.
19. Pengguna menyetujui laporan.
20. Pengguna mengunduh laporan.
21. Sistem menyimpan riwayat analisis.

---

## 22. Phase 1 Implementation Rules

Pada Phase 1 - Frontend Development, seluruh user flow
akan disimulasikan menggunakan dummy data.

### Implemented in Phase 1

- Page navigation
- Login and registration UI
- Dashboard UI
- Dataset upload simulation
- Dataset preview simulation
- Dummy conversation
- Dummy agent response
- Dummy statistics
- Dummy charts
- Approval dialog simulation
- Report preview simulation
- History UI
- Settings UI
- Loading, empty, success, and error states

### Not Implemented in Phase 1

- Real authentication
- Backend API
- Database connection
- Actual dataset processing
- Actual AI Agent
- LLM integration
- Actual report generation
- Actual file persistence

Seluruh simulasi harus menggunakan data dummy
dan tidak boleh dianggap sebagai hasil analisis aktual.

---

## 23. User Flow Validation

- [ ] Authentication flow reviewed
- [ ] Dashboard flow reviewed
- [ ] Dataset management flow reviewed
- [ ] AI chat flow reviewed
- [ ] Data preprocessing flow reviewed
- [ ] Data analysis flow reviewed
- [ ] Data visualization flow reviewed
- [ ] Analysis workspace flow reviewed
- [ ] Report generation flow reviewed
- [ ] Export flow reviewed
- [ ] History flow reviewed
- [ ] Settings flow reviewed
- [ ] Error handling flow reviewed
- [ ] UI states reviewed
- [ ] Frontend routes reviewed
- [ ] User flow finalized

---

## 24. Next Step

Create UI_DESIGN.md to define the design system,
application layout, page wireframes, and UI components
based on the approved user flow.
## Hybrid Workflow Flow

Pengguna dapat bertanya melalui AI Assistant, membuat draft melalui AI Workflow,
atau menyusun draft melalui Manual Builder. Dataset Source menggunakan stored
filename yang sudah tersedia. Draft dapat ditinjau dan diedit, sedangkan
validation, approval, dan execution tetap planned.
