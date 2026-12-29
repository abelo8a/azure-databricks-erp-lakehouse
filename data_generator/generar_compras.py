import csv
import random
from datetime import datetime, timedelta

# Catálogos compartidos (Costos base iguales al inventario)
PRODUCTOS = [
    ("SKU-1001", "Laptop Dell Latitude 5440", "Computo", 18500.00),
    ("SKU-1002", "Monitor HP 24 Pulgadas IPS", "Perifericos", 3200.00),
    ("SKU-1003", "Teclado Mecanico Logitech MX", "Perifericos", 1850.00),
    ("SKU-1004", "Mouse Inalambrico Logitech G305", "Perifericos", 850.00),
    ("SKU-1005", "Impresora Laser Brother HL-L2350DW", "Impresion", 4100.00),
    ("SKU-1006", "Router Cisco RV340 Dual WAN", "Redes", 6800.00),
    ("SKU-1007", "Switch TP-Link 24 Puertos Gigabit", "Redes", 2900.00),
    ("SKU-1008", "Disco SSD Samsung 1TB NVMe", "Almacenamiento", 1650.00),
    ("SKU-1009", "Memoria RAM Kingston 16GB DDR4", "Componentes", 950.00),
    ("SKU-1010", "Servidor Dell PowerEdge T150", "Servidores", 34000.00),
    ("SKU-1011", "No-Break APC Back-UPS 1500VA", "Energia", 3750.00),
    ("SKU-1012", "Camara Web Logitech C920 HD", "Perifericos", 1450.00),
    ("SKU-1013", "Audifonos Jabra Evolve2 40", "Audio", 2100.00),
    ("SKU-1014", "Tablet Samsung Galaxy Tab S9", "Moviles", 13500.00),
    ("SKU-1015", "Escaner Fujitsu ScanSnap iX1600", "Impresion", 8900.00),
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

# Proveedores reales de tecnologia / mayoristas
PROVEEDORES = [
    ("SUP-001", "Grupo Industrial Alfa", "Manufactura"),
    ("SUP-002", "DHL Supply Chain México", "Logística"),
    ("SUP-003", "Ternium México", "Acero y Materiales"),
    ("SUP-004", "Siemens México", "Automatización"),
    ("SUP-005", "Schneider Electric México", "Equipamiento"),
    ("SUP-006", "Bosch Rexroth México", "Componentes Industriales"),
    ("SUP-007", "Honeywell México", "Sensores y Control"),
    # Nuevos proveedores agregados en Enero 2027 (202701)
    ("SUP-008", "Mercedez Benz", "Tecnología Industrial"),
    ("SUP-009", "Nissan", "Tecnología Industrial"),
    ("SUP-010", "Jatco", "Tecnología Industrial"),
]

OUTPUT_DIR = "/Volumes/workspace/landing/raw_csv_files"

NUM_FILAS = 1000
ANIO = 2027
MES = 1
NOMBRE_ARCHIVO = f"{OUTPUT_DIR}/compras_{ANIO}{MES:02d}.csv"

def fecha_aleatoria(anio, mes):
    inicio = datetime(anio, mes, 1)
    if mes == 12:
        fin = datetime(anio + 1, 1, 1) - timedelta(days=1)
    else:
        fin = datetime(anio, mes + 1, 1) - timedelta(days=1)
    dias_entre = (fin - inicio).days
    return (inicio + timedelta(days=random.randint(0, dias_entre))).strftime("%Y-%m-%d")

encabezados = [
    "id_orden_compra", "fecha_compra", "codigo_almacen_destino", "nombre_almacen",
    "id_proveedor", "razon_social_proveedor", "tipo_proveedor",
    "sku_producto", "nombre_producto", "categoria",
    "cantidad_comprada", "costo_unitario_compra", "total_compra", "estatus_recepcion"
]

with open(NOMBRE_ARCHIVO, mode="w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(encabezados)
    
    for i in range(1, NUM_FILAS + 1):
        sku, prod_nombre, categoria, costo_base = random.choice(PRODUCTOS)
        alm_cod, alm_nombre, _ = random.choice(ALMACENES)
        prov_id, prov_nombre, prov_tipo = random.choice(PROVEEDORES)
        fecha = fecha_aleatoria(ANIO, MES)
        
        cantidad = random.randint(10, 100)
        costo_unit = round(costo_base * random.uniform(0.92, 1.03), 2)
        total = round(cantidad * costo_unit, 2)
        estatus = random.choices(["Recibida", "En Transito", "Pendiente"], weights=[75, 15, 10])[0]
        
        writer.writerow([
            f"OC-{ANIO}{MES:02d}-{i:05d}", fecha, alm_cod, alm_nombre,
            prov_id, prov_nombre, prov_tipo,
            sku, prod_nombre, categoria,
            cantidad, costo_unit, total, estatus
        ])

print(f"Archivo generado exitosamente: {NOMBRE_ARCHIVO} con {NUM_FILAS} filas.")
