# ============================================================================
#  prueba_p5.py — Prueba negativa de seguridad (P5)
#  Práctica: ESP32 a AWS IoT Core con MQTT sobre mTLS
# ----------------------------------------------------------------------------
#  Usa el MISMO certificado válido de tu Thing e intenta dos cosas que la
#  política (politica_aws_iot.json) NO permite:
#
#    Prueba A: conectar con un Client ID ajeno ("Invasor").
#              Regla que lo impide: iot:Connect solo sobre
#              client/${iot:Connection.Thing.ThingName}
#
#    Prueba B: conectar bien (Client ID = tu Thing) y publicar en el topic
#              de telemetría de OTRO equipo.
#              Regla que lo impide: iot:Publish solo sobre
#              topic/esp32/${iot:Connection.Thing.ThingName}/telemetria
#
#  Toma la configuración (endpoint, Thing y rutas) de cliente_aws.py.
#  Ejecuta desde esta carpeta:   python prueba_p5.py
#
#  Nota: la Prueba B usa tu Client ID, así que la ESP32 se desconecta unos
#  segundos y se reconecta sola al terminar (regla "un Client ID, una sesión").
# ============================================================================

import ssl
import threading

import paho.mqtt.client as mqtt

from cliente_aws import ENDPOINT, THING_NAME, RUTA_CA, RUTA_CERT, RUTA_CLAVE

CLIENT_ID_INVASOR = "Invasor"
TOPIC_AJENO = "esp32/ESP32_Mesa_01/telemetria"   # Topic de OTRO equipo
ESPERA_S = 10


def crear_cliente(client_id):
    if hasattr(mqtt, "CallbackAPIVersion"):  # paho-mqtt 2.x
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                        client_id=client_id, protocol=mqtt.MQTTv311)
    else:                                    # paho-mqtt 1.x
        c = mqtt.Client(client_id=client_id, protocol=mqtt.MQTTv311)
    c.tls_set(ca_certs=RUTA_CA, certfile=RUTA_CERT, keyfile=RUTA_CLAVE,
              tls_version=ssl.PROTOCOL_TLSv1_2)
    c.reconnect_delay_set(min_delay=120, max_delay=120)  # Sin reintentos
    return c


def prueba_a():
    print("=" * 70)
    print(f"PRUEBA A: conectar con Client ID ajeno \"{CLIENT_ID_INVASOR}\"")
    print("=" * 70)
    fin = threading.Event()
    resultado = {"conectado": False}

    def al_conectar(c, u, flags, rc, props=None):
        if rc == 0:
            resultado["conectado"] = True
            print("  CONNACK: conexión ACEPTADA  (¡la política NO está protegiendo!)")
        else:
            print(f"  CONNACK: conexión RECHAZADA, código = {rc}")
        fin.set()

    def al_desconectar(c, u, *args):
        if not fin.is_set():
            print("  AWS cerró la conexión sin aceptarla (no hubo CONNACK de éxito).")
        fin.set()

    c = crear_cliente(CLIENT_ID_INVASOR)
    c.on_connect = al_conectar
    c.on_disconnect = al_desconectar
    try:
        c.connect(ENDPOINT, 8883, 60)
        c.loop_start()
        fin.wait(ESPERA_S)
        c.loop_stop()
        c.disconnect()
    except Exception as e:
        print(f"  Conexión rechazada: {e}")

    if resultado["conectado"]:
        print("  RESULTADO: FALLA la prueba (AWS aceptó un Client ID ajeno).")
    else:
        print("  RESULTADO: AWS RECHAZÓ la conexión.  ✔")
        print("  Regla: \"ConectarSoloConSuNombre\" -> Action iot:Connect,")
        print("         Resource arn:aws:iot:*:*:client/${iot:Connection.Thing.ThingName}")
        print(f"         \"{CLIENT_ID_INVASOR}\" no es el nombre del Thing dueño del certificado.")
    print()


def prueba_b():
    print("=" * 70)
    print(f"PRUEBA B: conectar como \"{THING_NAME}\" y publicar en topic ajeno")
    print(f"          {TOPIC_AJENO}")
    print("=" * 70)
    fin = threading.Event()
    estado = {"puback": False, "desconectado": False}

    def al_conectar(c, u, flags, rc, props=None):
        if rc != 0:
            print(f"  No se pudo conectar (rc={rc}); la prueba B no es válida.")
            fin.set()
            return
        print("  CONNACK: conexión aceptada (Client ID correcto).")
        print(f"  Publicando 'mensaje intruso' en {TOPIC_AJENO} con QoS 1 ...")
        c.publish(TOPIC_AJENO, '{"intruso":true}', qos=1)

    def al_publicar(c, u, mid, *args):
        estado["puback"] = True
        print("  PUBACK recibido: AWS ACEPTÓ el mensaje (¡la política NO protege!)")
        fin.set()

    def al_desconectar(c, u, *args):
        estado["desconectado"] = True
        print("  AWS CERRÓ la sesión inmediatamente después de la publicación.")
        fin.set()

    c = crear_cliente(THING_NAME)
    c.on_connect = al_conectar
    c.on_publish = al_publicar
    c.on_disconnect = al_desconectar
    c.connect(ENDPOINT, 8883, 60)
    c.loop_start()
    fin.wait(ESPERA_S)
    c.loop_stop()
    c.disconnect()

    if estado["desconectado"] and not estado["puback"]:
        print("  RESULTADO: AWS BLOQUEÓ la publicación y cortó la sesión.  ✔")
        print("  Regla: \"PublicarSoloSuTelemetria\" -> Action iot:Publish,")
        print("         Resource arn:aws:iot:*:*:topic/esp32/${iot:Connection.Thing.ThingName}/telemetria")
        print(f"         Solo se permite esp32/{THING_NAME}/telemetria, no el de otro equipo.")
    else:
        print("  RESULTADO: no concluyente / FALLA (revisa la salida de arriba).")
    print()


if __name__ == "__main__":
    prueba_a()
    prueba_b()
    print("Listo. La ESP32 se reconecta sola en unos segundos.")
