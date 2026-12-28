WITH clientes_vigentes AS (
    SELECT
        customer_id,
        segment,
        country,
        city
    FROM {{ source('erp_silver', 'dlt_dim_clientes_scd2') }}
    WHERE __END_AT IS NULL
),

ventas_por_cliente AS (
    SELECT
        c.customer_id,
        COALESCE(c.segment, 'Sin Segmento') AS segment,
        c.country,
        c.city,
        COUNT(DISTINCT v.id_venta) AS total_compras,
        ROUND(SUM(v.total_venta), 2) AS gasto_total
    FROM {{ source('erp_silver', 'dlt_fact_ventas') }} v
    INNER JOIN clientes_vigentes c
        ON v.id_cliente = c.customer_id
    GROUP BY
        c.customer_id,
        c.segment,
        c.country,
        c.city
)

SELECT
    *,
    DENSE_RANK() OVER (PARTITION BY segment ORDER BY gasto_total DESC) AS ranking_en_segmento,
    ROUND(
        (gasto_total / NULLIF(SUM(gasto_total) OVER (PARTITION BY segment), 0)) * 100,
        2
    ) AS participacion_segmento_pct
FROM ventas_por_cliente
