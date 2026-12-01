# cliente_coap2.py - Cliente CoAP con las 4 pruebas de la práctica
# Uso: python cliente_coap2.py
# Instalación: pip install aiocoap
#
#   P1: GET  /sensor       -> esperado 2.05 Content, "Temp: XX.X C"
#   P2: POST /led  "ON"    -> esperado "Estado: OK..." (y en el Monitor
#                             Serie de la ESP32: "Payload recibido: ON")
#   P3: GET  /temperatura  -> esperado 4.04 Not Found (ruta no registrada)
#   P4: GET  /sensor x5    -> esperado 5 temperaturas entre 25.4 y 30.3 C
#
# Además de la respuesta, se imprimen los campos del mensaje CoAP
# (tipo, código, Message ID, Token y tamaño en bytes) para el análisis.
import asyncio
import socket
import time
from aiocoap import Context, Message, GET, POST

IP_ESP32 = "192.168.137.39"        # <-- la IP de TU placa


def tamano(resp):
    """Bytes del mensaje CoAP: cabecera fija (4) + Token + opciones
    + marcador 0xFF y payload (solo si hay payload).
    APROXIMADO: aiocoap vuelve a codificar las opciones en su forma
    mínima. CoAPSimple manda Content-Format=0 en 3 bytes (c2 00 00)
    y aiocoap lo cuenta como 1, así que el tamaño real en la red es
    2 bytes mayor. El valor exacto se ve en Wireshark."""
    total = 4 + len(resp.token) + len(resp.opt.encode())
    if resp.payload:
        total += 1 + len(resp.payload)
    return total


def detalles(resp):
    """Devuelve una línea con los campos del mensaje CoAP de respuesta."""
    return (f"   tipo={resp.mtype.name}  código={resp.code}  "
            f"MID=0x{resp.mid:04X}  token={resp.token.hex() or '(vacío)'}  "
            f"tamaño≈{tamano(resp)} bytes")


async def pedir(contexto, metodo, ruta, payload=b""):
    """Envía una petición, mide el tiempo y devuelve (respuesta, segundos)."""
    peticion = Message(code=metodo, uri=f"coap://{IP_ESP32}/{ruta}",
                       payload=payload)
    t0 = time.perf_counter()
    respuesta = await contexto.request(peticion).response
    return respuesta, time.perf_counter() - t0


def p3_manual():
    """GET /temperatura armado byte por byte (sin Token)."""
    ruta = b"temperatura"                       # 11 bytes
    # Cabecera: 0x40 = Ver 1, tipo CON, TKL 0 | 0x01 = GET | MID 0x0303
    # Opción Uri-Path (número 11): delta 11, longitud 11 -> 0xBB
    peticion = bytes([0x40, 0x01, 0x03, 0x03, 0xBB]) + ruta
    tipos = ["CON", "NON", "ACK", "RST"]
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(3)
        for intento in range(1, 6):             # reintentos, como un CON
            t0 = time.perf_counter()
            s.sendto(peticion, (IP_ESP32, 5683))
            try:
                datos, _ = s.recvfrom(1024)
            except socket.timeout:
                print(f"   intento {intento}: sin respuesta, reintentando")
                continue
            t = time.perf_counter() - t0
            clase, detalle = datos[1] >> 5, datos[1] & 0x1F
            mid = (datos[2] << 8) | datos[3]
            print(f"Código: {clase}.{detalle:02d}"
                  f"{' Not Found' if (clase, detalle) == (4, 4) else ''}"
                  f"   ({t:.2f} s)")
            print(f"   tipo={tipos[(datos[0] >> 4) & 0x3]}  MID=0x{mid:04X}  "
                  f"token=(vacío)  tamaño={len(datos)} bytes  "
                  f"bytes={datos.hex(' ')}")
            return
        print("   Sin respuesta tras 5 intentos")


async def main():
    contexto = await Context.create_client_context()

    # --- P1: GET /sensor -----------------------------------------
    print("=== P1: GET /sensor ===")
    r, t = await pedir(contexto, GET, "sensor")
    print(f"Código: {r.code}   Payload: {r.payload.decode()}   ({t:.2f} s)")
    print(detalles(r))

    # --- P2: POST /led con payload ON ----------------------------
    print("\n=== P2: POST /led  payload=ON ===")
    r, t = await pedir(contexto, POST, "led", b"ON")
    print(f"Código: {r.code}   Payload: {r.payload.decode()}   ({t:.2f} s)")
    print(detalles(r))
    print("   -> Revisa el Monitor Serie: debe decir 'Payload recibido: ON'")

    # --- P3: GET a una ruta inexistente --------------------------
    # La ruta "temperatura" no se registró con coap.server() en
    # setup(), así que el servidor responde 4.04 Not Found.
    # OJO: CoAPSimple responde el 4.04 SIN devolver el Token
    # (coap-simple.cpp, sendResponse(..., NULL, 0)). aiocoap siempre
    # manda Token y descartaría esa respuesta, así que aquí armamos
    # la petición a mano, sin Token, con un socket UDP.
    print("\n=== P3: GET /temperatura (ruta inexistente) ===")
    p3_manual()

    # --- P4: repetir P1 cinco veces ------------------------------
    print("\n=== P4: GET /sensor x5 ===")
    print(f"{'#':<3}{'Temperatura':<16}{'MID':<9}{'Tiempo'}")
    for i in range(1, 6):
        r, t = await pedir(contexto, GET, "sensor")
        print(f"{i:<3}{r.payload.decode():<16}0x{r.mid:04X}   {t:.2f} s")

    await contexto.shutdown()


asyncio.run(main())
