# Azure Databricks ERP Lakehouse (Medallion Architecture)

🌐 **Idioma / Language:** [🇺🇸 English](README.md) | [🇲🇽 Español](README.es.md)

End-to-end Data Engineering and Business Intelligence project built on **Azure Databricks** using **Unity Catalog**, **Delta Lake**, **PySpark**, **Lakeflow Declarative Pipelines**, and **Databricks SQL**.

The pipeline simulates the daily/monthly extraction of denormalized flat reports (CSV files) from five core ERP domains (**Sales**, **Purchasing**, **Inventory**, **Customers**, and **Suppliers**) and transforms them through a **Medallion Architecture (Bronze → Silver → Gold)** into an idempotent, incremental **Galaxy Schema (Constellation Model)** ready for executive reporting in **Power BI**.

---

## Architecture & Data Flow

```text
[ERP Flat CSVs] ──► [Landing Volume] ──► [Bronze Layer] ──► [Silver Layer] ──► [Gold Layer] ──► [Power BI / BI]
 (Sales, Purchasing,   (Unity Catalog)      (Batch + Auto       (Casting, Dedup,    (Star/Galaxy       (Executive
  Inventory, Masters)                       Loader / Schema     SCD Type 2, Liquid   Schema + MERGE)      Analytics)
                                             Evolution)         Clustering, Security)
```

### Key Technical Decisions
* **Dynamic & Incremental Ingestion (Bronze):**
  * **Parameterized Batch (`01_bronze`):** Uses **Databricks Widgets** (`p_periodo`, `p_modo_escritura`) to ingest monthly flat files as `STRING` with full audit lineage (`_archivo_origen`, `_periodo_carga`, `_fecha_ingesta`).
  * **Streaming Auto Loader (`04_autoloader`):** Implements `spark.readStream.format("cloudFiles")` with `pathGlobFilter`, `trigger(availableNow=True)`, and `schemaEvolutionMode = "addNewColumns"` for automated, incremental file discovery across all five ERP entities.
* **Data Quality, Quarantine & Historical Tracking (Silver):**
  * **Validation & Quarantine (`02_silver`):** Enforces strict data type casting (`DATE`, `DECIMAL`, `INT`), deduplicates records by business keys, and routes invalid rows to `silver_cuarentena`.
  * **Idempotent SCD Type 2 (`05_scd_type2`):** Tracks historical attribute changes across monthly batches (`202610`–`202612`) for `dim_clientes_scd2` and `dim_proveedores_scd2` using **SHA-256 hash comparison (`row_hash`)**, atomic Delta `MERGE INTO`, and `LEFT ANTI JOIN` idempotency guards.
* **Delta Lake Optimization & Fine-Grained Governance (`06_optimization_governance`):**
  * **Liquid Clustering & Maintenance:** Replaces static partitioning with dynamic `CLUSTER BY` (`fecha_venta`, `nombre_producto`), point-in-time recovery via **Time Travel (`RESTORE TABLE`)**, and Serverless-compatible **`VACUUM`** retention management via `TBLPROPERTIES`.
  * **Unity Catalog Security:** Enforces dynamic **Column-Level Masking (`SET MASK`)** on sensitive financial attributes (`credit_limit`) and **Row-Level Security (`SET ROW FILTER`)** based on user group membership (`is_account_group_member()`).
* **Incremental Upserts & Constellation Modeling (Gold):** Executes period-filtered `MERGE INTO` operations to consolidate shared master data into **Conformed Dimensions** with surrogate keys (`sk_...`) linked across three business fact tables.
* * **Lakeflow Declarative Pipelines (`07_lakeflow_dlt`):**
  * **Declarative Medallion Engine (`pyspark.pipelines`):** Re-implements the end-to-end Bronze → Silver → Gold flow on Serverless Compute (`pl_erp_medallion_lakeflow`), replacing manual checkpoints and `MERGE` scripts with declarative Auto Loader (`@dp.table`), built-in data quality expectations (`@dp.expect_or_drop`), native **Auto CDC SCD Type 2** (`dp.create_auto_cdc_flow`), and incremental **Materialized Views** (`@dp.materialized_view`). See the [Lakeflow & Hybrid Workflow Setup Guide](docs/guides/07_lakeflow_and_workflow_guide.md).
  * **Incremental Upserts & Galaxy Schema Modeling (Gold):** Executes period-filtered `MERGE INTO` operations to consolidate shared master data into **Conformed Dimensions** with surrogate keys (`sk_...`) linked across three fact tables.
* **Advanced Analytical KPIs (`08_window_functions`):**
  * **Databricks SQL & PySpark Window Functions (`01_gold_analytical_kpis`):** Materializes executive Gold tables (`gold_ventas_tendencia_mensual`, `gold_ranking_clientes_segmento`) computing Month-over-Month growth (`LAG`), annual running totals and 3-month rolling averages (`ROWS BETWEEN`), and intra-sector customer rankings (`DENSE_RANK`) with share percentages.
* **Analytics Engineering, Data Quality & Lineage with dbt Core (`09_dbt_erp_gold`):**
  * **Modular SQL Transformations (`dbt-databricks`):** Materializes Gold tables in `workspace.gold` (`dbt_gold_ventas_mensuales`, `dbt_gold_clientes_top`) sourced from `workspace.silver` (`dlt_fact_ventas` and current records `__END_AT IS NULL` from `dlt_dim_clientes_scd2`) via `source()` with layer isolation (`dbt_gold_*`).
  * **Automated Testing & Lineage Docs (`schema.yml`):** Enforces data integrity with 6 declarative tests (`unique`, `not_null` via `dbt test`), builds an interactive metadata catalog and DAG lineage graph (`dbt docs generate`), and includes a [Step-by-Step Integration Guide](docs/guides/09_dbt_core_integration_guide.md).
* **CI/CD & Infrastructure as Code (`databricks.yml` + `.github/workflows/`):**
  * **Databricks Asset Bundles & GitHub Actions (`ci-cd-databricks.yml`):** Automates bundle validation (`databricks bundle validate`), data quality gating (`dbt test`) against Unity Catalog, and isolated environment deployments (`dev` ➔ `prod`) for `[prod] pl_erp_medallion_lakeflow` and `[prod] job_erp_lakeflow_governed`. See the [CI/CD Asset Bundles Guide](docs/guides/10_cicd_asset_bundles_guide.md).


---

## Data Model (Gold Layer)

* **Fact Tables:**
  * `fact_ventas`: Commercial metrics, unit prices, discounts, and order amounts.
  * `fact_compras`: Purchase orders, unit costs, and supplier receiving status.
  * `fact_inventario`: Daily inventory snapshots tracking available stock, minimum thresholds, valuation, and low-stock flags (`flag_bajo_stock`).
* **Conformed Dimensions:**
  * `dim_productos`: Unified product master catalog across all ERP modules (`sk_producto`, `sku_producto`, `categoria`).
  * `dim_almacenes`: Warehouses and distribution centers (`sk_almacen`, `codigo_almacen`, `estado_ubicacion`).
  * `dim_calendario`: Dynamically generated date dimension (`sk_fecha`, year, month, quarter, day of week).
* **Module-Specific & SCD Type 2 Dimensions:**
  * `dim_clientes` / `dim_clientes_scd2`: B2B enterprise customer portfolio with full historical tracking (`effective_from`, `effective_to`, `is_current`).
  * `dim_proveedores` / `dim_proveedores_scd2`: Vendor and wholesale supplier catalog with historical payment terms and location tracking.

---

## Orchestration & Declarative Pipelines

### 1. Imperative Orchestration: Databricks Workflows
The core batch pipeline is orchestrated via a **Databricks Workflow** (`job_erp_medallion_incremental`) featuring parallel execution in the Silver layer and global parameter passing (`p_periodo`):

![Databricks Medallion Job DAG](docs/databricks-medallion-job-dag.png)

### 2. Declarative Orchestration: Lakeflow Declarative Pipelines (DLT)
The declarative pipeline (`pl_erp_medallion_lakeflow`) automatically resolves dependencies across all five ERP domains, enforces data quality expectations, tracks SCD Type 2 history (`__START_AT`, `__END_AT`), and refreshes Gold materialized views on Serverless Compute:

![Lakeflow Declarative Pipeline DAG](docs/images/lakeflow_dlt_dag.png)

### 3. End-to-End Hybrid Orchestration: Lakeflow + Governance + Window KPIs
A 3-stage **Databricks Workflow** (`job_erp_lakeflow_governed`) chains the declarative Lakeflow pipeline (`pl_erp_medallion_lakeflow`) with automated post-run Unity Catalog security policies (`05_dlt_unity_catalog_security`) and Gold analytical KPI calculations (`01_gold_analytical_kpis`) on Serverless Compute:

![End-to-End Hybrid Governed Job](docs/images/job_lakeflow_governed.png)



---

## 📊 Power BI Executive Report: ERP Supply Chain & Sales Control Tower

Executive dashboard connected directly to the Gold layer (`workspace.gold`) in Azure Databricks, powered by **34 DAX measures** documented in [`powerbi/DAX.md`](powerbi/DAX.md).

### 1. Executive Overview
![Executive Overview](docs/images/pbi_executive_overview.png)

### 2. Partners & Logistics
![Partners & Logistics](docs/images/pbi_partners_logistics.png)

---

## Repository Structure

```text
azure-databricks-erp-lakehouse/
├── README.md                                        # Project documentation (English)
├── README.es.md                                     # Project documentation (Spanish)
├── .gitignore                                       # Excludes temporary files and raw CSVs
├── data_generator/                                  # Synthetic ERP data generators (Python)
│   ├── generar_inventario.py
│   ├── generar_ventas.py
│   ├── generar_compras.py
│   ├── generate_clientes_csv.py                  # Monthly customer master data (Oct–Dec 2026)
│   └── generate_proveedores_csv.py               # Monthly supplier master data (Oct–Dec 2026)
├── notebooks/
│   ├── 00_setup/
│   │   └── 01_create_catalog_schemas.sql            # Unity Catalog schemas and Volume setup
│   ├── 01_bronze/
│   │   └── 01_ingest_erp_csv.py                     # Parameterized batch CSV ingestion to Bronze
│   ├── 02_silver/
│   │   ├── 01_clean_ventas.py                       # Sales cleaning, quality rules, and MERGE
│   │   ├── 02_clean_compras.py                      # Purchasing cleaning, quality rules, and MERGE
│   │   └── 03_clean_inventario.py                   # Inventory cleaning, quality rules, and MERGE
│   ├── 03_gold/
│   │   ├── 01_build_dimensions.ipynb                  # Full load for Dimensions
│   │   ├── 01_build_dimensions_incremental.ipynb      # Incremental MERGE load for Dimensions
│   │   ├── 02_build_facts.ipynb                       # Full load for Fact tables
│   │   └── 02_build_facts_incremental.ipynb         # Incremental MERGE load for Fact tables
│   ├── 04_autoloader/                               # Incremental streaming ingestion (cloudFiles)
│   │   ├── 01_autoloader_ventas.py
│   │   ├── 02_autoloader_inventario.py
│   │   ├── 03_autoloader_compras.py
│   │   ├── 04_autoloader_clientes.py
│   │   └── 05_autoloader_proveedores.py
│   ├── 05_scd_type2/                                # Slowly Changing Dimensions Type 2
│   │   ├── 01_silver_scd2_clientes.py
│   │   └── 02_silver_scd2_proveedores.py
│   ├── 06_optimization_governance/                  # Performance tuning & Unity Catalog security
│   │   ├── 01_optimize_ventas.py
│   │   ├── 02_optimize_compras.py
│   │   ├── 03_optimize_inventario.py
│   │   └── 04_unity_catalog_security.py
│   ├── 07_lakeflow_dlt/                             # Lakeflow Declarative Pipelines (DLT)
│   │    ├── 04_dlt_validation_queries.ipynb          # Post-run SQL validation & reconciliation
│   │    ├── 05_dlt_unity_catalog_security.ipynb      # Post-run Column Mask & Row Filter governance
│   │    └── pipeline/                                # Pipeline source folder (pyspark.pipelines)
│   │        ├── 01_dlt_bronze_ingest.ipynb
│   │        ├── 02_dlt_silver_scd2.ipynb
│   │        └── 03_dlt_gold_aggregates.ipynb
│   ├── 08_window_functions/                         # Gold analytical KPIs using Window Functions
│   │     └── 01_gold_analytical_kpis.ipynb            # MoM growth (LAG), rolling totals, DENSE_RANK│
│   └── 09_dbt_erp_gold/
│       ├── dbt_project.yml
│       ├── profiles.yml.example
│       └── models/
│           └── gold/
│               ├── sources.yml
│               ├── schema.yml
│               ├── dbt_gold_ventas_mensuales.sql
│               └── dbt_gold_clientes_top.sql
├── databricks.yml                                   # Databricks Asset Bundles definition (dev / prod)
├── .github/
│   └── workflows/
│       └── ci-cd-databricks.yml                     # Automated CI/CD workflow in GitHub Actions
│
│
├── powerbi/                                         # Power BI Project (PBIP) & semantic model
│   ├── DAX.md                                       # Complete documentation of all 34 DAX measures
│   ├── erp_supply_chain_control_tower.pbip          # Power BI Project entry file
│   ├── erp_supply_chain_control_tower.pbix          # Standalone downloadable report
│   ├── erp_supply_chain_control_tower.Report/       # Report layout and visuals definition
│   └── erp_supply_chain_control_tower.SemanticModel/# TMDL semantic model, relationships, and DAX
└── docs/                               
    ├── guides/
	│   ├── 07_lakeflow_and_workflow_guide.md        # Lakeflow pipeline & hybrid workflow setup guide
    │   ├── 09_dbt_core_integration_guide.md             # Architecture diagrams and execution evidence
	│   └── 10_cicd_asset_bundles_guide.md           # CI/CD setup guide with Databricks Asset Bundles & GitHub Actions
    ├── databricks-medallion-job-dag.png
    └── images/
        ├── pbi_executive_overview.png
        ├── pbi_partners_logistics.png
		├──lakeflow_dlt_dag.png
		├──job_lakeflow_governed.png
		├── dbt_lineage_dag.png
        └── github_actions_cicd.png
```
### Step-by-Step Setup Guides
* **Module 07 — Lakeflow Declarative Pipelines & Hybrid Orchestration:** [Databricks UI Setup Guide (`pl_erp_medallion_lakeflow` & `job_erp_lakeflow_governed`)](docs/guides/07_lakeflow_and_workflow_guide.md).
* **Module 09 — Gold Modeling, Data Quality Tests & Lineage with dbt Core:** [`dbt-databricks` Integration, Testing & DAG Docs Guide](docs/guides/09_dbt_core_integration_guide.md).
* **Module 10 — CI/CD with Databricks Asset Bundles & GitHub Actions:** [Secrets Setup, `dbt test` Gate & Automated Deployment Guide](docs/guides/10_cicd_asset_bundles_guide.md).

---

## How to Run the Project

1. **Initial Setup:** Run `notebooks/00_setup/01_create_catalog_schemas.sql` to create the Unity Catalog schemas (`landing`, `bronze`, `silver`, `gold`) and the `raw_csv_files` volume.
2. **Data Generation:** Run the scripts in `data_generator/` setting `ANIO` and `MES` (e.g., `202610`, `202611`, `202612`) to land CSV files into `/Volumes/workspace/landing/raw_csv_files/`.
3. **Core Pipeline Execution:** Trigger the `job_erp_medallion_incremental` workflow specifying the target `p_periodo` parameter.
4. **Advanced Lakehouse Modules:** Execute the notebooks in `04_autoloader/`, `05_scd_type2/`, and `06_optimization_governance/` to test streaming ingestion, historical SCD2 tracking, Liquid Clustering, Time Travel recovery, and Unity Catalog row/column security.
5. **End-to-End Governed Lakeflow & Analytical Job:** Run the `job_erp_lakeflow_governed` workflow on Serverless Compute to execute `pl_erp_medallion_lakeflow` (`notebooks/07_lakeflow_dlt/pipeline/`), automatically apply Unity Catalog row/column security (`05_dlt_unity_catalog_security.ipynb`), and materialize Gold Window Function KPIs (`08_window_functions/01_gold_analytical_kpis.ipynb`).



