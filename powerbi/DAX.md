# 📐 Documentación de Medidas DAX y Columnas Calculadas

Este documento centraliza las **34 medidas DAX** y columnas calculadas implementadas en el modelo semántico de **ERP Supply Chain & Sales Control Tower**, conectado a la capa Gold de Azure Databricks (`workspace.gold`).

---

## 📁 01. Ventas (9 medidas)

### Ventas Netas
Suma del importe total de ventas válidas, excluyendo órdenes con estatus Cancelada. *(Formato: `\$#,0;-\$#,0;\$#,0`)*
```dax
Ventas Netas = 
CALCULATE(
    SUM('`workspace` `gold` `fact_ventas`'[Total Venta]),
    '`workspace` `gold` `fact_ventas`'[Orden Estatus] <> "Cancelada"
)
```

### Unidades Vendidas
Cantidad total de artículos vendidos en órdenes válidas (no canceladas). *(Formato: `0`)*
```dax
Unidades Vendidas = 
CALCULATE(
    SUM('`workspace` `gold` `fact_ventas`'[Cantidad Vendida]),
    '`workspace` `gold` `fact_ventas`'[Orden Estatus] <> "Cancelada"
)
```

### Total Órdenes Venta
Conteo único de órdenes de venta válidas registradas en el periodo. *(Formato: `0`)*
```dax
Total Órdenes Venta = 
CALCULATE(
    DISTINCTCOUNT('`workspace` `gold` `fact_ventas`'[id_venta]),
    '`workspace` `gold` `fact_ventas`'[Orden Estatus] <> "Cancelada"
)
```

### Ticket Promedio Venta
Ingreso promedio generado por cada orden de venta válida (Ventas Netas / Total Órdenes). *(Formato: `\$#,0.00;-\$#,0.00;\$#,0.00`)*
```dax
Ticket Promedio Venta = 
DIVIDE([Ventas Netas], [Total Órdenes Venta], 0)
```

### Ventas Canceladas
Importe monetario total de las órdenes de venta que fueron canceladas.
```dax
Ventas Canceladas = 
CALCULATE(
    SUM('`workspace` `gold` `fact_ventas`'[Total Venta]),
    '`workspace` `gold` `fact_ventas`'[Orden Estatus] = "Cancelada"
)
```

### % Tasa Cancelación
Porcentaje del monto total vendido que terminó cancelado frente al total bruto cotizado. *(Formato: `0.00%`)*
```dax
% Tasa Cancelación = 
DIVIDE(
    [Ventas Canceladas],
    [Ventas Netas] + [Ventas Canceladas],
    0
)
```

### % Ventas Acumuladas Clientes (Pareto)
Porcentaje acumulado de ingresos ordenados de mayor a menor para identificar el 80/20 de clientes. *(Formato: `0.00%`)*
```dax
% Ventas Acumuladas Clientes (Pareto) = 
VAR VentaActual = [Ventas Netas]
VAR VentasTotales = 
    CALCULATE(
        [Ventas Netas],
        ALLSELECTED('`workspace` `gold` `dim_clientes`'[Cliente])
    )
VAR VentasAcumuladas = 
    SUMX(
        FILTER(
            ALLSELECTED('`workspace` `gold` `dim_clientes`'[Cliente]),
            [Ventas Netas] >= VentaActual
        ),
        [Ventas Netas]
    )
RETURN
DIVIDE(VentasAcumuladas, VentasTotales, 0)
```

### Clasificación Pareto Cliente
Segmenta a los clientes en Clase A (generan el 80% de ventas), Clase B (15% siguiente) y Clase C (5% restante).
```dax
Clasificación Pareto Cliente = 
IF(
    ISINSCOPE('`workspace` `gold` `dim_clientes`'[Cliente]),
    SWITCH(
        TRUE(),
        [% Ventas Acumuladas Clientes (Pareto)] <= 0.80, "A - Vitales (80%)",
        [% Ventas Acumuladas Clientes (Pareto)] <= 0.95, "B - Importantes (15%)",
        "C - Triviales (5%)"
    )
)
```

### % Ventas Acumuladas Producto (Pareto)
Porcentaje acumulado de ingresos ordenados de mayor a menor para identificar el 80/20 de productos. *(Formato: `0.00%`)*
```dax
% Ventas Acumuladas Producto (Pareto) = 
VAR VentaActual = [Ventas Netas]
VAR VentasTotales = CALCULATE([Ventas Netas], ALLSELECTED('`workspace` `gold` `dim_productos`'))
VAR VentasAcumuladas = 
    SUMX(
        FILTER(
            ALLSELECTED('`workspace` `gold` `dim_productos`'),
            [Ventas Netas] >= VentaActual
        ),
        [Ventas Netas]
    )
RETURN
DIVIDE(VentasAcumuladas, VentasTotales, 0)
```
---

## 📁 02. Compras (12 medidas)

### Compras Totales
Importe monetario total de todas las órdenes de compra emitidas a proveedores. *(Formato: `\$#,0;-\$#,0;\$#,0`)*
```dax
Compras Totales = 
SUM('`workspace` `gold` `fact_compras`'[total_compra])
```

### Unidades Compradas
Volumen total de unidades adquiridas en órdenes de compra. *(Formato: `0`)*
```dax
Unidades Compradas = 
SUM('`workspace` `gold` `fact_compras`'[Cantidad Comprada])
```

### Compras Recibidas
Importe total de compras que ya ingresaron físicamente al almacén (`estatus = Recibida`).
```dax
Compras Recibidas = 
CALCULATE(
    SUM('`workspace` `gold` `fact_compras`'[total_compra]),
    '`workspace` `gold` `fact_compras`'[Estatus Recepcion] = "Recibida"
)
```

### Compras en Tránsito o Pendientes
Monto de órdenes de compra aún no recibidas (`En Transito` o `Pendiente`).
```dax
Compras en Tránsito o Pendientes = 
CALCULATE(
    SUM('`workspace` `gold` `fact_compras`'[total_compra]),
    '`workspace` `gold` `fact_compras`'[Estatus Recepcion] IN {"En Transito", "Pendiente"}
)
```

### Costo Promedio Compra
Costo unitario promedio ponderado pagado por producto (`Compras Totales / Unidades Compradas`). *(Formato: `\$#,0.00;-\$#,0.00;\$#,0.00`)*
```dax
Costo Promedio Compra = 
DIVIDE([Compras Totales], [Unidades Compradas], 0)
```

### Costo Compra Mínimo
Precio unitario más bajo registrado en órdenes de compra para el producto seleccionado. *(Formato: `\$#,0.00;-\$#,0.00;\$#,0.00`)*
```dax
Costo Compra Mínimo = 
MIN('`workspace` `gold` `fact_compras`'[Costo Unitario])
```

### Costo Compra Máximo
Precio unitario más alto registrado en órdenes de compra para el producto seleccionado. *(Formato: `\$#,0.00;-\$#,0.00;\$#,0.00`)*
```dax
Costo Compra Máximo = 
MAX('`workspace` `gold` `fact_compras`'[Costo Unitario])
```

### Variación Costo %
Porcentaje de fluctuación entre el costo máximo y mínimo de compra de un producto. *(Formato: `0.00%`)*
```dax
Variación Costo % = 
DIVIDE(
    [Costo Compra Máximo] - [Costo Compra Mínimo],
    [Costo Compra Mínimo],
    0
)
```

### Volatilidad Costo (DesvEst)
Desviación estándar de los costos unitarios de compra; mide qué tanto oscila el precio. *(Formato: `\$#,0.00;-\$#,0.00;\$#,0.00`)*
```dax
Volatilidad Costo (DesvEst) = 
STDEV.P('`workspace` `gold` `fact_compras`'[Costo Unitario])
```

### Costo Mercado Producto
Costo unitario promedio pagado a todos los proveedores por un mismo producto (referencia base). *(Formato: `\$#,0.00;-\$#,0.00;\$#,0.00`)*
```dax
Costo Mercado Producto = 
CALCULATE(
    [Costo Promedio Compra],
    ALL('`workspace` `gold` `dim_proveedores`')
)
```

### Ahorro vs Mercado ($)
Dinero ahorrado (si es positivo) o sobrecosto pagado (si es negativo) por cada proveedor frente al promedio del mercado. *(Formato: `\$#,0.00;-\$#,0.00;\$#,0.00`)*
```dax
Ahorro vs Mercado ($) = 
SUMX(
    CROSSJOIN(
        VALUES('`workspace` `gold` `dim_proveedores`'[id_proveedor]),
        VALUES('`workspace` `gold` `dim_productos`'[sku_producto])
    ),
    VAR CostoProv = [Costo Promedio Compra]
    VAR CostoMerc = [Costo Mercado Producto]
    VAR Unidades = [Unidades Compradas]
    RETURN
    IF(
        NOT ISBLANK(CostoProv) && Unidades > 0,
        (CostoMerc - CostoProv) * Unidades,
        0
    )
)
```

### Índice Ahorro Proveedor %
Porcentaje de ahorro o sobrecosto que representa un proveedor respecto al total comprado con él. *(Formato: `0.00%`)*
```dax
Índice Ahorro Proveedor % = 
DIVIDE([Ahorro vs Mercado (\$)], [Compras Totales], 0)
```
---

## 📁 03. Inventario (7 medidas)

### Stock Promedio
Existencia física promedio disponible en almacén a lo largo de los cortes del periodo.
```dax
Stock Promedio = 
AVERAGE('`workspace` `gold` `fact_inventario`'[stock_disponible])
```

### Valor Inventario Promedio
Valor monetario promedio del inventario almacenado en el periodo seleccionado.
```dax
Valor Inventario Promedio = 
AVERAGE('`workspace` `gold` `fact_inventario`'[valor_total_inventario])
```

### Alertas Bajo Stock
Cantidad de registros donde el stock disponible cayó por debajo del stock mínimo establecido. *(Formato: `0`)*
```dax
Alertas Bajo Stock = 
SUM('`workspace` `gold` `fact_inventario`'[flag_bajo_stock])
```

### % Registros Bajo Stock
Porcentaje de cortes de inventario que presentaron nivel crítico por debajo del mínimo. *(Formato: `0.00%`)*
```dax
% Registros Bajo Stock = 
DIVIDE([Alertas Bajo Stock], COUNTROWS('`workspace` `gold` `fact_inventario`'), 0)
```

### Índice Rotación Inventario
Número de veces que se vende y repone el inventario promedio en el periodo (`Unidades Vendidas / Stock Promedio`).
```dax
Índice Rotación Inventario = 
DIVIDE([Unidades Vendidas], [Stock Promedio], 0)
```

### Días de Cobertura Inventario
Días estimados que durará el stock promedio actual al ritmo de venta diaria del periodo.
```dax
Días de Cobertura Inventario = 
VAR DiasPeriodo = DISTINCTCOUNT('`workspace` `gold` `dim_calendario`'[Fecha])
VAR VentaDiariaPromedio = DIVIDE([Unidades Vendidas], DiasPeriodo, 0)
RETURN
DIVIDE([Stock Promedio], VentaDiariaPromedio, 0)
```

### Ranking Rotación por Categoría
Posición del producto dentro de su propia categoría según su velocidad de rotación (`1` = mayor rotación). *(Formato: `0`)*
```dax
Ranking Rotación por Categoría = 
IF(
    ISINSCOPE('`workspace` `gold` `dim_productos`'[Producto]),
    RANKX(
        ALLSELECTED('`workspace` `gold` `dim_productos`'[Producto]),
        [Índice Rotación Inventario],
        ,
        DESC,
        DENSE
    )
)
```

---

## 📁 04. Rentabilidad y Tiempo (6 medidas)

### Flujo Operativo Neto
Diferencia directa entre ingresos por ventas netas y egresos por compras totales en el periodo. *(Formato: `\$#,0.00;-\$#,0.00;\$#,0.00`)*
```dax
Flujo Operativo Neto = 
[Ventas Netas] - [Compras Totales]
```

### Margen Operativo %
Porcentaje que representa el flujo operativo neto sobre las ventas netas. *(Formato: `0.00%`)*
```dax
Margen Operativo % = 
DIVIDE([Flujo Operativo Neto], [Ventas Netas], 0)
```

### Ventas Mes Anterior
Importe de ventas netas correspondiente al mes calendario inmediato anterior. *(Formato: `\$#,0.00;-\$#,0.00;\$#,0.00`)*
```dax
Ventas Mes Anterior = 
CALCULATE(
    [Ventas Netas],
    DATEADD('`workspace` `gold` `dim_calendario`'[Fecha], -1, MONTH)
)
```

### Variación Ventas MoM %
Porcentaje de crecimiento o caída de las ventas netas frente al mes anterior (Month-over-Month). *(Formato: `0.00%`)*
```dax
Variación Ventas MoM % = 
DIVIDE([Ventas Netas] - [Ventas Mes Anterior], [Ventas Mes Anterior], 0)
```

### Utilidad Bruta Real
Ganancia bruta obtenida sobre las unidades vendidas, restando su costo promedio real de compra. *(Formato: `\$#,0.00;-\$#,0.00;\$#,0.00`)*
```dax
Utilidad Bruta Real = 
SUMX(
    '`workspace` `gold` `dim_productos`',
    [Ventas Netas] - ([Unidades Vendidas] * [Costo Promedio Compra])
)
```

### Margen Bruto Real %
Porcentaje de utilidad bruta real sobre las ventas netas del producto. *(Formato: `0.00%`)*
```dax
Margen Bruto Real % = 
DIVIDE([Utilidad Bruta Real], [Ventas Netas], 0)
```

---

## 📅 Columnas Calculadas (`dim_calendario`)

### Nombre Mes
Traducción del número de mes a texto en español, ordenada cronológicamente de enero a diciembre mediante la propiedad *Sort by column* (`Num Mes`).
```dax
Nombre Mes = 
SWITCH(
    [Num Mes],
    1, "Enero",
    2, "Febrero",
    3, "Marzo",
    4, "Abril",
    5, "Mayo",
    6, "Junio",
    7, "Julio",
    8, "Agosto",
    9, "Septiembre",
    10, "Octubre",
    11, "Noviembre",
    12, "Diciembre"
)
```
