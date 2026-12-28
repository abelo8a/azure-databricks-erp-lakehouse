# Guía de Configuración: CI/CD con Databricks Asset Bundles y GitHub Actions (Módulo 10)

Este instructivo detalla cómo automatizar la validación de infraestructura, las pruebas de calidad de datos (`dbt test`) y el despliegue continuo (`dev` ➔ `prod`) utilizando **Databricks Asset Bundles (DABs)** y **GitHub Actions**.

---

## 1. Configurar Secretos en GitHub Repository

Para que GitHub Actions se autentique de forma segura contra tu workspace de Databricks sin exponer credenciales en el código:

1. Abre tu repositorio en GitHub ➔ pestaña **Settings**.
2. En el menú lateral izquierdo, ve a **Secrets and variables** ➔ **Actions**.
3. Haz clic en **New repository secret** y crea los siguientes **3 secretos**:
   * **`DATABRICKS_HOST`:** URL completa de tu workspace con `https://` (ej. `https://databricks.com`).
   * **`DATABRICKS_TOKEN`:** Tu Personal Access Token (`dapi...`) generado en Databricks (**Settings ➔ Developer ➔ Access tokens**).
   * **`DATABRICKS_HTTP_PATH`:** Ruta HTTP del SQL Warehouse incluyendo el parámetro `?o=<workspace_id>` (ej. `/sql/1.0/warehouses/c71c6b52556fa07c?o=7474658183081693`).

---

## 2. Validación Local con Databricks CLI (Opcional)

Antes de subir cambios a GitHub, puedes validar `databricks.yml` desde tu terminal local:

```bash
# Instalar o verificar versión de Databricks CLI (v0.218+)
databricks --version

# Validar sintaxis y recursos del bundle en modo dev
export DATABRICKS_HOST="https://databricks.com"
export DATABRICKS_TOKEN="dapi..."
databricks bundle validate -t dev
```

---

## 3. Flujo Automatizado en GitHub Actions

Al hacer `git push` a la rama `main` (o abrir un Pull Request):
1. **Validación de Infraestructura (`databricks bundle validate`):** Verifica que `databricks.yml` y las rutas de los notebooks sean válidas.
2. **Calidad de Datos (`dbt test`):** Conecta al SQL Warehouse Serverless y ejecuta las 6 pruebas de unicidad y nulidad sobre `workspace.gold`. Si alguna prueba falla, el despliegue se detiene automáticamente.
3. **Despliegue Continuo (`databricks bundle deploy -t prod`):** Crea o actualiza automáticamente en Databricks el pipeline `[prod] pl_erp_medallion_lakeflow` y el workflow `[prod] job_erp_lakeflow_governed`.

---

## 4. Supervisión en GitHub UI

1. Ve a la pestaña **Actions** de tu repositorio en GitHub.
2. Selecciona la ejecución del workflow **CI/CD Databricks Asset Bundles & dbt**.
3. Verifica que los dos jobs (**Validate Bundle & Run dbt Quality Tests** y **Deploy Databricks Asset Bundle**) finalicen con marca verde (`✓`).
