# 🛡️ In-Game Economy Fraud & Mule Account Detection Engine

A production-grade, multi-layered risk evaluation system and real-time operations dashboard designed to detect Real-Money Trading (RMT), Bot Farm gold funnels, Wealth Mule accounts, and market manipulation in online gaming economies.

---

## 🌟 Key Features

- **Multi-Layered Hybrid Risk Engine**
  - **Trade Velocity Rolling Z-Scores**: Calculates 1-hour and 24-hour transaction frequency z-scores against dynamic global baselines.
  - **Market Price Outlier Deviation**: Flags item trades executed drastically below or above rolling median market prices (e.g. trading common trash items for millions of gold).
  - **NetworkX Topology & Centrality**: Builds directed transaction graphs in real time to calculate in-degree/out-degree ratios, PageRank centrality, and identify hub-and-spoke mule account networks.
  - **Multivariate Isolation Forest (Scikit-Learn)**: Unsupervised anomaly detection scoring multivariate feature vectors across account activity profiles.

- **Automated Escrow & Quarantine System**
  - High-risk transactions (risk score $\ge 0.65$) are automatically intercepted before settlement and placed into **Escrow Quarantine**.
  - Funds and virtual items are safely locked until reviewed by fraud ops investigators.
  - Supports one-click **Approval & Release** or **Fraud Confirmation & Currency Slashing**.

- **Zero-Trust Cryptographic Audit Ledger**
  - Tamper-evident `SecurityAuditLog` powered by a cryptographically linked SHA-256 chain of hashes (`prev_record_hash` $\rightarrow$ `current_hash`).
  - Immutable, append-only security logs preventing internal or external unauthorized modification.

- **Transaction Immutability & Cryptographic Signatures**
  - Append-only model level protection on `TransactionEvent`.
  - Immutability guards preventing retroactive edits to finalized transaction records.

- **Real-Time Fraud Operations Dashboard**
  - **Interactive Mule Network Topology Visualizer**: Visual graph representation of player node relationships, gold volume flows, and flagged hubs.
  - **Live Case Triage Modal**: In-depth breakdown of transaction metrics (velocity z-scores, price deviation ratio, graph centrality, ML anomaly score).
  - **Audit Log Verifier**: Interactive SHA-256 chain integrity checker to confirm zero ledger tampering.
  - **Transaction Simulator**: On-demand simulation tool for testing fraud detection scenarios (e.g. Bot Farm gold dumping, Mule transfers, Market price manipulation).

---

## 🏗️ System Architecture

```mermaid
graph TD
    A[Game Client / Trade Event] -->|REST API| B[Django REST Backend]
    B --> C[Immutability & HMAC Validator]
    C --> D[Multi-Layered Fraud Risk Engine]
    
    subgraph Fraud Risk Engine
        D1[Velocity Z-Score Calculator]
        D2[Market Price Outlier Detector]
        D3[NetworkX Graph Centrality Analyzer]
        D4[Isolation Forest Anomaly Detector]
    end
    
    D --> D1 & D2 & D3 & D4
    D -->|Calculate Composite Risk Score| E{Risk Threshold Check}
    
    E -->|Risk Score < 0.65| F[Execute & Finalize Transaction]
    E -->|Risk Score >= 0.65| G[Quarantine in Escrow]
    
    F --> H[(Database & Audit Ledger)]
    G --> H
    
    H -->|Cryptographic SHA-256 Chain| I[Security Audit Log]
    
    J[Fraud Ops Admin Dashboard] -->|WebSockets / REST| B
    J -->|Review & Action| G
```

---

## 📂 Project Directory Structure

```text
In-Game Economy Fraud & Mule Account Detection Engine/
├── backend/
│   ├── config/             # Django project configuration & settings
│   ├── core/
│   │   ├── models.py       # Account, TransactionEvent, EscrowQuarantine, SecurityAuditLog
│   │   ├── risk_engine.py  # Hybrid Fraud Risk Engine (Z-Score, NetworkX, IsolationForest)
│   │   ├── views.py        # REST API endpoints & simulation logic
│   │   ├── serializers.py  # DRF Data Serializers
│   │   ├── security.py     # HMAC verification & Cryptographic hashing utilities
│   │   ├── tasks.py        # Background jobs & async processing
│   │   └── urls.py         # Core API routes
│   ├── db.sqlite3          # SQLite database (Development)
│   ├── manage.py           # Django CLI management script
│   └── requirements.txt    # Python dependencies
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── FraudDashboard.jsx   # Overview metrics, alerts, and account flags
│   │   │   ├── MuleGraphView.jsx    # Interactive Network Topology Visualizer
│   │   │   ├── CaseTriageModal.jsx  # Detailed case review & Escrow release/slash
│   │   │   ├── AuditLogViewer.jsx   # Cryptographic Audit Ledger & Chain Verifier
│   │   │   └── SimulationPanel.jsx  # Live transaction generator & scenario testing
│   │   ├── App.jsx                  # Main layout & navigation container
│   │   ├── index.css                # Tailwind CSS design system & custom styles
│   │   └── main.jsx                 # React entry point
│   ├── index.html                   # HTML template
│   ├── package.json                 # Node.js dependencies & scripts
│   ├── vite.config.js               # Vite bundler configuration
│   └── tailwind.config.js           # Tailwind styling configuration
└── README.md                        # Documentation
```

---

## 🚀 Getting Started

### Prerequisites

- **Python**: `v3.10` or higher
- **Node.js**: `v18.0` or higher (with `npm`)

---

### 🐍 Backend Setup (Django REST Framework)

1. Navigate to the `backend` directory:
   ```bash
   cd backend
   ```

2. Create and activate a Python virtual environment:
   - **Windows**:
     ```powershell
     python -m venv venv
     .\venv\Scripts\activate
     ```
   - **Linux / macOS**:
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

3. Install required Python packages:
   ```bash
   pip install -r requirements.txt
   ```

4. Apply database migrations:
   ```bash
   python manage.py migrate
   ```

5. Start the Django development server:
   ```bash
   python manage.py runserver
   ```
   The backend API will be available at `http://127.0.0.1:8000/`.

---

### ⚛️ Frontend Setup (React + Vite + Tailwind CSS)

1. Navigate to the `frontend` directory:
   ```bash
   cd frontend
   ```

2. Install Node dependencies:
   ```bash
   npm install
   ```

3. Launch the Vite development server:
   ```bash
   npm run dev
   ```
   The frontend dashboard will be available at `http://localhost:5173/`.

---

## 🛰️ REST API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/transactions/ingest/` | Ingest trade payload, verify HMAC & compute real-time risk score |
| `GET` | `/api/dashboard/metrics/` | Fetch summary risk KPIs, quarantined counts, and system metrics |
| `GET` | `/api/dashboard/graph/` | Retrieve NetworkX directed topology (nodes, edges, centrality) |
| `GET` | `/api/dashboard/cases/` | List active Escrow Quarantine cases pending investigator triage |
| `POST` | `/api/dashboard/cases/<id>/action/` | Perform triage action (`APPROVE_RELEASE` or `CONFIRM_SLASH`) |
| `GET` | `/api/dashboard/audit-logs/` | Retrieve zero-trust SHA-256 cryptographic audit ledger |
| `GET` | `/api/dashboard/audit-logs/verify_chain/` | Verify end-to-end cryptographic hash chain integrity |
| `POST` | `/api/simulate/` | Generate live synthetic trade traffic (Normal player / Bot / Mule) |

---

## 🔒 Security & Compliance

- **Immutable Audit Trail**: Every high-impact event (quarantine action, account status change, high-risk detection) writes a block to `SecurityAuditLog`.
- **HMAC Signatures**: Prevents request spoofing on high-value trade payloads.
- **Write-Once Models**: Enforced via Django model `save()` hooks to guarantee that completed transactions cannot be retroactively altered in the database.

---

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.
