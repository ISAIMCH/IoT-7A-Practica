# cliente_retos.py - Pruebas de los retos opcionales
# Uso: python cliente_retos.py
#
#   Reto 1 (LED integrado RGB de la ESP32-C6, GPIO 8):
#     GET  /led          -> estado actual        (2.05 Content)
#     POST /led "ON"     -> LED verde encendido  (2.04 Changed)
#     POST /led "OFF"    -> LED apagado          (2.04 Changed)
#     POST /led "BLINK"  -> orden inválida       (4.00 Bad Request)
#   Reto 2 (sensor de temperatura interno del chip):
#     GET  /sensor x5    -> lecturas reales con temperatureRead()
import asyncio
from aiocoap import Context, Message, GET, POST

IP_ESP32 = "192.168.137.39"        # <-- la IP de TU placa
PAUSA = 3                          # segundos para observar el LED


async def pedir(contexto, metodo, ruta, payload=b""):
    peticion = Message(code=metodo, uri=f"coap://{IP_ESP32}/{ruta}",
                       payload=payload)
    r = await contexto.request(peticion).response
    nombre = "GET " if metodo == GET else "POST"
    extra = f' "{payload.decode()}"' if payload else ""
    print(f"{nombre} /{ruta}{extra:<9} -> {str(r.code):<16} {r.payload.decode()}")
    return r


async def main():
    contexto = await Context.create_client_context()

    print("=== RETO 1: LED integrado ===")
    await pedir(contexto, GET, "led")
    await pedir(contexto, POST, "led", b"ON")
    print(f"   (mira la placa: el LED debe estar VERDE, {PAUSA} s)")
    await asyncio.sleep(PAUSA)
    await pedir(contexto, GET, "led")
    await pedir(contexto, POST, "led", b"OFF")
    print(f"   (mira la placa: el LED debe estar APAGADO, {PAUSA} s)")
    await asyncio.sleep(PAUSA)
    await pedir(contexto, POST, "led", b"BLINK")
    await pedir(contexto, GET, "led")

    print("\n=== RETO 2: sensor interno ===")
    for _ in range(5):
        await pedir(contexto, GET, "sensor")
        await asyncio.sleep(1)

    await contexto.shutdown()


asyncio.run(main())
