# Guía de Configuración: Modelado Gold y Calidad de Datos con dbt Core (`dbt-databricks`)

Este instructivo detalla cómo configurar **dbt Core** localmente para transformar tablas de `workspace.silver` hacia `workspace.gold`, ejecutar pruebas automatizadas de calidad y generar documentación interactiva con linaje de datos.

---

## 1. Prerrequisitos en Databricks

1. **SQL Warehouse (Serverless):**
   * En Databricks UI, ve a **SQL Warehouses** ➔ inicia tu **Serverless Starter Warehouse** hasta que muestre estado **Running**.
   * Abre la pestaña **Connection details** y copia:
     * **Server hostname** (`DATABRICKS_HOST`)
     * **HTTP path** (`DATABRICKS_HTTP_PATH`)
   * **Workspace ID (`?o=`):** Copia el identificador numérico de tu workspace desde la URL del navegador (`?o=XXXXXXXXXXXX`). En entornos multi-tenant (*Databricks Free Edition*), debes anexarlo al final de `DATABRICKS_HTTP_PATH` (ej. `/sql/1.0/warehouses/c71c6b52556fa07c?o=7474658183081693`).
2. **Personal Access Token (PAT):**
   * Ve a tu perfil (esquina superior derecha) ➔ **Settings** ➔ **Developer** ➔ **Access tokens** ➔ **Generate new token**.
   * Selecciona el perfil **BI Tools** (asigna el scope `all-apis` automáticamente), genera el token y guárdalo como `DATABRICKS_TOKEN`.

---

## 2. Instalación Local del Entorno Virtual (Windows Git Bash / Python)

Desde la terminal en la raíz del repositorio `azure-databricks-erp-lakehouse`:

```bash
# 1. Crear entorno virtual dedicado
python -m venv ~/.venvs/dbt_erp

# 2. Activar el entorno virtual (Git Bash en Windows)
source ~/.venvs/dbt_erp/Scripts/activate

# 3. Instalar adaptador oficial de dbt para Databricks
python -m pip install --upgrade pip
pip install dbt-databricks
```

---

## 3. Configuración de Perfil y Variables de Entorno

1. Copia la plantilla del perfil hacia tu carpeta de usuario (fuera del repositorio Git):
   ```bash
   mkdir -p ~/.dbt
   cp notebooks/09_dbt_erp_gold/profiles.yml.example ~/.dbt/profiles.yml
   ```
2. Exporta tus credenciales en la sesión de terminal (incluyendo `MSYS_NO_PATHCONV=1` en Windows Git Bash para evitar que convierta `/sql/...` en una ruta local de Windows):
   ```bash
   export MSYS_NO_PATHCONV=1
   export DATABRICKS_HOST="https://databricks.com"
   export DATABRICKS_HTTP_PATH="/sql/1.0/warehouses/xxxxxxxxxxxxxxxx?o=XXXXXXXXXXXXXXXX"
   export DATABRICKS_TOKEN="dapi..."
   ```

---

## 4. Ejecución, Pruebas y Documentación

Entra a la carpeta del proyecto dbt y ejecuta el flujo completo:

```bash
cd notebooks/09_dbt_erp_gold

# 1. Validar conexión con Unity Catalog y SQL Warehouse
dbt debug

# 2. Materializar tablas Gold en workspace.gold (dbt_gold_ventas_mensuales y dbt_gold_clientes_top)
dbt run

# 3. Ejecutar las 6 pruebas de unicidad y nulidad definidas en schema.yml
dbt test

# 4. Generar documentación y grafo de linaje (DAG)
dbt docs generate
dbt docs serve --port 8080
```

> **Aislamiento de capas:** Todos los modelos generados por dbt utilizan el prefijo `dbt_gold_*` para convivir sin conflictos junto a las tablas creadas por Lakeflow (`dlt_gold_*`) y los notebooks analíticos (`gold_*`).
