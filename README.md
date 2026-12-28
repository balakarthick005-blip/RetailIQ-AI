# RetailIQ — Day 1: synthetic retail data
A learning prototype for Indian supermarket analytics and automation. All records and distributors are fictional.

## Run locally
Requires Python 3.9+ (no dependencies for Day 1).

```bash
python scripts/generate_data.py
python scripts/validate_data.py
```

Default seed: 42. Default date window: 2026-09-29 to 2026-12-27 inclusive.
Use `python scripts/generate_data.py --seed 42 --end-date 2026-12-27` for explicit reproducibility. Scripts replace the four generated raw CSVs; do not run against a folder containing real retailer data.

## Data dictionary
- suppliers.csv: 20 fictional suppliers (supplier_id PK, supplier_name, city).
- products.csv: 200 SKUs (product_id PK, product_name, category, pack_size, supplier_id FK, cost_price, selling_price, reorder_level).
- sales.csv: 10,000 individual bill line items, not 10,000 separate bills (sale_id PK, bill_id groups line items, sale_date, sale_time, product_id FK, quantity, unit_price, discount_amount, total_amount, payment_method). Same timestamp and payment method for every bill. Total_amount = quantity × unit_price − discount_amount.
- inventory.csv: 200 end-of-period product snapshots (inventory_id PK, product_id FK, snapshot_date, opening_stock, stock_received, stock_sold, current_stock, reorder_level). All stock quantities refer to SKU units, not kilograms or litres. Current stock = opening stock + receipts − sold quantity. Low stock: 0 < current stock <= reorder level; out of stock: current stock = 0.

Prices use INR and monetary fields are two-decimal strings; use DECIMAL/NUMERIC in SQL. Prices and shopping patterns are illustrative and not market-verified. Sales include weekend/evening weighting and occasional discounts, but there is no GST breakdown, dated receiving history, returns, wastage, customer identity, real customer data, or validated forecasting scenario. Receipts are period totals; intra-period stock availability cannot be inferred.

## Next phase
Create PostgreSQL schema and load CSVs through an ETL pipeline. Empty directories for future phases are placeholders.

# RetailIQ Day 2 — Oracle 10g ETL

1. Connect to the RETAILIQ schema in SQL*Plus. Create the tables only once by running @ followed by the quoted absolute path to database/create_tables.sql, or run the statements manually. Do not do both. Oracle DDL commits automatically, so if one statement fails, inspect the already-created tables before retrying.
2. In the VS Code terminal from the RetailIQ folder: python etl/generate_load_sql.py
3. In SQL*Plus connected as RETAILIQ, run @ followed by the quoted absolute path to database/load_data.sql. Passwords are not included in any script. The generated script uses MERGE keyed by the primary ID, commits only at the end, and exits SQL*Plus with rollback on an SQL error. Reconnect if it exits.
4. Run @ followed by the quoted absolute path to database/verify_data.sql.

Expected data: 20 suppliers, 200 products, 10,000 sales lines, 200 inventory rows, INR 1,734,428.55 total revenue, 2,414 bills, 15,157 sold units, 16 low-stock and 4 out-of-stock products, 0 mismatched_stock.

No third-party Python libraries needed. This is a local single-demo-batch ETL bridge, not a modern live database connector. Reimporting the same dataset is idempotent; do not use different independently generated datasets with overlapping IDs, as MERGE updates the old records. Do not use a production schema. Dates use Oracle DATE literals; sales times are stored as HH:MM:SS text. Oracle 10g is obsolete; use a supported database version for later production integrations.

Python validation and SQL generation were tested; live Oracle execution requires your local server.

# RetailIQ Day 3 dashboard

From the RetailIQ folder:
python -m pip install -r dashboard/requirements.txt
python -m streamlit run dashboard/app.py

Demo CSVs are the default. To show your Oracle data, use the graphical SQL*Plus application already working on your machine. Connect to RETAILIQ and run @ followed by the quoted absolute path to database/export_dashboard.sql. At the prompt enter the full existing data\processed directory without quotes. The exporter replaces the three dashboard CSVs there. Check the CSVs have correct headers, 200/10000/200 rows, and no Oracle errors. In the dashboard select Oracle export and use Refresh data. This manual export is not a live connection.

Inventory is a single snapshot and does not change with the sales date filter. Category filters apply to both. Gross profit uses catalog cost; no taxes or returns are modeled. Dashboard metrics reflect filtered line items, not full bills when a product category filter is active.

The Python analytics were tested with Day 1 data; live Streamlit rendering and Oracle export require your laptop.

# Day 4 — Local RetailIQ API and n8n workflow

In the RetailIQ root:
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.api:app --host 0.0.0.0 --port 8000

The API is unauthenticated and only for synthetic local-demo data. Binding to 0.0.0.0 enables Docker Desktop access; keep it on a trusted network, do not publish the port on the internet, and stop the process after the demo. Real retail data needs authentication and proper network restrictions.
Open http://localhost:8000/docs and test GET /report (default source=processed, the manual Oracle CSV export). Or test http://localhost:8000/report?source=raw for synthetic raw CSVs. Reports default to the latest available sales date, NOT necessarily today. Check data_stale and inventory_snapshot_date; the API never refreshes Oracle itself. The processed source is refreshed only when you export manually, as in Day 3.

Start n8n using Docker Desktop or reuse an existing instance. Import workflows/retailiq_report.json via the n8n editor menu (Import from file). It has three nodes: Manual Trigger -> Get Retail Report -> Stock Shortage? Output of the IF node branches on has_stock_alerts. For Docker Desktop HTTP request URL uses host.docker.internal; for native n8n use localhost:8000. If the current n8n version imports the IF node differently, configure a Boolean condition with expression {{$json.has_stock_alerts}} and operation is true.
Execute manually. Inspect the true output (20 shortage items in a stock_alerts array), subject and message. No email is sent by this starter workflow. To deliver emails, connect a Send Email node on each output, set SMTP credentials locally, recipient to your own test address, subject = {{$json.subject}} and text = {{$json.message}}. Test only once before enabling a schedule. Do not share passwords.
After successful manual tests, add Schedule Trigger, set daily time 08:00 Asia/Kolkata, connect it to Get Retail Report, save/publish or activate, depending on n8n version. Unpublish/deactivate when no longer testing. Keep the API running; repeated scheduled alerts require deduplication for production. The dataset is a static demo so a stale warning will eventually appear.

FastAPI endpoints tested locally on the Day 1 dataset and a simulated processed copy; n8n JSON structure checked, not executed in an actual n8n instance.

# Day 5: CrewAI intelligent retail agents
Copy these files into your existing RetailIQ project. The Day 3 dashboard and Day 4 API are prerequisites.
Use Python 3.11 or 3.12 for a separate virtual environment if your installed CrewAI dependencies conflict.

1. Keep FastAPI running in one terminal:
   python -m uvicorn backend.api:app --host 0.0.0.0 --port 8001
2. Install dependencies in a second terminal from RetailIQ:
   python -m pip install -r ai_agents/requirements.txt
3. Run without an LLM first:
   python -m ai_agents.run_crew --preview
   The default source is processed (Oracle CSV export). For demo raw CSVs: add --source raw.
4. In the project-root .env file, add RETAILIQ_MODEL=gemini/<model id you can access> and GEMINI_API_KEY=<your key>. See ai_agents/.env.example. Do not commit this file, expose the key, or paste it into chat. Use the model from your earlier CrewAI training if still available.
5. Run:
   python -m ai_agents.run_crew
   The script will call three agents, validate the final report structure and evidence IDs, then save a JSON report in reports/.
   
The LLM provider receives the synthetic aggregated KPI packet and product-level shortage facts, not individual customer identities or raw transaction lines. Do not use real retailer data without appropriate consent and privacy safeguards. The source is still a manual Oracle CSV export. The report labels the date and includes stale-data warnings. Two full seven-day windows are compared only when all dates have records. Missing days are not treated as zero. No exact purchase quantities are calculated. Pydantic validates structure and evidence IDs, not whether every model claim is correct; human review remains necessary. No email or ordering is triggered by this script. The model can cost money or consume your provider quota.
   
Test status: the evidence builder and report schema were tested against simulated Oracle exports via the existing FastAPI app. CrewAI and provider calls require the user's installed packages and valid API key; they were not executed here.


# Day 6: Integration
Back up backend/api.py, dashboard/app.py and ai_agents/run_crew.py, then merge this add-on into the existing RetailIQ folder. It replaces those three files and adds report_cache.py and delivery.py. No extra dependencies beyond prior days. Keep the .env and reports/ from Day 5. Add .retailiq_state/ and reports/ to .gitignore if these data should not be committed.

1. Stop and restart FastAPI from the project root:
   python -m uvicorn backend.api:app --host 0.0.0.0 --port 8001
2. Run python -m ai_agents.run_crew. If your Day 5 evidence matches, it reuses the saved report without Gemini calls. --force deliberately regenerates; use only if desired. For raw CSV source add --source raw.
3. Restart Streamlit:
   python -m streamlit run dashboard/app.py
   Select Oracle export, then AI insights. The insights are for the latest full store, not active filters.
4. Test http://localhost:8001/report-with-ai. ai_status=ready means a matching cached report exists. The message now includes AI recommendations. If missing or mismatched, the deterministic report still works and explains why AI is unavailable.

n8n: before editing, leave scheduling unpublished; export a backup JSON from your existing workflow. Change ONLY the existing Get Retail Report node URL to http://host.docker.internal:8001/report-with-ai (GET). The true email node already uses $json.message, so AI text appears automatically. For the normal report use $json.message too, or append $json.ai_message to its existing text. Test once manually on your own address before adding deduplication.

Optional persistent duplicate prevention:
- Insert HTTP Request named Claim Delivery between Get Retail Report and Stock Shortage?. Set method POST, URL http://host.docker.internal:8001/delivery/claim. Send Body ON, JSON content type, Specify Body Using JSON, expression: {{ { report: $json, recipient_scope: "demo-owner" } }}. Use the same fixed recipient_scope for the same recipient/store; choose a different test scope only for a deliberate repeat test. The response carries the original report plus should_send, delivery_key and claim_token. Stale datasets are blocked.
- Insert IF named Should Send? after Claim Delivery, before Stock Shortage?. Boolean {{$json.should_send}} is true. Connect true -> original Stock Shortage?; false can end.
- After both Send Email nodes, connect a single HTTP Request named Confirm Delivery (only success output, do not continue on email error). POST http://host.docker.internal:8001/delivery/complete with JSON expression {{ { delivery_key: $("Claim Delivery").first().json.delivery_key, claim_token: $("Claim Delivery").first().json.claim_token } }}. It marks the report sent persistently.
- Execute once to your own address. Repeat with same scope/evidence: Should Send? should be false. A failed send leaves a pending reservation for 15 minutes; the next attempt can retry after that. A crash after SMTP acceptance but before confirmation can still duplicate mail; this is not exactly-once delivery. Do not publish before manual verification. API is unauthenticated local demo only; do not expose it or real data publicly.
- The ledger stores keys, tokens and timestamps in .retailiq_state/delivery.sqlite3. Keep this file to preserve duplicate protection. Restarting the service does not clear it.
- Day 6 does NOT automate the legacy Oracle export or automatic paid CrewAI calls. Run the export and the CLI when underlying data changes. Freshness warnings remain, and emails with stale data are suppressed by the optional delivery gate.

Test status: API cache matching, fallback, duplicate claim, completion, ledger persistence and changed data were tested with synthetic fixtures. Live n8n email delivery and Streamlit rendering must be tested on the user's laptop.


# Day 7: Oracle JDBC refresh
Merge only the new files into your existing RetailIQ project. No existing files are replaced and no new Python dependencies are required. Keep your current .env, reports, n8n and delivery database.

## Step 1 — Test extraction
Keep n8n unpublished. Avoid refreshing the dashboard or executing n8n while the files are being published. From the RetailIQ root in PowerShell:
```powershell
.\scripts\refresh_retailiq.ps1 -ExportOnly
```
Enter RETAILIQ's Oracle password into the credential dialog (not the Gemini key). Expected on your current dataset: products.csv 200, sales.csv 10000, inventory.csv 200; net revenue 1,734,428.55. Existing CSVs are replaced only after the new export passes the existing analytics validation and date-regression checks. The exporter uses one read-only transaction. Previous directories are retained under .retailiq_state/export_backups; remove old backups only when no recovery is needed. The directory swap has a short possible read gap; don't concurrently refresh n8n or dashboard while publishing. Failed validation leaves the prior processed directory unchanged. A hard crash between renames may require restoring the latest backup by hand; verify no running refresh process before removing an abandoned refresh.lock.

## Step 2 — AI refresh
FastAPI must be running on port 8001. Run:
```powershell
.\scripts\refresh_retailiq.ps1
```
This exports and validates again, runs CrewAI only when its evidence cache does not match, and checks the combined API. It refuses AI refresh for stale data. This does not create new sales, change Oracle data, or send an email. The exported dataset reflects whatever is currently in Oracle. Historical 2026-12-27 data will eventually be stale by policy. The existing evidence limitation label says manual export; treat that as a conservative legacy label describing the snapshot-based—not live—data source.

## Step 3 — Optional credential storage for later scheduling
Only if you want unattended refresh on this Windows account:
```powershell
.\scripts\save_oracle_credential.ps1
.\scripts\refresh_retailiq.ps1 -UseSavedCredential
```
The credential is protected with Windows user/machine-bound encryption via Export-Clixml, under LOCALAPPDATA, outside the repository. A process running as your user can access it; this is a local demo setup, not a production secrets vault. The Task Scheduler job must run as the same Windows user. Do not share the credential file. Delete it if no longer required.

Before enabling scheduled emails, verify fresh AI report, no duplicate and correct recipient. The current refresh does not trigger email or change n8n. Set up scheduling after manual validation; avoid overlapping reads and export jobs. Keep the old Oracle/JDK local and do not expose the API or Oracle to the internet. Add .retailiq_state/, reports/, *.class, and any private store CSVs to .gitignore; never commit .env or credentials.


# RetailIQ — Retail analytics and AI automation

A local proof-of-concept for small/medium supermarket owners who need daily sales visibility, stock alerts and actionable reports without manually combining billing spreadsheets.

## What it does

- Extracts sales, product and inventory data from a legacy Oracle 10g demo database using the installed JDBC driver.
- Validates and backs up CSV snapshots before publishing them.
- Computes sales, bills, units, average bill, estimated gross profit, category and product performance, payment usage and inventory exceptions using Python/Pandas.
- Presents filters, charts, inventory and evidence-based recommendations in Streamlit.
- Uses three sequential CrewAI agents (sales analyst, inventory analyst, business advisor) with a Gemini model for structured recommendations; reuses a cached report only when evidence matches.
- Provides FastAPI endpoints for reporting and local delivery tracking.
- Uses n8n to branch between stock-alert and normal-report emails; blocks stale or AI-unready data and ordinarily suppresses duplicate deliveries.
- Supports Windows Task Scheduler for local unattended refresh.

## Architecture

```mermaid
flowchart LR
  O[Oracle 10g] --> E[JDBC + Python ETL]
  T[Windows scheduler] --> E
  E --> C[Validated CSV snapshots]
  C --> A[Python analytics]
  A --> D[Streamlit dashboard]
  A --> F[FastAPI]
  F --> G[CrewAI + Gemini]
  G --> R[Validated AI cache]
  R --> F
  F --> D
  F --> N[n8n workflow]
  N --> L[SQLite claim/complete]
  N --> M[SMTP reports]
```

## Technologies

Python 3.11, Pandas, Oracle SQL/PLSQL, JDBC (legacy local driver), Streamlit, FastAPI, CrewAI, Gemini, n8n, Docker Desktop, SQLite, PowerShell and Windows Task Scheduler.

## Demo dataset and validated scenarios

The original synthetic snapshot contains 200 SKUs, 20 fictional suppliers, 10,000 sales lines across 2,414 bills and 200 inventory snapshots. Reported net sales for the original 90-day window: INR 1,734,428.55; catalog-cost gross profit estimate INR 366,257.55; 16 low-stock and 4 out-of-stock products. A controlled 28-Dec-2026 demo update adds 140 lines and 34 bills, with simulated receipts bringing all 200 SKUs above reorder threshold. This intentionally repeats the preceding synthetic day's transaction pattern under new IDs; it is not a forecast or real store result.

Local tests observed:
- Oracle JDBC authentication and extraction of all 10,000 original lines.
- CSV validation and backup; failed Oracle authentication stopped the pipeline without replacing the prior export.
- AI cache reuse and fresh generation after changed evidence.
- Windows scheduled task manual launch with result 0; morning schedule configured.
- Both n8n email paths and successful delivery confirmation; repeat of the original report skipped.
- AI readiness gate accepted valid data after correcting the expression; stale and missing-AI paths are configured guards, not fully live-tested.

A real future scheduled email and sustained live-store operation are not yet verified.

## Run on the existing Windows setup

Run from the project root with the previously verified Python 3.11 .venv. Dependencies for a new environment are documented in dashboard/requirements.txt, backend/requirements.txt and ai_agents/requirements.txt; use a separate virtual environment and verify with pip check. Provider model availability and versions can change. Configure the root .env locally with RETAILIQ_MODEL and GEMINI_API_KEY. Never commit it.

The JDBC refresh expects Oracle at 127.0.0.1:1521:orcl, username RETAILIQ and the legacy Java/JDBC files under C:\oracle\product\10.2.0\db_1. Oracle 10g is obsolete; this is a local learning demo. Keep existing Oracle setup and data intact. New installation: see DAY2.md for schema/import, DAY3.md through DAY7.md for incremental setup. Do not rerun schema or demo mutations against a real database.

Start Docker Desktop and existing Oracle services first. Review scripts before unblocking downloaded PowerShell files.

```powershell
.\scripts\start_retailiq.ps1
```

Or start FastAPI and Streamlit separately:
```powershell
python -m uvicorn backend.api:app --host 0.0.0.0 --port 8001
python -m streamlit run dashboard/app.py
```

Dashboard: http://localhost:8501; API docs: http://localhost:8001/docs; existing n8n: http://localhost:5678.

Refresh Oracle + AI (does not send email):
```powershell
.\scripts\refresh_retailiq.ps1
```
For unattended refresh after saving Windows user-bound Oracle credentials separately:
```powershell
.\scripts\refresh_retailiq.ps1 -UseSavedCredential
```
Schedule refresh at 07:30 IST and n8n at 08:00 IST only after verifying recipients, readiness gate, timezone and fresh data. The schedules are independent and require the machine/services to be available; stale data blocks delivery. Do not send the demo report to actual clients without permission.

## Folder structure

```
data/raw/           synthetic source CSVs
data/processed/     validated Oracle snapshots
database/          schema, SQL scripts, JDBC exporter
etl/               load scripts and extraction/validation
dashboard/         Streamlit UI and analytics
backend/           FastAPI and delivery ledger
ai_agents/         evidence, CrewAI, schema and cache
workflows/         n8n workflow exports (sanitized)
scripts/           startup, data generator and refresh
reports/           generated AI reports (local)
.retailiq_state/   delivery ledger, locks and backups (local)
```

## API

GET /health, GET /report, GET /report-with-ai, POST /delivery/claim, POST /delivery/complete. Local demo endpoints have no authentication and must not be exposed on the public internet. Docker accesses the backend through host.docker.internal:8001.

## Limitations and next steps

Snapshot-based reporting (not real-time), catalog cost estimates instead of historical purchase costs, no GST/returns/forecasting, no live supplier availability or lead times. The cached AI JSON may retain the earlier manual-export label; automated extraction is now implemented. Two independent schedules do not guarantee refresh success; monitor the refresh task. Concurrent snapshot reads may briefly fail during directory replacement. SMTP acceptance followed by failed confirmation can still cause repeat delivery on retry; not exactly-once. Data stops at the last available simulated business day, so scheduled delivery eventually becomes stale. Production needs a supported database, authentication, permissions/TLS, monitoring, secrets management, reliable orchestration, real billing integration and retailer validation. No claim of business revenue impact.

## Security before GitHub

Never publish .env, API keys, SMTP credentials, exported Windows credential XML, private store data, cached reports, delivery tokens, database backups, generated class files or virtual environments. Review the final n8n JSON for credential names/IDs, private email addresses and pinned data before publishing. Keep only fictional data explicitly intended for public release. See GITHUB_CHECKLIST.md.
