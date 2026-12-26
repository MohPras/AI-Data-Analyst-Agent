# DataPilot AI — UI/UX Design

> **Concept revision:** DataPilot AI sekarang merupakan Intelligent AI-Powered Data Analysis & Visual Workflow Platform. Layout aktif berpusat pada AI Workflow Canvas yang menggabungkan assistant panel, node inspector, execution logs, dan AI-generated dashboard. Wireframe authentication/chat lama yang tidak relevan dianggap legacy reference.

## 1. Document Information

| Information | Description |
|---|---|
| Project Name | DataPilot AI |
| Document | UI/UX Design |
| Version | 1.0 |
| Phase | Phase 0 - Project Planning & Design |
| Status | Draft |
| Design Approach | Modern Minimalist AI SaaS |

---

## 2. Design Objectives

- Membuat antarmuka yang modern dan profesional.
- Mempermudah pengguna dalam melakukan analisis data.
- Menampilkan informasi secara jelas dan terstruktur.
- Memprioritaskan interaksi dengan AI Agent.
- Mendukung desktop, tablet, dan mobile.
- Menjaga konsistensi desain antarhalaman.
- Mendukung light mode dan dark mode.
- Menampilkan hasil analisis secara mudah dipahami.

---

## 3. Design Principles

### 3.1 Simplicity

Antarmuka harus sederhana dan tidak memiliki
elemen visual yang berlebihan.

### 3.2 Consistency

Seluruh halaman menggunakan warna, typography,
spacing, dan komponen yang konsisten.

### 3.3 Accessibility

Antarmuka harus memiliki kontras warna yang cukup,
label yang jelas, keyboard navigation, dan focus states.

### 3.4 Data First

Dataset, statistik, visualisasi, dan insight
menjadi fokus utama aplikasi.

### 3.5 Conversational Experience

Pengguna dapat melakukan analisis melalui
percakapan bahasa natural.

### 3.6 Feedback

Setiap tindakan pengguna harus memberikan
feedback berupa loading, success, atau error.

---

## 4. Design System

### 4.1 Color Palette

| Token | Color | Usage |
|---|---|---|
| Primary | #2563EB | Primary actions |
| Secondary | #64748B | Secondary text |
| Accent | #8B5CF6 | AI-related elements |
| Success | #16A34A | Successful operations |
| Warning | #F59E0B | Warning states |
| Error | #DC2626 | Error states |
| Info | #0EA5E9 | Information |
| Background | #F8FAFC | Application background |
| Surface | #FFFFFF | Cards and panels |
| Border | #E2E8F0 | Component borders |
| Text Primary | #0F172A | Main text |
| Text Secondary | #64748B | Supporting text |

### 4.2 Dark Mode

| Token | Color |
|---|---|
| Background | #0F172A |
| Surface | #1E293B |
| Border | #334155 |
| Text Primary | #F8FAFC |
| Text Secondary | #94A3B8 |
| Primary | #60A5FA |
| Accent | #A78BFA |

### 4.3 Typography

Font Family: Inter

| Element | Font Size | Font Weight |
|---|---|---|
| Display Heading | 32px | 700 |
| Page Heading | 24px | 600 |
| Section Heading | 20px | 600 |
| Card Heading | 16px | 600 |
| Body | 14px | 400 |
| Small Text | 12px | 400 |
| Button | 14px | 500 |
| Label | 12px | 500 |

### 4.4 Spacing

Use a consistent 4px spacing system.

- 4px
- 8px
- 12px
- 16px
- 24px
- 32px
- 48px
- 64px

### 4.5 Border Radius

| Component | Radius |
|---|---|
| Input | 8px |
| Button | 8px |
| Card | 12px |
| Dialog | 16px |
| Badge | Full |
| Avatar | Full |

### 4.6 Icons

Icon Library: Lucide Icons

Icons digunakan untuk navigasi, action buttons,
status, file types, dan feedback.

---

## 5. Application Layout

> **Scope revision:** DataPilot AI menggunakan single-user workspace.
> Header tidak menampilkan user profile, avatar, notification, atau logout.
> Authentication screens dan account management berada di luar scope saat ini.

### 5.1 Desktop Layout

```text
+-------------------------------------------------------+
| Header                         Theme | User Profile   |
+-------------+-----------------------------------------+
|             |                                         |
| Sidebar     |                                         |
|             |                                         |
| Dashboard   |           Main Content                  |
| AI Chat     |                                         |
| Datasets    |                                         |
| Workspace   |                                         |
| Reports     |                                         |
| History     |                                         |
| Settings    |                                         |
|             |                                         |
| Logout      |                                         |
+-------------+-----------------------------------------+
```

### 5.2 Layout Specification

| Component | Specification |
|---|---|
| Header Height | 64px |
| Sidebar Width | 240px |
| Collapsed Sidebar | 64px |
| Content Padding | 24px |
| Mobile Content Padding | 16px |
| Main Content | Flexible Width |

### 5.3 Responsive Breakpoints

| Device | Width |
|---|---|
| Mobile | Below 768px |
| Tablet | 768px - 1023px |
| Desktop | 1024px and above |

### 5.4 Responsive Behavior

Desktop:
- Sidebar ditampilkan secara penuh.
- Workspace dapat menggunakan beberapa panel.

Tablet:
- Sidebar dapat diperkecil.
- Panel dapat disusun secara vertikal.

Mobile:
- Sidebar menggunakan navigation drawer.
- Konten menggunakan single-column layout.
- Tabel mendukung horizontal scrolling.
- Chat input tetap mudah dijangkau.

---

## 6. Navigation

Navigation utama langsung tersedia setelah aplikasi dibuka; tidak ada login
atau authentication guard. Authentication dapat ditambahkan sebagai opsi
ketika aplikasi dikembangkan menjadi produk multi-user.

### Main Navigation

| Menu | Route | Icon |
|---|---|---|
| Dashboard | /dashboard | LayoutDashboard |
| AI Chat | /chat | MessagesSquare |
| My Datasets | /datasets | Database |
| Analysis Workspace | /workspace | ChartColumn |
| Reports | /reports | FileText |
| History | /history | History |
| Settings | /settings | Settings |
| Logout | Action | LogOut |

### Header Components

- Page title
- Breadcrumb
- Theme toggle
- Notification placeholder
- User avatar
- User profile dropdown

---

## 7. Page Design and Wireframes

### 7.1 Login Page

Route: /login

```text
+--------------------------------------+
|             DataPilot AI             |
|                                      |
|           Welcome Back               |
|                                      |
| Email                                |
| [                                  ] |
|                                      |
| Password                             |
| [                                  ] |
|                                      |
|                    Forgot Password?  |
|                                      |
| [              Login               ] |
|                                      |
| Don't have an account? Register      |
+--------------------------------------+
```

Components:

- Application logo
- Email input
- Password input
- Show password toggle
- Login button
- Forgot password link
- Register link
- Form validation message

---

### 7.2 Register Page

Route: /register

Components:

- Application logo
- Full name input
- Email input
- Password input
- Confirm password input
- Register button
- Login link
- Form validation message

---

### 7.3 Password Recovery Pages

Routes:

- /forgot-password
- /reset-password

Components:

- Email input
- Send reset link button
- New password input
- Confirm password input
- Reset password button
- Confirmation message
- Back to login link

---

### 7.4 Dashboard

Route: /dashboard

```text
+--------------------------------------------------+
| Welcome back!                                    |
| Here's your data analysis overview.              |
+-----------+-----------+-----------+--------------+
| Datasets  | Analyses  | Chats     | Reports      |
|    4      |    12     |    8      |    3         |
+-----------+-----------+-----------+--------------+
| Quick Actions                                    |
| [Upload Dataset] [New Chat] [View Reports]        |
+--------------------------------------------------+
| Recent Datasets       | Recent Analysis          |
|                       |                          |
| sales_data.csv        | Monthly Sales            |
| customers.xlsx        | Customer Analysis        |
| inventory.csv         | Missing Values Check     |
+-----------------------+--------------------------+
| Recent Conversations                             |
+--------------------------------------------------+
```

Components:

- Welcome section
- Dataset summary card
- Analysis summary card
- Conversation summary card
- Report summary card
- Quick actions
- Recent datasets
- Recent analysis
- Recent conversations
- Empty states

---

### 7.5 AI Chat

Routes:

- /chat
- /chat/[id]

```text
+---------------+------------------------------------+
| New Chat      | Dataset: sales_data.csv            |
+---------------+------------------------------------+
|               |                                    |
| Chat History  | User Message                       |
|               | Analyze monthly sales              |
| Sales         |                                    |
| Customers     | AI Agent Response                  |
| Inventory     |                                    |
|               | Statistical Summary                |
|               |                                    |
|               | [Chart Visualization]              |
|               |                                    |
|               | AI Insight                         |
|               |                                    |
|               +------------------------------------+
|               | Ask anything about your data...    |
|               | [Attach]                  [Send]   |
+---------------+------------------------------------+
```

Components:

- New conversation button
- Conversation history
- Conversation actions
- Dataset selector
- User message
- Assistant message
- Markdown renderer
- Data table renderer
- Chart renderer
- Tool execution indicator
- Streaming indicator
- Approval dialog
- Message input
- File attachment
- Send button
- Stop generation button
- Suggested prompts

### Empty Chat State

Display suggested prompts:

- Summarize my dataset.
- Check missing values.
- Calculate descriptive statistics.
- Create a sales chart.
- Generate an analysis report.

---

### 7.6 My Datasets

Route: /datasets

```text
+--------------------------------------------------+
| My Datasets                      [Upload Dataset] |
+--------------------------------------------------+
|                                                  |
|          Drag and drop your dataset              |
|                  CSV / Excel                     |
|                 [Browse Files]                   |
|                                                  |
+--------------------------------------------------+
| Search datasets...              [Filter] [Sort]  |
+--------------------------------------------------+
| Name          | Rows  | Columns | Status | Action |
| sales.csv     | 1200  | 8       | Ready  | ...    |
| customers.xlsx| 850   | 12      | Ready  | ...    |
| inventory.csv | 320   | 6       | Ready  | ...    |
+--------------------------------------------------+
```

Components:

- Upload button
- Drag and drop upload area
- Dataset search
- Filter
- Sort
- Dataset table
- File type indicator
- Dataset status
- Dataset action menu
- Pagination
- Delete confirmation dialog

---

### 7.7 Dataset Detail

Route: /datasets/[id]

```text
+--------------------------------------------------+
| sales_data.csv                  [Analyze Dataset] |
+--------------------------------------------------+
| Rows      | Columns    | Missing     | Duplicates |
| 1,200     | 8          | 15          | 3          |
+--------------------------------------------------+
| Overview | Data Preview | Columns | Data Quality  |
+--------------------------------------------------+
| ID | Product | Category | Date | Quantity | Sales |
| 1  | Laptop  | Tech     | ...  | 2        | ...   |
| 2  | Mouse   | Tech     | ...  | 5        | ...   |
| 3  | Chair   | Office   | ...  | 3        | ...   |
+--------------------------------------------------+
| Pagination                                       |
+--------------------------------------------------+
```

Components:

- Dataset title
- Dataset metadata
- Dataset summary cards
- Overview tab
- Data preview tab
- Column information tab
- Data quality tab
- Missing values summary
- Duplicate summary
- Analyze dataset button
- Download dataset button

---

### 7.8 Analysis Workspace

Route: /workspace

```text
+--------------------------------------------------+
| Analysis Workspace                               |
| Dataset: sales_data.csv       [Generate Report]  |
+--------------------------------------------------+
| Total Sales | Average Sales | Max Sales | Growth  |
+--------------------------------------------------+
|                                                  |
|              Interactive Chart                   |
|                                                  |
+--------------------------------------------------+
| Statistical Summary       | AI Insight           |
|                           |                      |
| Mean                      | Key Findings         |
| Median                    | Recommendations      |
| Standard Deviation        | Trend Explanation    |
+---------------------------+----------------------+
| Data Table                                       |
+--------------------------------------------------+
| [Continue Analysis]        [Export Dataset]       |
+--------------------------------------------------+
```

Components:

- Dataset selector
- Analysis selector
- Statistical summary cards
- Interactive charts
- Data table
- AI insight panel
- Chart configuration
- Continue analysis button
- Generate report button
- Export dataset button

---

### 7.9 Reports

Routes:

- /reports
- /reports/[id]

```text
+--------------------------------------------------+
| Reports                                          |
+--------------------------------------------------+
| Search reports...                     [Filter]   |
+--------------------------------------------------+
| Monthly Sales Analysis                           |
| Generated: Date                                  |
| [Preview] [Download PDF] [Delete]                 |
+--------------------------------------------------+
| Customer Analysis                                |
| Generated: Date                                  |
| [Preview] [Download PDF] [Delete]                 |
+--------------------------------------------------+
```

Components:

- Report list
- Report search
- Report filter
- Report preview
- Report status
- Download button
- Delete confirmation dialog

---

### 7.10 History

Route: /history

Components:

- Conversation history tab
- Analysis history tab
- Search
- Date filter
- Dataset filter
- History item
- Restore conversation button
- View analysis button
- Delete confirmation dialog

---

### 7.11 Settings

Route: /settings

Components:

- Profile settings
- Full name input
- Email display
- Avatar
- Appearance settings
- Light mode
- Dark mode
- System theme
- AI preferences
- Analysis preferences
- Change password
- Save settings button

---

## 8. Reusable UI Components

### 8.1 Basic Components

- Button
- Input
- Textarea
- Select
- Checkbox
- Radio Group
- Switch
- Label
- Badge
- Avatar
- Tooltip
- Separator

### 8.2 Layout Components

- AppShell
- AppSidebar
- AppHeader
- PageHeader
- Breadcrumb
- ContentContainer
- MobileNavigation

### 8.3 Feedback Components

- LoadingSpinner
- Skeleton
- EmptyState
- ErrorState
- Alert
- Toast
- ConfirmationDialog
- ApprovalDialog
- ProgressIndicator

### 8.4 Data Components

- DatasetCard
- DatasetTable
- DatasetPreview
- DatasetSelector
- DatasetUpload
- ColumnInformation
- DataQualitySummary
- StatisticsCard
- DataTable
- Pagination

### 8.5 AI Chat Components

- ChatSidebar
- ChatHistory
- ChatHeader
- ChatMessage
- UserMessage
- AssistantMessage
- ChatInput
- FileAttachment
- SuggestedPrompts
- ToolExecutionStatus
- StreamingIndicator
- MarkdownRenderer
- StructuredResultRenderer

### 8.6 Visualization Components

- ChartContainer
- BarChart
- LineChart
- PieChart
- ScatterPlot
- Histogram
- BoxPlot
- Heatmap
- AreaChart
- ChartLegend
- ChartTooltip

### 8.7 Report Components

- ReportCard
- ReportList
- ReportPreview
- ReportStatus
- ExportDialog

---

## 9. Component States

Setiap komponen utama harus memiliki state
yang sesuai dengan kondisi aplikasi.

| State | Description |
|---|---|
| Default | Normal state |
| Hover | Pointer interaction |
| Focus | Keyboard or input focus |
| Active | Selected component |
| Disabled | Action unavailable |
| Loading | Operation in progress |
| Empty | No available data |
| Success | Operation successful |
| Error | Operation failed |

---

## 10. User Feedback

### Success Messages

- Dataset uploaded successfully.
- Analysis completed successfully.
- Report generated successfully.
- Settings saved successfully.

### Error Messages

- Invalid file format.
- File size exceeds the allowed limit.
- Dataset could not be loaded.
- Analysis failed. Please try again.
- Unable to generate report.
- Connection error.

### Confirmation Dialogs

- Delete dataset
- Delete conversation
- Delete report
- Modify dataset
- Logout

### Human Approval Dialog

```text
+--------------------------------------+
| Approve Data Modification            |
|                                      |
| Proposed action:                     |
| Remove rows with missing values.     |
|                                      |
| Affected rows: 15                    |
| Original dataset will be preserved.  |
|                                      |
| [Reject]              [Approve]      |
+--------------------------------------+
```

---

## 11. Data Visualization Guidelines

- Setiap grafik harus memiliki judul.
- Axis harus memiliki label dan satuan.
- Warna kategori harus konsisten.
- Grafik harus sesuai dengan karakteristik data.
- Grafik harus mendukung tooltip.
- Grafik harus dapat ditampilkan secara responsif.
- Grafik harus memiliki loading dan empty states.
- Nilai yang ditampilkan harus berasal dari
  hasil analisis aktual setelah backend terintegrasi.
- Grafik dummy harus ditandai sebagai demo data.

---

## 12. Frontend Technology

| Category | Technology |
|---|---|
| Framework | Next.js App Router |
| Language | TypeScript |
| Styling | Tailwind CSS |
| UI Library | shadcn/ui |
| Icons | Lucide React |
| Font | Inter |
| Visualization | Plotly.js |
| Theme Management | next-themes |
| Markdown | react-markdown |
| Data Table | TanStack Table |
| Form Management | React Hook Form |
| Form Validation | Zod |

Library tambahan dapat dipasang secara bertahap
sesuai kebutuhan implementasi.

---

## 13. Proposed Frontend Structure

```text
frontend/
├── app/
│   ├── (auth)/
│   │   ├── login/
│   │   ├── register/
│   │   ├── forgot-password/
│   │   └── reset-password/
│   │
│   ├── (dashboard)/
│   │   ├── dashboard/
│   │   ├── chat/
│   │   │   └── [id]/
│   │   ├── datasets/
│   │   │   └── [id]/
│   │   ├── workspace/
│   │   ├── reports/
│   │   │   └── [id]/
│   │   ├── history/
│   │   ├── settings/
│   │   └── layout.tsx
│   │
│   ├── globals.css
│   ├── layout.tsx
│   └── page.tsx
│
├── components/
│   ├── ui/
│   ├── layout/
│   ├── auth/
│   ├── dashboard/
│   ├── chat/
│   ├── datasets/
│   ├── analysis/
│   ├── charts/
│   ├── reports/
│   └── shared/
│
├── hooks/
├── lib/
├── types/
├── mocks/
├── public/
├── package.json
└── next.config.ts
```

Struktur folder dibuat secara bertahap sesuai
kebutuhan development.

---

## 14. Dummy Data Specification

Pada Phase 1, frontend menggunakan dummy data
untuk mendemonstrasikan seluruh alur aplikasi.

### Dummy Datasets

| Name | Rows | Columns |
|---|---:|---:|
| sales_data.csv | 1200 | 8 |
| customer_data.xlsx | 850 | 12 |
| inventory.csv | 320 | 6 |
| employee_data.csv | 150 | 10 |

### Dummy Dashboard

- Total datasets: 4
- Total analyses: 12
- Total conversations: 8
- Total reports: 3

### Dummy Monthly Sales

| Month | Sales (IDR) |
|---|---:|
| January | 30000000 |
| February | 35000000 |
| March | 45000000 |
| April | 50000000 |
| May | 55000000 |
| June | 65000000 |

### Dummy Analysis Result

- Total sales: Rp280,000,000
- Average monthly sales: Rp46,666,666.67
- Highest sales: Rp65,000,000
- Lowest sales: Rp30,000,000
- January to June growth: 116.67%

Seluruh dummy data disimpan secara terpusat
di folder mocks agar mudah diganti dengan API
response pada phase berikutnya.

---

## 15. Phase 1 Design Scope

### Included

- Design system
- Application layout
- Responsive navigation
- Authentication UI
- Dashboard
- AI Chat interface
- Dataset management interface
- Dataset detail
- Analysis workspace
- Reports interface
- History interface
- Settings interface
- Light and dark mode
- Dummy data
- Loading states
- Empty states
- Error states
- Approval dialog simulation

### Excluded

- Real authentication
- Backend API integration
- Supabase integration
- LLM integration
- Actual AI Agent
- Actual dataset processing
- Actual report generation
- Real-time agent execution

---

## 16. UI/UX Acceptance Criteria

- [ ] Seluruh halaman dapat diakses melalui navigasi.
- [ ] Layout konsisten antarhalaman.
- [ ] Tampilan mendukung desktop dan mobile.
- [ ] Light mode berfungsi.
- [ ] Dark mode berfungsi.
- [ ] Form memiliki validation states.
- [ ] Dataset upload dapat disimulasikan.
- [ ] Dataset preview dapat ditampilkan.
- [ ] Chat dapat disimulasikan.
- [ ] Dummy chart dapat ditampilkan.
- [ ] Approval dialog dapat disimulasikan.
- [ ] Report preview dapat ditampilkan.
- [ ] Loading states tersedia.
- [ ] Empty states tersedia.
- [ ] Error states tersedia.
- [ ] Tidak terdapat horizontal overflow pada halaman.
- [ ] Tabel lebar dapat di-scroll secara horizontal.
- [ ] Tidak terdapat broken navigation.
- [ ] Seluruh dummy data konsisten.
- [ ] Seluruh simulasi ditandai sebagai demo.

---

## 17. Design Validation

> **Single-user scope override:** The legacy authentication wireframes,
> profile/account controls, notification placeholder, and logout items are
> deferred. The active shell consists of sidebar navigation, breadcrumb,
> theme toggle, and main content area.

- [ ] Color palette approved
- [ ] Typography approved
- [ ] Application layout approved
- [ ] Navigation approved
- [ ] Authentication wireframe approved
- [ ] Dashboard wireframe approved
- [ ] AI Chat wireframe approved
- [ ] Dataset management wireframe approved
- [ ] Dataset detail wireframe approved
- [ ] Analysis workspace wireframe approved
- [ ] Reports wireframe approved
- [ ] History wireframe approved
- [ ] Settings wireframe approved
- [ ] Responsive design approved
- [ ] Reusable components reviewed
- [ ] UI/UX design finalized

---

## 18. Next Step

Finalize the DataPilot AI Project Blueprint
and validate all Phase 0 documentation before
starting Phase 1 - Frontend Development.
