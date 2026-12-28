# Azure Databricks ERP Lakehouse (Arquitectura Medallion)

🌐 **Idioma / Language:** [🇺🇸 English](README.md) | [🇲🇽 Español](README.es.md)

Proyecto *end-to-end* de Ingeniería de Datos e Inteligencia de Negocios construido en **Azure Databricks** utilizando **Unity Catalog**, **Delta Lake**, **PySpark**, **Lakeflow Declarative Pipelines** y **Databricks SQL**.

El pipeline simula la extracción diaria/mensual de reportes planos desnormalizados (archivos CSV) provenientes de cinco dominios centrales de un ERP (**Ventas**, **Compras**, **Inventario**, **Clientes** y **Proveedores**) y los transforma mediante una **Arquitectura Medallion (Bronze → Silver → Gold)** hacia un **Esquema Galaxia (Modelo Constelación)** idempotente e incremental, listo para analítica ejecutiva en **Power BI**.

---

## Arquitectura y Flujo de Datos

* **Ingesta (`Landing Volume` → `Bronze`):** Archivos CSV planos de Ventas, Compras, Inventario y Maestros aterrizan en Unity Catalog y se ingieren mediante carga batch parametrizada y streaming incremental con Auto Loader + evolución de esquema.
* **Transformación y Gobierno (`Bronze` → `Silver`):** Casteo estricto, deduplicación, cuarentena de errores, historial **SCD Type 2**, **Liquid Clustering** y seguridad fina (enmascaramiento de columnas y filtros por fila).
* **Modelado Analítico (`Silver` → `Gold`):** Consolidación en **Esquema Galaxia (Estrella/Constelación)** con `MERGE INTO` incremental y **Vistas Materializadas** listas para **Power BI**.

### Decisiones Técnicas Clave
* **Ingesta Dinámica e Incremental (Bronze):**
  * **Batch Parametrizado (`01_bronze`):** Utiliza **Databricks Widgets** (`p_periodo`, `p_modo_escritura`) para ingerir archivos planos mensuales como `STRING` con linaje completo de auditoría (`_archivo_origen`, `_periodo_carga`, `_fecha_ingesta`).
  * **Streaming Auto Loader (`04_autoloader`):** Implementa `spark.readStream.format("cloudFiles")` con `pathGlobFilter`, `trigger(availableNow=True)` y `schemaEvolutionMode = "addNewColumns"` para el descubrimiento automático e incremental de archivos en las cinco entidades del ERP.
* **Calidad de Datos, Cuarentena e Historial (Silver):**
  * **Validación y Cuarentena (`02_silver`):** Aplica casteo estricto de tipos de datos (`DATE`, `DECIMAL`, `INT`), deduplica registros por llaves de negocio y envía filas inválidas a `silver_cuarentena`.
  * **SCD Type 2 Idempotente (`05_scd_type2`):** Rastrea cambios históricos en atributos a través de lotes mensuales (`202610`–`202612`) para `dim_clientes_scd2` y `dim_proveedores_scd2` mediante **comparación de hashes SHA-256 (`row_hash`)**, `MERGE INTO` atómico en Delta y guardas de idempotencia con `LEFT ANTI JOIN`.
* **Optimización Delta Lake y Gobernanza Fina (`06_optimization_governance`):**
  * **Liquid Clustering y Mantenimiento:** Reemplaza el particionamiento estático por `CLUSTER BY` dinámico (`fecha_venta`, `nombre_producto`), recuperación puntual mediante **Time Travel (`RESTORE TABLE`)** y gestión de retención **`VACUUM`** compatible con Serverless vía `TBLPROPERTIES`.
  * **Seguridad en Unity Catalog:** Aplica **Enmascaramiento Dinámico a Nivel de Columna (`SET MASK`)** sobre atributos financieros sensibles (`credit_limit`) y **Seguridad a Nivel de Fila (`SET ROW FILTER`)** basada en membresía de grupos (`is_account_group_member()`).
* **Lakeflow Declarative Pipelines (`07_lakeflow_dlt`):**
  * **Motor Declarativo Medallion (`pyspark.pipelines`):** Reimplementa de forma declarativa el flujo completo Bronze → Silver → Gold sobre Serverless Compute (`pl_erp_medallion_lakeflow`), reemplazando checkpoints manuales y scripts `MERGE` por Auto Loader declarativo (`@dp.table`), reglas de calidad de datos integradas (`@dp.expect_or_drop`), **Auto CDC SCD Type 2** nativo (`dp.create_auto_cdc_flow`) y **Vistas Materializadas** incrementales (`@dp.materialized_view`). Consulta la [Guía paso a paso de Lakeflow y Workflow Híbrido](docs/guides/07_lakeflow_and_workflow_guide.md).
* **Upserts Incrementales y Modelado Constelación (Gold):** Ejecuta operaciones `MERGE INTO` filtradas por periodo para consolidar datos maestros compartidos en **Dimensiones Conformadas** con llaves subrogadas (`sk_...`) vinculadas a tres tablas de hechos.
* **KPIs Analíticos Avanzados (`08_window_functions`):**
  * **Window Functions en Databricks SQL y PySpark (`01_gold_analytical_kpis`):** Materializa tablas ejecutivas en Gold (`gold_ventas_tendencia_mensual`, `gold_ranking_clientes_segmento`) calculando crecimiento mensual MoM (`LAG`), acumulados anuales y promedios móviles de 3 meses (`ROWS BETWEEN`), además de rankings de clientes por sector (`DENSE_RANK`) con porcentaje de participación.
* **Modelado Analítico, Pruebas y Linaje con dbt Core (`09_dbt_erp_gold`):**
  * **Transformaciones SQL Modulares (`dbt-databricks`):** Materializa tablas ejecutivas en `workspace.gold` (`dbt_gold_ventas_mensuales`, `dbt_gold_clientes_top`) leyendo desde `workspace.silver` (`dlt_fact_ventas` y registros vigentes `__END_AT IS NULL` de `dlt_dim_clientes_scd2`) mediante `source()` con aislamiento de capas (`dbt_gold_*`).
  * **Calidad Automatizada y Documentación (`schema.yml`):** Valida integridad referencial y unicidad con 6 pruebas declarativas (`unique`, `not_null` vía `dbt test`), genera catálogo de metadatos y grafo de linaje interactivo (`dbt docs generate`) y cuenta con su [Guía de Integración paso a paso](docs/guides/09_dbt_core_integration_guide.md).
* **CI/CD e Infraestructura como Código (`databricks.yml` + `.github/workflows/`):**
  * **Databricks Asset Bundles & GitHub Actions (`ci-cd-databricks.yml`):** Automatiza la validación de infraestructura (`databricks bundle validate`), la ejecución de pruebas de calidad de datos (`dbt test`) sobre Unity Catalog y el despliegue continuo aislado por entorno (`dev` ➔ `prod`) de `[prod] pl_erp_medallion_lakeflow` y `[prod] job_erp_lakeflow_governed`. Consulta la [Guía de CI/CD con Databricks Asset Bundles](docs/guides/10_cicd_asset_bundles_guide.md).



---

## Modelo de Datos (Capa Gold)

* **Tablas de Hechos (*Fact Tables*):**
  * `fact_ventas`: Métricas comerciales, precios unitarios, descuentos e importes de venta.
  * `fact_compras`: Órdenes de compra, costos unitarios y estatus de recepción de proveedores.
  * `fact_inventario`: Fotografías diarias de inventario rastreando stock disponible, umbrales mínimos, valuación y alertas de bajo stock (`flag_bajo_stock`).
* **Dimensiones Conformadas:**
  * `dim_productos`: Catálogo maestro unificado de productos entre todos los módulos (`sk_producto`, `sku_producto`, `categoria`).
  * `dim_almacenes`: Almacenes y centros de distribución (`sk_almacen`, `codigo_almacen`, `estado_ubicacion`).
  * `dim_calendario`: Dimensión de fechas generada dinámicamente (`sk_fecha`, año, mes, trimestre, día de la semana).
* **Dimensiones Específicas y SCD Type 2:**
  * `dim_clientes` / `dim_clientes_scd2`: Cartera de clientes empresariales B2B con trazabilidad histórica completa (`effective_from`, `effective_to`, `is_current` / `__START_AT`, `__END_AT`).
  * `dim_proveedores` / `dim_proveedores_scd2`: Catálogo de proveedores y mayoristas con historial de condiciones de pago y ubicación.

---

## Orquestación y Pipelines Declarativos

### 1. Orquestación Imperativa: Databricks Workflows
El pipeline batch principal se orquesta mediante un **Databricks Workflow** (`job_erp_medallion_incremental`) con ejecución en paralelo en la capa Silver y paso global de parámetros (`p_periodo`):

![Grafo Databricks Medallion Job](docs/databricks-medallion-job-dag.png)

### 2. Orquestación Declarativa: Lakeflow Declarative Pipelines (DLT)
El pipeline declarativo (`pl_erp_medallion_lakeflow`) resuelve automáticamente las dependencias entre los cinco dominios del ERP, aplica reglas de calidad de datos, rastrea el historial SCD Type 2 (`__START_AT`, `__END_AT`) y refresca las vistas materializadas de Gold en Serverless Compute:

![Grafo Lakeflow Declarative Pipeline](docs/images/lakeflow_dlt_dag.png)

### 3. Orquestación Híbrida End-to-End: Lakeflow + Gobernanza + KPIs Analíticos
Un **Databricks Workflow** de 3 etapas (`job_erp_lakeflow_governed`) encadena el pipeline declarativo (`pl_erp_medallion_lakeflow`) con políticas automatizadas de seguridad en Unity Catalog (`05_dlt_unity_catalog_security`) y el cálculo de KPIs analíticos en Gold (`01_gold_analytical_kpis`) sobre Serverless Compute:

![Job Híbrido End-to-End Lakeflow Gobernanza y KPIs](docs/images/job_lakeflow_governed.png)



## 📊 Reporte Ejecutivo Power BI: ERP Supply Chain & Sales Control Tower

Tablero ejecutivo conectado directamente a la capa Gold (`workspace.gold`) en Azure Databricks, impulsado por **34 medidas DAX** documentadas en [`powerbi/DAX.md`](powerbi/DAX.md).

### 1. Resumen Ejecutivo (*Executive Overview*)
![Resumen Ejecutivo](docs/images/pbi_executive_overview.png)

### 2. Socios y Logística (*Partners & Logistics*)
![Socios y Logística](docs/images/pbi_partners_logistics.png)

## Estructura del Repositorio

```text
azure-databricks-erp-lakehouse/
├── README.md                                        # Documentación del proyecto (Inglés)
├── README.es.md                                     # Documentación del proyecto (Español)
├── .gitignore                                       # Excluye archivos temporales, credenciales y CSVs crudos
├── data_generator/                                  # Generadores de datos sintéticos del ERP (Python)
│   ├── generar_inventario.py
│   ├── generar_ventas.py
│   ├── generar_compras.py
│   ├── generate_clientes_csv.py                     # Datos maestros mensuales de clientes (Oct–Dic 2026)
│   └── generate_proveedores_csv.py                  # Datos maestros mensuales de proveedores (Oct–Dic 2026)
├── notebooks/
│   ├── 00_setup/
│   │   └── 01_create_catalog_schemas.sql            # Creación de esquemas y Volúmenes en Unity Catalog
│   ├── 01_bronze/
│   │   └── 01_ingest_erp_csv.py                     # Ingesta batch parametrizada de CSV hacia Bronze
│   ├── 02_silver/
│   │   ├── 01_clean_ventas.py                       # Limpieza de ventas, reglas de calidad y MERGE
│   │   ├── 02_clean_compras.py                      # Limpieza de compras, reglas de calidad y MERGE
│   │   └── 03_clean_inventario.py                   # Limpieza de inventario, reglas de calidad y MERGE
│   ├── 03_gold/
│   │   ├── 01_build_dimensions.ipynb                  # Carga completa para Dimensiones
│   │   ├── 01_build_dimensions_incremental.ipynb      # Carga incremental (MERGE) para Dimensiones
│   │   ├── 02_build_facts.ipynb                       # Carga completa para tablas de Hechos
│   │   └── 02_build_facts_incremental.ipynb         # Carga incremental (MERGE) para tablas de Hechos
│   ├── 04_autoloader/                               # Ingesta streaming incremental (cloudFiles)
│   │   ├── 01_autoloader_ventas.py
│   │   ├── 02_autoloader_inventario.py
│   │   ├── 03_autoloader_compras.py
│   │   ├── 04_autoloader_clientes.py
│   │   └── 05_autoloader_proveedores.py
│   ├── 05_scd_type2/                                # Dimensiones Lentamente Cambiantes (SCD Type 2)
│   │   ├── 01_silver_scd2_clientes.py
│   │   └── 02_silver_scd2_proveedores.py
│   ├── 06_optimization_governance/                  # Optimización Delta y seguridad en Unity Catalog
│   │   ├── 01_optimize_ventas.py
│   │   ├── 02_optimize_compras.py
│   │   ├── 03_optimize_inventario.py
│   │   └── 04_unity_catalog_security.py
│   ├── 07_lakeflow_dlt/                             # Lakeflow Declarative Pipelines (DLT)
│   │   ├── 04_dlt_validation_queries.ipynb          # Validación SQL y reconciliación post-ejecución
│   │   ├── 05_dlt_unity_catalog_security.ipynb      # Gobernanza post-ejecución (Column Mask y Row Filter)
│   │   └── pipeline/                                # Código fuente del pipeline (pyspark.pipelines)
│   │       ├── 01_dlt_bronze_ingest.ipynb
│   │       ├── 02_dlt_silver_scd2.ipynb
│   │       └── 03_dlt_gold_aggregates.ipynb
│   ├── 08_window_functions/                         # KPIs analíticos avanzados con Window Functions
│   │   └── 01_gold_analytical_kpis.ipynb            # Crecimiento MoM (LAG), acumulados y DENSE_RANK
│   └── 09_dbt_erp_gold/                             # Modelado Gold, tests y linaje con dbt Core
│       ├── dbt_project.yml
│       ├── profiles.yml.example
│       └── models/
│           └── gold/
│               ├── sources.yml
│               ├── schema.yml
│               ├── dbt_gold_ventas_mensuales.sql
│               └── dbt_gold_clientes_top.sql
├── databricks.yml                                   # Definición de Databricks Asset Bundles (dev / prod)
├── .github/
│   └── workflows/
│       └── ci-cd-databricks.yml                     # Pipeline CI/CD automatizado en GitHub Actions
├── powerbi/                                         # Proyecto Power BI (PBIP) y modelo semántico
│   ├── DAX.md                                       # Documentación completa de las 34 medidas DAX
│   ├── erp_supply_chain_control_tower.pbip          # Archivo principal de proyecto Power BI
│   ├── erp_supply_chain_control_tower.pbix          # Reporte descargable independiente
│   ├── erp_supply_chain_control_tower.Report/       # Definición de diseño y visuales del reporte
│   └── erp_supply_chain_control_tower.SemanticModel/# Modelo semántico TMDL, relaciones y DAX
└── docs/                                            # Guías paso a paso, diagramas y evidencias
    ├── guides/
    │   ├── 07_lakeflow_and_workflow_guide.md        # Guía de configuración de Lakeflow y Workflow híbrido
    │   ├── 09_dbt_core_integration_guide.md         # Guía de integración, tests y linaje con dbt Core
	│   └── 10_cicd_asset_bundles_guide.md           # Guía de CI/CD con Databricks Asset Bundles y GitHub Actions
    ├── databricks-medallion-job-dag.png
    └── images/
        ├── pbi_executive_overview.png
        ├── pbi_partners_logistics.png
        ├── lakeflow_dlt_dag.png
        ├── job_lakeflow_governed.png
        ├── dbt_lineage_dag.png
		└── github_actions_cicd.png
```

### Guías de Configuración Paso a Paso
* **Módulo 07 — Lakeflow Declarative Pipelines y Orquestación Híbrida:** [Guía de configuración en Databricks UI (`pl_erp_medallion_lakeflow` y `job_erp_lakeflow_governed`)](docs/guides/07_lakeflow_and_workflow_guide.md).
* **Módulo 09 — Modelado Gold, Tests y Linaje con dbt Core:** [Guía de integración con `dbt-databricks`, pruebas y documentación DAG](docs/guides/09_dbt_core_integration_guide.md).
* **Módulo 10 — CI/CD con Databricks Asset Bundles y GitHub Actions:** [Guía de configuración de secretos, validación `dbt test` y despliegue automatizado](docs/guides/10_cicd_asset_bundles_guide.md).


---

## Estructura del Repositorio

* `README.md` / `README.es.md`: Documentación del proyecto en inglés y español.
* `.gitignore`: Excluye archivos temporales y CSV crudos.
* `data_generator/`: Generadores sintéticos de datos ERP en Python (`generar_inventario.py`, `generar_ventas.py`, `generar_compras.py`, `generate_clientes_csv.py`, `generate_proveedores_csv.py`).
* `notebooks/`:
  * `00_setup/`: Configuración de esquemas y Volumen en Unity Catalog (`01_create_catalog_schemas.sql`).
  * `01_bronze/`: Ingesta batch parametrizada hacia Bronze (`01_ingest_erp_csv.py`).
  * `02_silver/`: Limpieza, reglas de calidad y `MERGE` para ventas, compras e inventario.
  * `03_gold/`: Construcción full e incremental de dimensiones y tablas de hechos.
  * `04_autoloader/`: Ingesta streaming incremental (`cloudFiles`) para las 5 entidades.
  * `05_scd_type2/`: Dimensiones lentamente cambiantes tipo 2 (`dim_clientes_scd2`, `dim_proveedores_scd2`).
  * `06_optimization_governance/`: Liquid Clustering, Time Travel, VACUUM y seguridad a nivel de fila/columna.
    * `07_lakeflow_dlt/`: Pipeline declarativo (`pipeline/01_dlt_bronze_ingest.ipynb`, `02_dlt_silver_scd2.ipynb`, `03_dlt_gold_aggregates.ipynb`), validación SQL (`04_dlt_validation_queries.ipynb`) y gobernanza Unity Catalog (`05_dlt_unity_catalog_security.ipynb`).
* `powerbi/`: Proyecto Power BI (`erp_supply_chain_control_tower.pbip` / `.pbix`), modelo semántico TMDL y documentación de medidas en `DAX.md`.
* `docs/`: Diagramas de arquitectura (`databricks-medallion-job-dag.png`) y evidencias visuales en `docs/images/` (`job_lakeflow_governed.png`, `lakeflow_dlt_dag.png`, `pbi_executive_overview.png`, `pbi_partners_logistics.png`).
  * `08_window_functions/`: Cálculo de KPIs analíticos avanzados en Gold mediante funciones de ventana (`01_gold_analytical_kpis.ipynb`).



---

## Cómo Ejecutar el Proyecto

1. **Configuración Inicial:** Ejecuta `notebooks/00_setup/01_create_catalog_schemas.sql` para crear los esquemas en Unity Catalog (`landing`, `bronze`, `silver`, `gold`) y el volumen `raw_csv_files`.
2. **Generación de Datos:** Ejecuta los scripts en `data_generator/` configurando `ANIO` y `MES` (por ejemplo, `202610`, `202611`, `202612`) para depositar los CSV en `/Volumes/workspace/landing/raw_csv_files/`.
3. **Ejecución del Pipeline Principal:** Lanza el workflow `job_erp_medallion_incremental` especificando el parámetro `p_periodo` objetivo.
4. **Módulos Avanzados del Lakehouse:** Ejecuta los notebooks en `04_autoloader/`, `05_scd_type2/` y `06_optimization_governance/` para probar la ingesta streaming, historial SCD2, Liquid Clustering, recuperación con Time Travel y seguridad por fila/columna en Unity Catalog.
5. **Job Gobernado End-to-End (Lakeflow + Seguridad + KPIs):** Ejecuta el workflow `job_erp_lakeflow_governed` en Serverless Compute para correr `pl_erp_medallion_lakeflow` (`notebooks/07_lakeflow_dlt/pipeline/`), aplicar automáticamente las reglas de seguridad de Unity Catalog (`05_dlt_unity_catalog_security.ipynb`) y materializar los KPIs con Window Functions en Gold (`08_window_functions/01_gold_analytical_kpis.ipynb`).

