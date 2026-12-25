# Azure Databricks ERP Lakehouse (Arquitectura Medallion)

🌐 **Idioma / Language:** [🇺🇸 English](README.md) | [🇲🇽 Español](README.es.md)

Proyecto integral (*end-to-end*) de Ingeniería de Datos e Inteligencia de Negocios desarrollado en **Azure Databricks** utilizando **Unity Catalog**, **Delta Lake**, **PySpark** y **Databricks SQL**.

El pipeline simula la extracción diaria/mensual de reportes planos desnormalizados (archivos CSV) provenientes de cinco dominios centrales de un ERP (**Ventas**, **Compras**, **Inventario**, **Clientes** y **Proveedores**) y los transforma a través de una **Arquitectura Medallion (Bronze → Silver → Gold)** hacia un **Esquema Galaxia (Modelo Constelación)** idempotente e incremental, listo para el análisis ejecutivo en **Power BI**.

---

## Arquitectura y Flujo de Datos

```text
[CSVs Planos ERP] ──► [Landing Volume] ──► [Capa Bronze] ────► [Capa Silver] ────► [Capa Gold] ─────► [Power BI / BI]
 (Ventas, Compras,    (Unity Catalog)      (Batch + Auto       (Casteo, Dedup,     (Esquema Estrella/    (Analítica
  Inventario, Maestros)                     Loader / Evolución  SCD Tipo 2, Liquid  Constelación +        Ejecutiva)
                                            de Esquema)         Clustering, Seg.)   MERGE)
```

### Decisiones Técnicas Clave
* **Ingesta Dinámica e Incremental (Bronze):**
  * **Batch Parametrizado (`01_bronze`):** Utiliza **Databricks Widgets** (`p_periodo`, `p_modo_escritura`) para ingerir archivos planos mensuales como `STRING` junto con columnas de auditoría y linaje (`_archivo_origen`, `_periodo_carga`, `_fecha_ingesta`).
  * **Streaming con Auto Loader (`04_autoloader`):** Implementa `spark.readStream.format("cloudFiles")` con `pathGlobFilter`, `trigger(availableNow=True)` y `schemaEvolutionMode = "addNewColumns"` para la detección automatizada e incremental de archivos en las cinco entidades del ERP.
* **Calidad de Datos, Cuarentena y Trazabilidad Histórica (Silver):**
  * **Validación y Cuarentena (`02_silver`):** Estandariza textos, aplica conversión estricta de tipos de datos (`DATE`, `DECIMAL`, `INT`), deduplica registros por llaves de negocio y enruta filas inválidas hacia la tabla de auditoría `silver_cuarentena`.
  * **SCD Tipo 2 Idempotente (`05_scd_type2`):** Rastrea cambios históricos de atributos a través de lotes mensuales (`202610`–`202612`) para `dim_clientes_scd2` y `dim_proveedores_scd2` mediante **comparación de hashes SHA-256 (`row_hash`)**, operaciones atómicas `MERGE INTO` de Delta y blindajes de idempotencia con `LEFT ANTI JOIN`.
* **Optimización Delta Lake y Gobernanza Granular (`06_optimization_governance`):**
  * **Liquid Clustering y Mantenimiento:** Reemplaza el particionamiento estático tradicional por agrupamiento dinámico `CLUSTER BY` (`fecha_venta`, `nombre_producto`), recuperación ante fallos mediante **Time Travel (`RESTORE TABLE`)** y limpieza física con **`VACUUM`** compatible con Serverless vía `TBLPROPERTIES`.
  * **Seguridad en Unity Catalog:** Aplica enmascaramiento dinámico a nivel de columna (**Column-Level Masking / `SET MASK`**) sobre atributos financieros sensibles (`credit_limit`) y seguridad a nivel de fila (**Row-Level Security / `SET ROW FILTER`**) basada en pertenencia a grupos (`is_account_group_member()`).
* **Actualizaciones Incrementales y Modelado Constelación (Gold):** Ejecuta operaciones `MERGE INTO` filtradas por periodo para consolidar datos maestros compartidos en **Dimensiones Conformadas** con llaves subrogadas (`sk_...`) vinculadas a tres tablas de hechos.

---

## Modelo de Datos (Capa Gold)

* **Tablas de Hechos (*Fact Tables*):**
  * `fact_ventas`: Métricas comerciales, precios unitarios, descuentos e importes de órdenes.
  * `fact_compras`: Órdenes de compra, costos unitarios y estatus de recepción de proveedores.
  * `fact_inventario`: Cortes diarios de inventario con existencias disponibles, umbrales mínimos, valuación y alertas de bajo inventario (`flag_bajo_stock`).
* **Dimensiones Conformadas:**
  * `dim_productos`: Catálogo maestro unificado de productos transversal a todos los módulos del ERP (`sk_producto`, `sku_producto`, `categoria`).
  * `dim_almacenes`: Almacenes y centros de distribución (`sk_almacen`, `codigo_almacen`, `estado_ubicacion`).
  * `dim_calendario`: Dimensión de fechas generada dinámicamente (`sk_fecha`, año, mes, trimestre, día de la semana).
* **Dimensiones Específicas y SCD Tipo 2:**
  * `dim_clientes` / `dim_clientes_scd2`: Cartera de clientes empresariales B2B con trazabilidad histórica completa (`effective_from`, `effective_to`, `is_current`).
  * `dim_proveedores` / `dim_proveedores_scd2`: Catálogo de proveedores mayoristas con historial de condiciones de pago y ubicación.

---

## Orquestación con Databricks Jobs

Todo el flujo de extremo a extremo se orquesta mediante un **Databricks Workflow** (`job_erp_medallion_incremental`) con ejecución paralela en la capa Silver y paso global de parámetros (`p_periodo`):

![Databricks Medallion Job DAG](docs/databricks-medallion-job-dag.png)

---

## 📊 Reporte Ejecutivo Power BI: ERP Supply Chain & Sales Control Tower

Tablero ejecutivo conectado directamente a la capa Gold (`workspace.gold`) en Azure Databricks, impulsado por **34 medidas DAX** documentadas en [`powerbi/DAX.md`](powerbi/DAX.md).

### 1. Resumen Ejecutivo (*Executive Overview*)
![Executive Overview](docs/images/pbi_executive_overview.png)

### 2. Socios Comerciales y Logística (*Partners & Logistics*)
![Partners & Logistics](docs/images/pbi_partners_logistics.png)

---

## Estructura del Repositorio

```text
azure-databricks-erp-lakehouse/
├── README.md                                        # Documentación del proyecto (Inglés)
├── README.es.md                                     # Documentación del proyecto (Español)
├── .gitignore                                       # Excluye archivos temporales y CSVs crudos
├── data_generator/                                  # Generadores de datos sintéticos ERP (Python)
│   ├── generar_inventario.py
│   ├── generar_ventas.py
│   ├── generar_compras.py
│   ├── generate_clientes_csv.py                     # Datos maestros mensuales de clientes (Oct–Dic 2026)
│   └── generate_proveedores_csv.py                  # Datos maestros mensuales de proveedores (Oct–Dic 2026)
├── notebooks/
│   ├── 00_setup/
│   │   └── 01_create_catalog_schemas.sql            # Creación de esquemas y Volume en Unity Catalog
│   ├── 01_bronze/
│   │   └── 01_ingest_erp_csv.py                     # Ingesta batch parametrizada hacia Bronze
│   ├── 02_silver/
│   │   ├── 01_clean_ventas.py                       # Limpieza de ventas, reglas de calidad y MERGE
│   │   ├── 02_clean_compras.py                      # Limpieza de compras, reglas de calidad y MERGE
│   │   └── 03_clean_inventario.py                   # Limpieza de inventario, reglas de calidad y MERGE
│   ├── 03_gold/
│   │   ├── 01_build_dimensions.ipynb                  # Carga completa de Dimensiones
│   │   ├── 01_build_dimensions_incremental.ipynb      # Carga incremental MERGE de Dimensiones
│   │   ├── 02_build_facts.ipynb                       # Carga completa de Tablas de Hechos
│   │   └── 02_build_facts_incremental.ipynb         # Carga incremental MERGE de Tablas de Hechos
│   ├── 04_autoloader/                               # Ingesta incremental por streaming (cloudFiles)
│   │   ├── 01_autoloader_ventas.py
│   │   ├── 02_autoloader_inventario.py
│   │   ├── 03_autoloader_compras.py
│   │   ├── 04_autoloader_clientes.py
│   │   └── 05_autoloader_proveedores.py
│   ├── 05_scd_type2/                                # Dimensiones Lentamente Cambiantes Tipo 2
│   │   ├── 01_silver_scd2_clientes.py
│   │   └── 02_silver_scd2_proveedores.py
│   └── 06_optimization_governance/                  # Optimización de rendimiento y seguridad Unity Catalog
│       ├── 01_optimize_ventas.py
│       ├── 02_optimize_compras.py
│       ├── 03_optimize_inventario.py
│       └── 04_unity_catalog_security.py
├── powerbi/                                         # Proyecto Power BI (PBIP) y modelo semántico
│   ├── DAX.md                                       # Documentación completa de las 34 medidas DAX
│   ├── erp_supply_chain_control_tower.pbip          # Archivo principal del proyecto Power BI
│   ├── erp_supply_chain_control_tower.pbix          # Reporte descargable independiente
│   ├── erp_supply_chain_control_tower.Report/       # Definición visual y diseño del reporte
│   └── erp_supply_chain_control_tower.SemanticModel/# Modelo semántico TMDL, relaciones y DAX
└── docs/                                            # Diagramas de arquitectura y evidencias de ejecución
    ├── databricks-medallion-job-dag.png
    └── images/
        ├── pbi_executive_overview.png
        └── pbi_partners_logistics.png
```

---

## Cómo Ejecutar el Proyecto

1. **Configuración Inicial:** Ejecuta `notebooks/00_setup/01_create_catalog_schemas.sql` para crear los esquemas de Unity Catalog (`landing`, `bronze`, `silver`, `gold`) y el volumen `raw_csv_files`.
2. **Generación de Datos:** Ejecuta los scripts en `data_generator/` configurando `ANIO` y `MES` (por ejemplo, `202610`, `202611`, `202612`) para depositar los archivos CSV en `/Volumes/workspace/landing/raw_csv_files/`.
3. **Ejecución del Pipeline Principal:** Lanza el workflow `job_erp_medallion_incremental` especificando el parámetro `p_periodo` deseado.
4. **Módulos Avanzados de Lakehouse:** Ejecuta los notebooks en `04_autoloader/`, `05_scd_type2/` y `06_optimization_governance/` para probar la ingesta con Auto Loader, trazabilidad histórica SCD2, Liquid Clustering, recuperación con Time Travel y políticas de seguridad a nivel de fila/columna en Unity Catalog.
