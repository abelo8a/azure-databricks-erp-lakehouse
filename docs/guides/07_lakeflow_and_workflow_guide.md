# Guía de Configuración: Lakeflow Declarative Pipelines y Orquestación Híbrida (Módulo 07)

Este instructivo detalla cómo configurar desde cero en la interfaz web de **Databricks (Unity Catalog + Serverless Compute)** el pipeline declarativo **Medallion (`pl_erp_medallion_lakeflow`)** y el workflow orquestado de 3 etapas (**`job_erp_lakeflow_governed`**).

---

## 1. Prerrequisitos

1. **Repositorio sincronizado (Git Folder):**
   * Tener clonado el repositorio `azure-databricks-erp-lakehouse` en tu espacio de trabajo de Databricks (`/Workspace/Users/<tu_usuario>/azure-databricks-erp-lakehouse`).
2. **Estructura en Unity Catalog:**
   * Catálogo `workspace` y esquemas `landing`, `bronze`, `silver` y `gold` creados (`notebooks/00_setup/`).
3. **Archivos fuente en Volumen:**
   * Los archivos CSV mensuales (`202610`, `202611`, `202612`) generados y disponibles en `/Volumes/workspace/landing/raw_csv_files/`.

---

## 2. Parte A: Crear el Lakeflow Declarative Pipeline (`pl_erp_medallion_lakeflow`)

Este pipeline ejecuta de manera declarativa la ingesta con Auto Loader (`Bronze`), historización Auto CDC SCD Type 2 / Type 1 (`Silver`) y vistas materializadas (`Gold`).

### Paso 2.1. Iniciar creación del Pipeline
1. En el menú lateral izquierdo de Databricks, haz clic en **Jobs & Pipelines** (o **Pipelines** / **Data Engineering ➔ Pipelines**).
2. Haz clic en **Create** ➔ **ETL pipeline** (o **Create pipeline**).

### Paso 2.2. Configuración General y Cómputo
1. **Pipeline name:** `pl_erp_medallion_lakeflow`
2. **Product edition / Compute:** Selecciona **Serverless** (recomendado; elimina tiempos de arranque de clúster y ajusta recursos automáticamente).
3. **Pipeline mode:** Selecciona **Triggered** (ejecución bajo demanda o desde el Workflow).

### Paso 2.3. Código Fuente (*Source code*)
En la sección **Source code** (o *Paths*), agrega los **3 notebooks** del pipeline declarativo en el siguiente orden desde tu Git Folder:
1. `.../notebooks/07_lakeflow_dlt/pipeline/01_dlt_bronze_ingest.ipynb`
2. `.../notebooks/07_lakeflow_dlt/pipeline/02_dlt_silver_scd2.ipynb`
3. `.../notebooks/07_lakeflow_dlt/pipeline/03_dlt_gold_aggregates.ipynb`

> **Importante:** No incluyas aquí los notebooks `04_dlt_validation_queries.ipynb` ni `05_dlt_unity_catalog_security.ipynb`, ya que son scripts imperativos de validación y gobernanza que se ejecutan después del pipeline.

### Paso 2.4. Destino en Unity Catalog (*Destination*)
1. **Storage options:** Selecciona **Unity Catalog**.
2. **Catalog:** `workspace`
3. **Target schema:** `bronze` *(Nota: Cada notebook del pipeline especifica explícitamente su esquema destino —`bronze`, `silver` o `gold`— mediante las anotaciones `@dp.table` / `@dp.materialized_view`, utilizando `bronze` como esquema predeterminado del pipeline).*

### Paso 2.5. Validar y Ejecutar
1. Haz clic en **Save** (o **Create**).
2. Haz clic en **Validate** para comprobar la sintaxis y construir el grafo de dependencias (DAG) sin procesar datos.
3. Haz clic en **Start** para ejecutar el pipeline completo *end-to-end* y verificar que todas las tablas `dlt_*` se materialicen en `workspace.bronze`, `workspace.silver` y `workspace.gold`.

![Grafo DAG de Lakeflow Declarative Pipeline](../images/lakeflow_dlt_dag.png)

---

## 3. Parte B: Crear el Workflow Híbrido de 3 Etapas (`job_erp_lakeflow_governed`)

Este Databricks Job encadena el pipeline declarativo con las reglas de gobernanza de Unity Catalog y el cálculo analítico de Window Functions en Gold.

### Paso 3.1. Crear el Job
1. Ve a **Jobs & Pipelines** ➔ **Create** ➔ **Job**.
2. En la parte superior izquierda, renombra el Job a: **`job_erp_lakeflow_governed`**.

### Paso 3.2. Configurar Etapa 1: `run_lakeflow_medallion_pipeline`
1. **Task name:** `run_lakeflow_medallion_pipeline`
2. **Type:** `Pipeline`
3. **Pipeline:** Selecciona **`pl_erp_medallion_lakeflow`** (creado en la Parte A).
4. Haz clic en **Create task**.

### Paso 3.3. Configurar Etapa 2: `apply_unity_catalog_governance`
1. Haz clic en **+ Add task** ➔ **Notebook**.
2. **Task name:** `apply_unity_catalog_governance`
3. **Source:** `Workspace` (o `Git provider`).
4. **Path:** Selecciona `.../notebooks/07_lakeflow_dlt/05_dlt_unity_catalog_security.ipynb`.
5. **Compute:** Selecciona **Serverless**.
6. **Depends on:** Verifica que esté marcado **`run_lakeflow_medallion_pipeline`** (*Run if: All succeeded*).
7. Haz clic en **Create task**.

### Paso 3.4. Configurar Etapa 3: `build_gold_window_kpis`
1. Haz clic en **+ Add task** ➔ **Notebook**.
2. **Task name:** `build_gold_window_kpis`
3. **Source:** `Workspace` (o `Git provider`).
4. **Path:** Selecciona `.../notebooks/08_window_functions/01_gold_analytical_kpis.ipynb`.
5. **Compute:** Selecciona **Serverless**.
6. **Depends on:** Verifica que esté marcado **`apply_unity_catalog_governance`** (*Run if: All succeeded*).
7. Haz clic en **Create task**.

---

## 4. Ejecución y Verificación del Flujo Completo

1. Haz clic en **Run now** en la esquina superior derecha del Job `job_erp_lakeflow_governed`.
2. Supervisa la ejecución secuencial en la pestaña **Runs**:
   * **Etapa 1 (`run_lakeflow_medallion_pipeline`):** Ingiere, limpia, aplica SCD2 y actualiza vistas materializadas.
   * **Etapa 2 (`apply_unity_catalog_governance`):** Aplica/reafirma `ROW FILTER` y `COLUMN MASK` en Unity Catalog sobre las tablas resultantes.
   * **Etapa 3 (`build_gold_window_kpis`):** Calcula y materializa las tablas analíticas `gold_ventas_tendencia_mensual` y `gold_ranking_clientes_segmento`.
3. *(Opcional)* Ejecuta `notebooks/07_lakeflow_dlt/04_dlt_validation_queries.ipynb` para auditar conteos, historización SCD2 y enmascaramiento de datos.

![Orquestación Híbrida de 3 Etapas](../images/job_lakeflow_governed.png)
