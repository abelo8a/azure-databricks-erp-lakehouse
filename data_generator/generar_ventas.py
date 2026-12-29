import csv
import random
from datetime import datetime, timedelta

# Catálogos compartidos
PRODUCTOS = [
    ("SKU-1001", "Laptop Dell Latitude 5440", "Computo", 24500.00),
    ("SKU-1002", "Monitor HP 24 Pulgadas IPS", "Perifericos", 4300.00),
    ("SKU-1003", "Teclado Mecanico Logitech MX", "Perifericos", 2500.00),
    ("SKU-1004", "Mouse Inalambrico Logitech G305", "Perifericos", 1200.00),
    ("SKU-1005", "Impresora Laser Brother HL-L2350DW", "Impresion", 5600.00),
    ("SKU-1006", "Router Cisco RV340 Dual WAN", "Redes", 9200.00),
    ("SKU-1007", "Switch TP-Link 24 Puertos Gigabit", "Redes", 3950.00),
    ("SKU-1008", "Disco SSD Samsung 1TB NVMe", "Almacenamiento", 2300.00),
    ("SKU-1009", "Memoria RAM Kingston 16GB DDR4", "Componentes", 1350.00),
    ("SKU-1010", "Servidor Dell PowerEdge T150", "Servidores", 45500.00),
    ("SKU-1011", "No-Break APC Back-UPS 1500VA", "Energia", 5100.00),
    ("SKU-1012", "Camara Web Logitech C920 HD", "Perifericos", 2050.00),
    ("SKU-1013", "Audifonos Jabra Evolve2 40", "Audio", 2900.00),
    ("SKU-1014", "Tablet Samsung Galaxy Tab S9", "Moviles", 17900.00),
    ("SKU-1015", "Escaner Fujitsu ScanSnap iX1600", "Impresion", 11800.00),
        # Nuevos productos agregados en Diciembre 2026
    ("SKU-1016", "Monitor Curvo Samsung 32 Pulgadas", "Perifericos", 6200.00), 
    ("SKU-1017", "Firewall Fortinet FortiGate 60F", "Redes", 21500.00),     
        # Nuevos productos agregados en Enero 2027
    ("SKU-1018", "Docking Station Dell WD19S USB-C", "Perifericos", 4800.00),
    ("SKU-1019", "Access Point Ubiquiti UniFi U6 Pro", "Redes", 4150.00),
    ("SKU-1020", "NAS Synology DiskStation DS224+", "Almacenamiento", 8900.00),
]

ALMACENES = [
    ("ALM-AGS", "CEDIS Aguascalientes", "Aguascalientes"),
    ("ALM-MTY", "CEDIS Monterrey Norte", "Nuevo Leon"),
    ("ALM-CDMX", "CEDIS Vallejo CDMX", "Ciudad de Mexico"),
    ("ALM-GDL", "CEDIS Guadalajara Sur", "Jalisco"),
    ("ALM-QRO", "CEDIS Queretaro Bajio", "Queretaro"),
        # Nuevos almacenes agregados en Diciembre 2026
    ("ALM-TIJ", "CEDIS Tijuana Frontera", "Baja California"),
    ("ALM-MER", "CEDIS Merida Sureste", "Yucatan"),
    # Nuevos almacenes agregados en Enero 2027
    ("ALM-PUE", "CEDIS Puebla Centro-Sur", "Puebla"),
    ("ALM-SLP", "CEDIS San Luis Potosi", "San Luis Potosi"),

]

# Empresas reales como clientes B2B (alineadas con dlt_dim_clientes_scd2)
CLIENTES = [
    ("CUST-001", "Grupo Bimbo S.A.B. de C.V.", "Enterprise"),
    ("CUST-002", "FEMSA Comercio", "Enterprise"),
    ("CUST-003", "Cemex S.A.B. de C.V.", "Enterprise"),
    ("CUST-004", "Softtek", "Enterprise"),
    ("CUST-005", "Mercado Libre México", "Enterprise"),
    ("CUST-006", "Alsea S.A.B. de C.V.", "Corporate"),
    ("CUST-007", "Grupo Modelo", "Enterprise"),
    ("CUST-008", "Liverpool México", "Corporate"),
    # Nuevos clientes agregados en Enero 2027 (202701)
    ("CUST-009", "Pepsi", "Corporate"),
    ("CUST-010", "Cocacola", "Enterprise"),
    ("CUST-011", "Corona", "Enterprise"),
]

OUTPUT_DIR = "/Volumes/workspace/landing/raw_csv_files"

NUM_FILAS = 1000
ANIO = 2027
MES = 1
NOMBRE_ARCHIVO = f"{OUTPUT_DIR}/ventas_{ANIO}{MES:02d}.csv"

def fecha_aleatoria(anio, mes):
    inicio = datetime(anio, mes, 1)
    if mes == 12:
        fin = datetime(anio + 1, 1, 1) - timedelta(days=1)
    else:
        fin = datetime(anio, mes + 1, 1) - timedelta(days=1)
    dias_entre = (fin - inicio).days
    return (inicio + timedelta(days=random.randint(0, dias_entre))).strftime("%Y-%m-%d")

encabezados = [
    "id_venta", "fecha_venta", "codigo_almacen", "nombre_almacen",
    "id_cliente", "razon_social_cliente", "sector_cliente",
    "sku_producto", "nombre_producto", "categoria",
    "cantidad_vendida", "precio_unitario_venta", "descuento_pct", "total_venta", "estatus_orden"
]

with open(NOMBRE_ARCHIVO, mode="w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(encabezados)
    
    for i in range(1, NUM_FILAS + 1):
        sku, prod_nombre, categoria, precio_lista = random.choice(PRODUCTOS)
        alm_cod, alm_nombre, _ = random.choice(ALMACENES)
        cli_id, cli_nombre, cli_sector = random.choice(CLIENTES)
        fecha = fecha_aleatoria(ANIO, MES)
        
        cantidad = random.randint(1, 40)
        descuento = random.choice([0.0, 0.0, 0.05, 0.10, 0.15])
        precio_final = round(precio_lista * (1 - descuento), 2)
        total = round(cantidad * precio_final, 2)
        estatus = random.choices(["Completada", "Enviada", "Cancelada"], weights=[80, 15, 5])[0]
        
        writer.writerow([
            f"VTA-{ANIO}{MES:02d}-{i:05d}", fecha, alm_cod, alm_nombre,
            cli_id, cli_nombre, cli_sector,
            sku, prod_nombre, categoria,
            cantidad, precio_final, descuento, total, estatus
        ])

print(f"Archivo generado exitosamente: {NOMBRE_ARCHIVO} con {NUM_FILAS} filas.")
