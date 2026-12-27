# Hybrid Workflow Design

DataPilot AI menggabungkan Ask Your Data, AI-generated workflow, dan Manual
Builder dalam satu shared workflow draft. AI Workflow dan Manual Builder tidak
membuat workflow engine terpisah; keduanya menyiapkan draft yang nantinya akan
divalidasi dan dieksekusi oleh backend.

Dataset Source menyimpan stored filename sebagai reference, bukan isi dataset.
Draft bersifat sequential untuk MVP: satu source, operator berurutan, tanpa
branching, cycle, atau parallel execution. Original dataset tetap immutable.

Frontend dapat menampilkan draft dan configuration dialog, tetapi validation,
approval, authorization, dan execution backend belum tersedia.
## Current frontend implementation

Workflow Workspace sekarang memiliki shared draft state, tab AI Workflow dan
Manual Builder, Node Library dengan click-to-add/drag source, controlled React
Flow canvas, sequential connection guard, active dataset reference dari query
parameter/API, AI Assistant context, bounded chat panel, collapsible planned
results panel, dan compact configuration popup. Save/validate/run tetap
disabled sampai backend workflow support tersedia.

Node Library menggunakan lima category nodes: Dataset Source, Preprocessing,
Analysis, Visualization, dan Output. Operator dipilih di Node Configuration
popup; operator tidak ditampilkan sebagai item draggable terpisah.

Operator Library sekarang menampilkan operator actual di bawah masing-masing
category dan menggunakan operator ID dari typed catalog saat node ditambahkan.
