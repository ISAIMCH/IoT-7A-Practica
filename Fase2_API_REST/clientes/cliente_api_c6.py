# cliente_api_c6.py - Consume la API de la ESP32-C6 (version sin sensores)
import requests, time

BASE = "http://192.168.137.80"  # <-- la IP de TU placa

# GET: leer sensores y procesar el JSON como diccionario
r = requests.get(BASE + "/api/sensores", timeout=5)
print("Codigo:", r.status_code)        # esperado: 200
datos = r.json()
print("Temperatura (chip):", datos["temperatura_c"], "C")
print("Senal Wi-Fi:", datos["rssi_dbm"], "dBm")
print("Boton BOOT presionado:", datos["boton_boot"])

# POST: actuar sobre el LED
r = requests.post(BASE + "/api/led", json={"led": True}, timeout=5)
print("LED:", r.status_code, r.json())

# P5: historial guardado en la ESP32 (hasta 10 lecturas)
r = requests.get(BASE + "/api/historial", timeout=5)
print("\nHistorial (codigo", r.status_code, "):")
for h in r.json()["historial"]:
    print("  t={uptime_s}s  temp={temperatura_c}C  rssi={rssi_dbm}dBm  boton={boton_boot}".format(**h))

# Monitoreo: 5 lecturas, una cada 5 segundos
print("\nMonitoreo:")
for i in range(5):
    d = requests.get(BASE + "/api/sensores", timeout=5).json()
    print(i, d["temperatura_c"], "C |", d["rssi_dbm"], "dBm | boton:", d["boton_boot"])
    time.sleep(5)
