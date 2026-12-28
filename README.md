# RetailIQ AI

**AI-powered retail intelligence and automated reporting for small and medium supermarkets.**

RetailIQ brings together sales analytics, inventory monitoring and AI-assisted business recommendations in one dashboard. It extracts data from an Oracle demonstration database, validates the resulting snapshots, and delivers daily reports through an automated email workflow.

**Status:** Working local proof of concept · Synthetic data · Single-store demonstration

[Overview](#overview) · [Architecture](#system-architecture) · [Demo results](#demo-results) · [Quick start](#quick-start) · [API](#api-reference) · [Automation](#automation) · [Limitations](#limitations-and-roadmap)

## Overview

### The problem

Supermarkets that depend on manually reviewing billing exports or spreadsheets may struggle to see daily performance, identify stock shortages and share timely reports.

### The solution

RetailIQ demonstrates an end-to-end data pipeline that turns transaction and inventory records into store-level KPIs, evidence-linked AI recommendations and automated notifications. The goal is to reduce repetitive reporting work; no real-store time savings or revenue improvement have been measured.

## Key features

| Feature | What it does |
| --- | --- |
| Sales analytics | Net sales, bill count, units sold, average bill, estimated gross profit, margin and sales trends |
| Inventory intelligence | Tracks current stock against reorder levels and identifies low-stock and out-of-stock products |
| Interactive dashboard | Streamlit dashboard with date and category filters, sales, inventory, payment methods and AI insights |
| Automated ETL | Read-only Oracle JDBC extraction, data validation, snapshot publication and previous-snapshot backups |
| AI business advisor | Three sequential CrewAI agents using Gemini, structured recommendations and evidence references |
| Reporting API | FastAPI endpoints for deterministic reports, cached AI insights and delivery tracking |
| Smart email workflow | n8n selects a stock-alert or normal daily report; SQLite-based claim/confirmation reduces repeat sends |
| Scheduled refresh | Windows Task Scheduler can refresh Oracle snapshots and AI reports before email dispatch |

## Dashboard & System Preview

### Store Overview
![Store Overview](screenshots/dashboard-overview.png)

### Sales Analytics
![Sales Analytics](screenshots/sales-analytics.png)

### Inventory Monitoring
![Inventory Monitoring](screenshots/inventory.png)

### AI-Powered Business Recommendations
![AI Insights](screenshots/ai-insights.png)

### n8n Workflow Automation
![n8n Workflow](screenshots/n8n-workflow.png)


## System architecture

```mermaid
flowchart TD
    ORA["Oracle database"] --> JDBC["Java JDBC extraction"]
    SCHED["Windows Task Scheduler"] --> JDBC
    JDBC --> ETL["Python ETL and validation"]
    ETL --> CSV["Validated CSV snapshots"]
    ETL --> BACKUP["Previous snapshot backups"]
    CSV --> ANALYTICS["Python / Pandas analytics"]
    ANALYTICS --> DASH["Streamlit dashboard"]
    ANALYTICS --> API["FastAPI reporting service"]
    API --> EVIDENCE["Aggregated evidence"]
    EVIDENCE --> SALES["CrewAI: Sales analyst"]
    EVIDENCE --> INV["CrewAI: Inventory analyst"]
    SALES --> ADVISOR["CrewAI: Business advisor"]
    INV --> ADVISOR
    ADVISOR --> CACHE["Validated AI report cache"]
    CACHE --> DASH
    CACHE --> API
    TIMER["n8n schedule / manual trigger"] --> N8N["n8n workflow"]
    API --> N8N
    N8N --> GATE{"Fresh data and AI ready?"}
    GATE -->|No| STOP["Skip dispatch"]
    GATE -->|Yes| CLAIM["Claim delivery via API"]
    CLAIM <--> LEDGER[("SQLite delivery ledger")]
    CLAIM --> SEND{"Should send?"}
    SEND -->|No| STOP
    SEND -->|Yes| STOCK{"Stock shortage?"}
    STOCK -->|Yes| ALERT["Stock-alert email"]
    STOCK -->|No| NORMAL["Daily report email"]
    ALERT --> CONFIRM["Confirm delivery via API"]
    NORMAL --> CONFIRM
    CONFIRM --> LEDGER
```

The ETL script publishes a validated snapshot and runs the AI-report refresh when appropriate. The dashboard and reporting API read the snapshots, not a live transaction stream. Gemini receives aggregated evidence rather than raw transaction lines. The email workflow consumes the combined report without generating a new AI response on every request.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Database and extraction | Oracle SQL, PL/SQL, Java, JDBC |
| Transformation and analytics | Python 3.11, Pandas |
| Dashboard | Streamlit |
| Backend and validation | FastAPI, Uvicorn, Pydantic |
| Generative AI | CrewAI, Google Gemini |
| Automation | n8n, Docker Desktop, SMTP |
| Delivery state | SQLite |
| Scheduling | PowerShell, Windows Task Scheduler |
| Version control | Git and GitHub |

## Demo results

All records, suppliers and transactions are **synthetic**, not actual supermarket data.

The original dataset covers 29 September–27 December 2026. A controlled SQL demonstration adds the next day and simulates replenishment of inventory.

| Metric | Original snapshot | Updated demo snapshot |
| --- | ---: | ---: |
| Sales lines | 10,000 | 10,140 |
| Unique bills | 2,414 | 2,448 |
| Units sold | 15,157 | 15,376 |
| Net sales | ₹17,34,428.55 | ₹17,62,617.30 |
| Estimated gross profit | ₹3,66,257.55 | ₹3,73,081.30 |
| Average bill | ₹718.49 | ₹720.02 |
| Products | 200 | 200 |
| Fictional suppliers | 20 | 20 |
| Low-stock products | 16 | 0 |
| Out-of-stock products | 4 | 0 |

The update intentionally copies 140 sales lines from the previous synthetic day under new IDs and models stock receipts; it is not a forecast or a measured business outcome. The repository's raw CSV files contain the original dataset; the updated values were observed in a locally refreshed Oracle snapshot.

### Data model

| Dataset | Grain | Key |
| --- | --- | --- |
| `suppliers.csv` | One fictional supplier | `supplier_id` |
| `products.csv` | One SKU | `product_id` |
| `sales.csv` | One bill line item | `sale_id`; `bill_id` groups lines |
| `inventory.csv` | One period-end snapshot per SKU | `inventory_id` |

- Net sales = sum of quantity × unit price − discounts.
- Estimated gross profit = net sales − cost of units sold using catalog cost.
- Current stock = opening stock + receipts − sold units.
- Low stock: positive stock at or below reorder level. Out of stock: zero units.
- Stock KPIs describe the latest inventory snapshot, not the selected sales period. Category filters restrict both sales and inventory; bill metrics use the selected sales lines.

## Quick start

### 1. Run the dashboard with the included demo data

The public repository includes fictional CSVs. Oracle, Gemini and n8n are not required for this basic dashboard demonstration.

Use Python 3.11 and run from the repository root in PowerShell:

```powershell
git clone https://github.com/balakarthick005-blip/RetailIQ-AI.git
cd RetailIQ-AI
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r dashboard/requirements.txt
.\.venv\Scripts\python.exe scripts/validate_data.py
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py --server.address 127.0.0.1
```

Open [http://127.0.0.1:8501](http://127.0.0.1:8501) and select the original demo CSV source if necessary. The historical demo data can correctly show as stale; an existing Oracle snapshot and generated AI report are not included in the repository.

### 2. Enable the API and optional AI features

Install component dependencies into the same virtual environment. Dependencies use version ranges rather than a fully locked environment; verify compatibility with `pip check`.

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt -r ai_agents/requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m uvicorn backend.api:app --host 127.0.0.1 --port 8001
```

Open [API documentation](http://127.0.0.1:8001/docs) or [the synthetic-data report](http://127.0.0.1:8001/report?source=raw).

In a second terminal, preview the evidence without using a model or API key:

```powershell
.\.venv\Scripts\python.exe -m ai_agents.run_crew --source raw --preview
```

For optional Gemini-powered recommendations, create a local `.env` in the project root with your own valid model ID and credentials:

```dotenv
RETAILIQ_MODEL=gemini/<available-model-id>
GEMINI_API_KEY=<your-own-key>
```

```powershell
.\.venv\Scripts\python.exe -m ai_agents.run_crew --source raw
```

The CLI can generate a historical demo recommendation, but freshness checks still block stale reports from automated email dispatch. Model calls may incur charges. Existing reports are reused when the evidence matches; `--force` explicitly regenerates them.

### 3. Configure the optional Oracle pipeline

The original demonstration uses Oracle 10g on Windows with its bundled JDK and JDBC driver. This is a legacy compatibility demonstration, not a recommended database version for production.

- Use a dedicated disposable demo schema named `RETAILIQ`, never a real store schema.
- The exporter currently expects `127.0.0.1:1521:orcl` and Oracle Home at `C:\oracle\product\10.2.0\db_1`. Adjust the local code for other compatible environments.
- In SQL*Plus connected to the demo schema, run `database/create_tables.sql` once. Oracle DDL commits automatically.
- Generate the import script with `.\.venv\Scripts\python.exe etl/generate_load_sql.py`.
- In SQL*Plus, execute the generated `database/load_data.sql` using its absolute path, then execute `database/verify_data.sql`. Reimporting the same dataset uses MERGE; different datasets with overlapping IDs can overwrite existing records.
- Start the API before a full refresh. Run the following reviewed project scripts from the root:

```powershell
.\scripts\refresh_retailiq.ps1 -ExportOnly
.\scripts\refresh_retailiq.ps1
```

The first command extracts and validates CSVs without generating an AI report. The second also refreshes the AI report and verifies the combined reporting API; stale data prevents a successful AI refresh. Neither sends an email. Select Oracle snapshot in the dashboard after a successful extraction.

For the existing Windows setup, `scripts/start_retailiq.ps1` starts the local API and dashboard and attempts to reuse the existing n8n Docker container named `n8n`. It does not provision Oracle, create a new n8n instance or publish a workflow.

## API reference

Base URL: `http://127.0.0.1:8001`

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | Service health |
| GET | `/report?source=raw` | Report from bundled demo CSVs |
| GET | `/report` | Report from processed Oracle snapshot (default) |
| GET | `/report-with-ai?source=raw` | Combined demo report and matching cached AI recommendations |
| GET | `/report-with-ai` | Combined report from processed snapshot |
| POST | `/delivery/claim` | Reserve a delivery for current report and recipient scope |
| POST | `/delivery/complete` | Mark the reserved delivery as sent after successful email-node execution |

The `/report` endpoint also accepts `report_date=YYYY-MM-DD`. The default is the latest available sales date, not necessarily today. A successful health response does not mean the dataset or AI cache is ready. API endpoints are unauthenticated and for a trusted local demonstration only.

## AI decision support

The agent pipeline separates calculation from interpretation:

1. **Retail Sales Analyst:** interprets verified daily sales and compares complete weekly periods.
2. **Inventory Analyst:** prioritizes stockouts and low-stock items.
3. **Retail Business Advisor:** combines both findings into prioritized, evidence-linked recommendations.

Python computes the KPIs; the model interprets those values. Pydantic checks the report structure and evidence references, but that does not independently prove every model statement is correct. Recommendations require human review. The system does not automatically place purchase orders or predict future demand.

## Automation

### n8n email workflow

The private live workflow was configured locally; credential-bearing exports are intentionally excluded from the public repo. The following describes how to recreate it without sharing credentials.

1. Manual Trigger or Schedule Trigger → HTTP GET `/report-with-ai`.
2. **Report Ready?** Boolean expression `{{ $json.ai_status === 'ready' && $json.data_stale === false }}` is true.
3. **Claim Delivery:** POST `/delivery/claim` with the report and a stable recipient scope.
4. **Should Send?** Boolean `{{ $json.should_send }}` is true.
5. **Stock Shortage?** Boolean `{{ $json.has_stock_alerts }}` selects one of two SMTP email nodes.
6. Each email node uses the report subject and message.
7. Both successful email outputs connect to **Confirm Delivery**, POST `/delivery/complete`.

For the claim body, use n8n's JSON body mode and the expression:

```javascript
{{ { report: $json, recipient_scope: "demo-owner" } }}
```

For confirmation, using the exact node name shown above:

```javascript
{{ { delivery_key: $("Claim Delivery").first().json.delivery_key,
     claim_token: $("Claim Delivery").first().json.claim_token } }}
```

Use your own SMTP credentials and test recipient on both branches. Leave the false outputs of Report Ready? and Should Send? unconnected. Do not confirm delivery on an email error. For local Docker Desktop, the demonstrated API URL is `http://host.docker.internal:8001`; the backend must be reachable from the container. If binding the API to `0.0.0.0` for this purpose, restrict network access with the host firewall and never expose the demo API publicly.

### Daily scheduling

On the existing Windows environment:

| Suggested time (IST) | Task |
| --- | --- |
| 07:30 | Refresh Oracle snapshot, validate, refresh matching AI report |
| 08:00 | Trigger n8n delivery workflow after readiness checks |

To allow unattended Oracle refresh under the same Windows user, run the reviewed credential-saving script and use the saved credential switch:

```powershell
.\scripts\save_oracle_credential.ps1
.\scripts\refresh_retailiq.ps1 -UseSavedCredential
```

Schedule the second command in Windows Task Scheduler using the project root as the working directory. The Oracle credential is stored outside the repository using Windows user/machine-bound encryption. Verify the return code, service availability, time zone and recipient before enabling scheduled emails. These are independent schedules rather than a success-dependent orchestrator.

## Repository structure

```text
RetailIQ-AI/
├── ai_agents/        Evidence, CrewAI agents, output schemas, cache
├── backend/          FastAPI service and SQLite delivery logic
├── dashboard/        Streamlit dashboard and KPI calculations
├── data/raw/         Public synthetic CSV datasets
├── database/         Oracle schema, SQL scripts and Java exporter
├── etl/              SQL import generation and Oracle refresh
├── notebooks/        Exploratory data analysis
├── scripts/          Data generation, validation, refresh and startup
├── tests/            Reserved for automated tests
├── workflows/        Reserved for sanitized n8n workflow templates
└── README.md
```

Runtime exports, AI reports, credentials and delivery state are maintained locally and are not required for the basic CSV demo.

## Validation and demonstrated scenarios

| Scenario | Observed outcome in the local demo |
| --- | --- |
| Oracle JDBC extraction | Original 10,000 sales lines extracted |
| Invalid Oracle credential | Refresh failed and retained the previous snapshot |
| Data validation and backup | New snapshot validated before publication |
| AI evidence changed | Old recommendation became unavailable until refreshed |
| Matching AI cache | Reused existing evidence-matched report |
| Stock shortage branch | Alert email accepted by SMTP and confirmation completed |
| No-shortage branch | Normal report accepted by SMTP and confirmation completed |
| Repeated report | Delivery claim suppressed a repeated send |
| Scheduled refresh manual test | Windows Task Scheduler returned result 0 |

These are development/demo observations, not a claim of automated test coverage or production reliability. A future unattended scheduled email and sustained real-store operation have not yet been verified.

## Limitations and roadmap

- **Data:** snapshot-based, not real-time; current catalog cost rather than historical purchase cost; no GST, returns, wastage, dated supplier receipts or customer identity in the demo.
- **AI:** evidence-linked suggestions are not forecasts, guaranteed factual conclusions or exact replenishment plans.
- **Delivery:** persistent claim/confirmation reduces duplicates but is not exactly-once. SMTP acceptance followed by failed confirmation can lead to a retry and duplicate mail. SMTP acceptance does not guarantee inbox delivery.
- **Scheduling:** independent refresh and email schedules require monitoring. A previously fresh snapshot may remain eligible after a refresh failure. Concurrent reads may briefly fail during the snapshot directory swap; crash recovery may require manual restoration.
- **Security:** legacy Oracle/JDK and unauthenticated local endpoints are not production-ready. Never publish keys, passwords, private data, cached reports, delivery tokens or credential-bearing workflow exports.

Next milestones: integrate an actual retailer-approved billing export or API, migrate to a supported database, add authentication and TLS, implement stronger orchestration and monitoring, add automated regression tests, and validate a supervised pilot before commercial deployment.

## Author

**Karthick B** — Data Analytics, Python, Data Science & AI Automation

- [GitHub](https://github.com/balakarthick005-blip)
- [Portfolio](https://karthick-portfolio-brown.vercel.app/)

