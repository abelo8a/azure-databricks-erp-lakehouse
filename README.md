# Azure Databricks ERP Lakehouse (Medallion Architecture)

🌐 **Idioma / Language:** [🇺🇸 English](README.md) | [🇲🇽 Español](README.es.md)

End-to-end Data Engineering and Business Intelligence project built on **Azure Databricks** using **Unity Catalog**, **Delta Lake**, **PySpark**, and **Databricks SQL**.

The pipeline simulates the daily/monthly extraction of denormalized flat reports (CSV files) from three core ERP modules (**Sales**, **Purchasing**, and **Inventory**) and transforms them through a **Medallion Architecture (Bronze → Silver → Gold)** into an idempotent, incremental **Galaxy Schema (Constellation Model)** ready for executive reporting in **Power BI**.

---

## Architecture & Data Flow

```text
[ERP Flat CSVs] ──► [Landing Volume] ──► [Bronze Layer] ──► [Silver Layer] ──► [Gold Layer] ──► [Power BI / BI]
 (Sales, Purchasing,   (Unity Catalog)      (Delta Raw +        (Casting, Dedup,    (Star/Galaxy       (Executive
    Inventory)                               Auditing)         Quarantine, MERGE)   Schema + MERGE)      Analytics)
```

### Key Technical Decisions
* **Dynamic & Idempotent Ingestion (Bronze):** Uses **Databricks Widgets** (`p_periodo`, `p_modo_escritura`) to parameterize monthly loads. All fields are ingested as `STRING` along with audit columns (`_archivo_origen`, `_periodo_carga`, `_fecha_ingesta`) to prevent schema-on-read failures and ensure full lineage.
* **Data Quality & Quarantine (Silver):** Standardizes text values, enforces strict data type casting (`DATE`, `DECIMAL`, `INT`), deduplicates records by business keys, and automatically routes invalid rows to an audit quarantine table (`silver_cuarentena`).
* **Incremental Upserts (`MERGE INTO`):** Both Silver and Gold layers execute period-filtered `MERGE INTO` operations, allowing safe re-runs of any historical batch without duplicating records.
* **Constellation Dimensional Modeling (Gold):** Consolidates shared master data into **Conformed Dimensions** with surrogate keys (`sk_...`) linked across three business fact tables.

---

## Data Model (Gold Layer)

* **Fact Tables:**
  * `fact_ventas`: Commercial metrics, unit prices, discounts, and order amounts.
  * `fact_compras`: Purchase orders, unit costs, and supplier receiving status.
  * `fact_inventario`: Daily inventory snapshots tracking available stock, minimum thresholds, valuation, and low-stock flags (`flag_bajo_stock`).
* **Conformed Dimensions:**
  * `dim_productos`: Unified product master catalog across all three ERP modules (`sk_producto`, `sku_producto`, `categoria`).
  * `dim_almacenes`: Warehouses and distribution centers (`sk_almacen`, `codigo_almacen`, `estado_ubicacion`).
  * `dim_calendario`: Dynamically generated date dimension (`sk_fecha`, year, month, quarter, day of week).
* **Module-Specific Dimensions:**
  * `dim_clientes`: B2B enterprise customer portfolio.
  * `dim_proveedores`: Vendor and wholesale supplier catalog.

---

## Orchestration with Databricks Jobs

The entire end-to-end workflow is orchestrated via a **Databricks Workflow** (`job_erp_medallion_incremental`) featuring parallel execution in the Silver layer and global parameter passing (`p_periodo`):

![Databricks Medallion Job DAG](docs/databricks-medallion-job-dag.png)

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
│   └── generar_compras.py
├── notebooks/
│   ├── 00_setup/
│   │   └── 01_create_catalog_schemas.sql            # Unity Catalog schemas and Volume setup
│   ├── 01_bronze/
│   │   └── 01_ingest_erp_csv.py                     # Parameterized CSV ingestion to Bronze Delta tables
│   ├── 02_silver/
│   │   ├── 01_clean_ventas.py                       # Sales cleaning, quality rules, and MERGE
│   │   ├── 02_clean_compras.py                      # Purchasing cleaning, quality rules, and MERGE
│   │   └── 03_clean_inventario.py                   # Inventory cleaning, quality rules, and MERGE
│   └── 03_gold/
│       ├── 01_build_dimensions.ipynb                  # Full load for Dimensions
│       ├── 01_build_dimensions_incremental.ipynb      # Incremental MERGE load for Dimensions
│       ├── 02_build_facts.ipynb                      # Full load for Fact tables
│       └── 02_build_facts_incremental.ipynb         # Incremental MERGE load for Fact tables
├── powerbi/                                         # Power BI Project (PBIP) & semantic model
│   ├── DAX.md                                       # Complete documentation of all 34 DAX measures
│   ├── erp_supply_chain_control_tower.pbip          # Power BI Project entry file
│   ├── erp_supply_chain_control_tower.pbix          # Standalone downloadable report
│   ├── erp_supply_chain_control_tower.Report/       # Report layout and visuals definition
│   └── erp_supply_chain_control_tower.SemanticModel/# TMDL semantic model, relationships, and DAX
└── docs/                                            # Architecture diagrams and execution evidence
    └── images/
        ├── pbi_executive_overview.png
        └── pbi_partners_logistics.png
```

---

## How to Run the Project

1. **Initial Setup:** Run `notebooks/00_setup/01_create_catalog_schemas.sql` to create the Unity Catalog schemas (`landing`, `bronze`, `silver`, `gold`) and the `raw_csv_files` volume.
2. **Data Generation:** Run the scripts in `data_generator/` setting `ANIO` and `MES` (e.g., `202610`, `202611`, `202612`) to land CSV files into `/Volumes/workspace/landing/raw_csv_files/`.
3. **Pipeline Execution:** Trigger the `job_erp_medallion_incremental` workflow specifying the target `p_periodo` parameter.
