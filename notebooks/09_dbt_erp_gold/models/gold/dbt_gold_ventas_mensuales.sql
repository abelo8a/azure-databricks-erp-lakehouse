WITH ventas_base AS (
    SELECT
        DATE_FORMAT(fecha_venta, 'yyyy-MM') AS periodo_mes,
        COUNT(DISTINCT id_venta) AS total_transacciones,
        ROUND(SUM(total_venta), 2) AS ingresos_totales
    FROM {{ source('erp_silver', 'dlt_fact_ventas') }}
    GROUP BY DATE_FORMAT(fecha_venta, 'yyyy-MM')
),

metricas_ventana AS (
    SELECT
        periodo_mes,
        total_transacciones,
        ingresos_totales,
        LAG(ingresos_totales) OVER (ORDER BY periodo_mes) AS ingresos_mes_anterior,
        ROUND(
            ((ingresos_totales - LAG(ingresos_totales) OVER (ORDER BY periodo_mes))
            / NULLIF(LAG(ingresos_totales) OVER (ORDER BY periodo_mes), 0)) * 100,
            2
        ) AS crecimiento_mom_pct,
        ROUND(
            SUM(ingresos_totales) OVER (ORDER BY periodo_mes ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW),
            2
        ) AS ingresos_acumulados
    FROM ventas_base
)

SELECT * FROM metricas_ventana
ORDER BY periodo_mes
