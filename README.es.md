# Azure Databricks ERP Lakehouse (Arquitectura Medallion)

🌐 **Idioma / Language:** [🇺🇸 English](README.md) | [🇲🇽 Español](README.es.md)

Proyecto end-to-end de Ingeniería de Datos y Business Intelligence implementado en **Azure Databricks** utilizando **Unity Catalog**, **Delta Lake**, **PySpark** y **Databricks SQL**.

El pipeline simula la extracción diaria/mensual de reportes planos desnormalizados (*flat files* en CSV) provenientes de tres módulos de un ERP (**Ventas**, **Compras** e **Inventario**) y los transforma mediante una arquitectura **Medallion (Bronze → Silver → Gold)** en un **Modelo Constelación (Galaxy Schema)** idempotente, incremental y listo para análisis ejecutivo en **Power BI**.

---

## Arquitectura y Flujo de Datos

```text
[ERP Flat CSVs] ──► [Landing Volume] ──► [Bronze Layer] ──► [Silver Layer] ──► [Gold Layer] ──► [Power BI / BI]
 (Ventas, Compras,    (Unity Catalog)      (Delta Raw +        (Casteo, Dedup,     (Star/Galaxy       (Consumo
   Inventario)                              Auditoría)         Cuarentena, MERGE)   Schema + MERGE)     Analítico)
```

### Decisiones Técnicas Clave
* **Ingesta Dinámica e Idempotente (Bronze):** Uso de **Databricks Widgets** (`p_periodo`, `p_modo_escritura`) para parametrizar cargas mensuales. Se ingesta todo como `STRING` con columnas de auditoría (`_archivo_origen`, `_periodo_carga`, `_fecha_ingesta`) para evitar fallos por esquemas corruptos en origen y garantizar trazabilidad completa.
* **Calidad de Datos y Cuarentena (Silver):** Estandarización de textos, casteo estricto de tipos (`DATE`, `DECIMAL`, `INT`), deduplicación por llave de negocio y envío automático de registros inválidos a una tabla de auditoría (`silver_cuarentena`).
* **Cargas Incrementales (`MERGE INTO`):** Tanto en Silver como en Gold se implementaron operaciones *Upsert* (`MERGE INTO`) filtrando por periodo, permitiendo re-ejecutar cualquier lote sin duplicar información histórica.
* **Modelado Dimensional Constelación (Gold):** Extracción y consolidación de dimensiones compartidas (*Conformed Dimensions*) con llaves subrogadas (`sk_...`) conectadas a tres tablas de hechos.

---

## Modelo de Datos (Capa Gold)

* **Tablas de Hechos (Fact Tables):**
  * `fact_ventas`: Métricas comerciales, precios, descuentos y montos por orden.
  * `fact_compras`: Órdenes de compra, costos unitarios y recepción por proveedor.
  * `fact_inventario`: Snapshots diarios de stock disponible, stock mínimo, valorización y alertas de bajo inventario (`flag_bajo_stock`).
* **Dimensiones Compartidas (Conformed Dimensions):**
  * `dim_productos`: Catálogo maestro consolidado de los tres módulos (`sk_producto`, `sku_producto`, `categoria`).
  * `dim_almacenes`: Ubicaciones y centros de distribución (`sk_almacen`, `codigo_almacen`, `estado_ubicacion`).
  * `dim_calendario`: Dimensión de tiempo generada dinámicamente (`sk_fecha`, año, mes, trimestre, día de la semana).
* **Dimensiones Específicas:**
  * `dim_clientes`: Cartera de clientes empresariales B2B.
  * `dim_proveedores`: Catálogo de proveedores y mayoristas.

---

## Orquestación con Databricks Jobs

El flujo completo se orquesta mediante un **Databricks Workflow** (`job_erp_medallion_incremental`) con ejecución paralela en la capa Silver y paso de parámetros globales (`p_periodo`):

![Databricks Medallion Job DAG](docs/databricks-medallion-job-dag.png)

---

## 📊 Power BI Executive Report: ERP Supply Chain & Sales Control Tower

Reporte ejecutivo conectado directamente a la capa Gold (`workspace.gold`) en Azure Databricks mediante **34 medidas DAX** documentadas en [`powerbi/DAX.md`](powerbi/DAX.md).

### 1. Executive Overview
![Executive Overview](docs/images/pbi_executive_overview.png)

### 2. Partners & Logistics
![Partners & Logistics](docs/images/pbi_partners_logistics.png)

---

## Estructura del Repositorio

```text
azure-databricks-erp-lakehouse/
├── README.md                                        # Documentación del proyecto (Inglés)
├── README.es.md                                     # Documentación del proyecto (Español)
├── .gitignore                                       # Exclusión de archivos temporales y CSVs
├── data_generator/                                  # Generadores de datos sintéticos ERP (Python)
│   ├── generar_inventario.py
│   ├── generar_ventas.py
│   └── generar_compras.py
├── notebooks/
│   ├── 00_setup/
│   │   └── 01_create_catalog_schemas.sql            # Creación de esquemas y Volumen en Unity Catalog
│   ├── 01_bronze/
│   │   └── 01_ingest_erp_csv.py                     # Ingesta parametrizada hacia tablas Delta Bronze
│   ├── 02_silver/
│   │   ├── 01_clean_ventas.py                       # Limpieza, calidad y MERGE de Ventas
│   │   ├── 02_clean_compras.py                      # Limpieza, calidad y MERGE de Compras
│   │   └── 03_clean_inventario.py                   # Limpieza, calidad y MERGE de Inventario
│   └── 03_gold/
│       ├── 01_build_dimensions.ipynb                  # Carga completa (Full) de Dimensiones
│       ├── 01_build_dimensions_incremental.ipynb      # Carga incremental (MERGE) de Dimensiones
│       ├── 02_build_facts.ipynb                      # Carga completa (Full) de Tablas de Hechos
│       └── 02_build_facts_incremental.ipynb         # Carga incremental (MERGE) de Tablas de Hechos
├── powerbi/                                         # Proyecto Power BI (PBIP) y modelo semántico
│   ├── DAX.md                                       # Documentación completa de las 34 medidas DAX
│   ├── erp_supply_chain_control_tower.pbip          # Archivo principal del proyecto Power BI
│   ├── erp_supply_chain_control_tower.pbix          # Reporte descargable independiente
│   ├── erp_supply_chain_control_tower.Report/       # Definición visual y páginas del reporte
│   └── erp_supply_chain_control_tower.SemanticModel/# Modelo semántico TMDL, relaciones y DAX
└── docs/                                            # Evidencias de arquitectura y ejecución
    └── images/
        ├── pbi_executive_overview.png
        └── pbi_partners_logistics.png
```

---

## Cómo Ejecutar el Proyecto

1. **Configuración Inicial:** Ejecuta `notebooks/00_setup/01_create_catalog_schemas.sql` para crear los esquemas (`landing`, `bronze`, `silver`, `gold`) y el volumen `raw_csv_files`.
2. **Generación de Datos:** Ejecuta los scripts en `data_generator/` ajustando `ANIO` y `MES` (ej. `202610`, `202611`, `202612`) para depositar los CSVs en `/Volumes/workspace/landing/raw_csv_files/`.
3. **Ejecución del Pipeline:** Lanza el Job `job_erp_medallion_incremental` indicando el parámetro `p_periodo` deseado.
