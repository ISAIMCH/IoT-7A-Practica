# 📡 Nodo de telemetría seguro con ESP32-C6: CoAP, API REST y AWS IoT Core con mTLS

**Instituto Tecnológico Superior del Occidente del Estado de Hidalgo**
División de Ingeniería en Tecnologías de la Información y Comunicaciones
**Materia:** Internet de las Cosas · **Tema 4:** Integración de plataformas en la nube y seguridad en nodos IoT
**Docente:** Mtro. Saúl Isaí Soto Ortiz · **Semestre:** 7
**Integrantes:** Isai Montaño Chavez, Sebastian Perez Perez, Daniel López González, Rosario Reyes Martinez 

---

## Índice

1. [Introducción](#-1-introducción)
2. [Archivos del repositorio](#-2-archivos-del-repositorio)
3. [Materiales](#-3-materiales)
4. [Marco teórico](#-4-marco-teórico)
5. [Esquema de funcionamiento](#-5-esquema-de-funcionamiento)
6. [Configuración del entorno](#%EF%B8%8F-6-configuración-del-entorno)
7. [Código explicado por secciones](#-7-código-explicado-por-secciones)
8. [Procedimiento de pruebas con evidencias](#-8-procedimiento-de-pruebas-con-evidencias)
9. [Integración y comparativa de las tres fases](#-9-integración-y-comparativa-de-las-tres-fases)
10. [Solución de problemas frecuentes](#%EF%B8%8F-10-solución-de-problemas-frecuentes)
11. [Preguntas de análisis](#-11-preguntas-de-análisis)
12. [Trabajos de mejora](#-12-trabajos-de-mejora)
13. [Conclusiones](#-13-conclusiones)
14. [Referencias](#-14-referencias)

---

## 📖 1. Introducción

En una red IoT, el problema no es solo **medir**: hay que **entregar** el dato a quien lo necesita, de forma **ligera** para que el nodo no agote sus recursos, de forma **estándar** para que cualquier cliente lo entienda, y de forma **segura** para que nadie lo lea ni lo falsifique en el camino.

En este repositorio documentamos cómo un **mismo nodo**, una ESP32-C6, evolucionó a lo largo de los tres laboratorios del Tema 4 hasta convertirse en un nodo de telemetría seguro:

| Fase | Laboratorio | Qué resuelve | Qué le falta |
| :--- | :--- | :--- | :--- |
| **1** | Servidor **CoAP** en red local | Entrega datos con mensajes de unos 20 bytes sobre UDP | No tiene cifrado ni autenticación, y solo funciona en la red local |
| **2** | **API REST** generada por la ESP32 | Datos en JSON que cualquier navegador, `curl` o Python puede consumir | Sigue en texto plano, sin autenticación y sin salir de la red local |
| **3** | **AWS IoT Core** con MQTT sobre **mTLS** | Telemetría cifrada, dispositivo autenticado con certificado X.509 y acceso desde la nube | — |

**Escenario de aplicación.** Imaginamos un nodo instalado en un área de trabajo, como un cuarto de equipos o un invernadero. Reporta temperatura y estado de la red, y recibe órdenes para accionar un actuador, aquí representado por un LED. En la red local, una aplicación o un técnico lo consultan directamente (fases 1 y 2). Cuando hay que supervisarlo desde cualquier lugar, el nodo publica en la nube con su propia identidad criptográfica (fase 3).

> **Adaptación sin material externo.** El equipo no contó con sensores físicos (DHT22, LDR) ni con un LED externo. En las tres fases trabajamos solo con el hardware **integrado en la ESP32-C6**:
> - el **sensor de temperatura interno del chip** (`temperatureRead()`);
> - la **intensidad de la señal Wi-Fi** (`WiFi.RSSI()`);
> - el **botón BOOT** (GPIO 9);
> - el **LED RGB integrado** (GPIO 8, `rgbLedWrite()`).
>
> Esta adaptación no cambia el objetivo de ninguna práctica. Al contrario, comprobamos algo importante: **el contrato de comunicación (recursos, endpoints, topics y JSON) es independiente de la fuente del dato.**

---

## 📁 2. Archivos del repositorio

```
Repo-Nodo-Telemetria-IoT/
├── README.md                     ← este documento
├── .gitignore                    ← impide subir certificados, claves y contraseñas
├── docs/
│   └── Lista_de_cotejo_Tema4.pdf
├── Fase1_CoAP/
│   ├── codigo/
│   │   ├── Servidor_CoAP_ESP32/Servidor_CoAP_ESP32.ino   ← servidor CoAP (recursos /sensor y /led)
│   │   └── Prueba_LED/Prueba_LED.ino                     ← prueba del LED RGB integrado
│   ├── clientes/
│   │   ├── cliente_coap.py       ← cliente original (P1 y P2)
│   │   ├── cliente_coap2.py      ← cliente ampliado: P1–P4, imprime campos CoAP y tiempos
│   │   └── cliente_retos.py      ← pruebas de los retos (LED y sensor)
│   ├── evidencias/               ← salidas de terminal de las pruebas y retos
│   ├── img/                      ← capturas de la fase
│   └── docs/                     ← guía original, notas del equipo y reporte en PDF
├── Fase2_API_REST/
│   ├── codigo/
│   │   ├── API_REST_ESP32C6/API_REST_ESP32C6.ino          ← versión usada (sin sensores externos)
│   │   └── API_REST_ESP32_DHT22/API_REST_ESP32_DHT22.ino  ← versión de referencia con DHT22
│   ├── clientes/
│   │   ├── cliente_api_c6.py     ← cliente Python usado en las pruebas
│   │   ├── cliente_api.py        ← cliente de referencia (versión DHT22)
│   │   └── ejemplos_curl.txt
│   ├── img/
│   └── docs/
└── Fase3_AWS_IoT_mTLS/
    ├── codigo/ESP32_AWS_IoT/
    │   ├── ESP32_AWS_IoT.ino
    │   ├── credenciales.example.h   ← plantilla: copiar como credenciales.h
    │   └── certificados.example.h   ← plantilla: copiar como certificados.h
    ├── clientes/
    │   ├── cliente_aws.py        ← cliente MQTT con la misma identidad del Thing
    │   ├── prueba_p5.py          ← prueba negativa de la política
    │   └── AWS/                  ← aquí van los .pem/.key descargados (ignorados por git)
    ├── politica_aws_iot.json     ← política de mínimos privilegios
    ├── img/
    └── docs/
```

> 🔒 **Seguridad del repositorio:** `certificados.h`, `credenciales.h`, `*.pem`, `*.key` y `*.crt` están en `.gitignore`. En el repositorio solo hay **plantillas** `.example.h`. La clave privada **nunca** se publica (ver pregunta 3 de la Fase 3).

---

## 🛠 3. Materiales

### Hardware
| Elemento | Uso |
| :--- | :--- |
| ESP32-C6-DevKitC-1 (módulo ESP32-C6-WROOM-1) | Nodo de las tres fases |
| Cable USB-C **de datos** | Programación y Monitor Serie |
| PC con Windows y Wi-Fi | Clientes CoAP, HTTP y MQTT |
| Punto de acceso de 2.4 GHz (hotspot de la PC) | Red común entre la PC y la placa (`192.168.137.0/24`) |

### Sustitución de sensores y actuadores
| Elemento de la guía | Sustituto en la ESP32-C6 | Dato que entrega |
| :--- | :--- | :--- |
| DHT22 (temperatura) | Sensor interno del chip, `temperatureRead()` | `temperatura_c` (°C, aproximado; mide el chip, no el ambiente) |
| DHT22 (humedad) | Intensidad de la señal Wi-Fi, `WiFi.RSSI()` | `rssi_dbm` |
| LDR (luz) | Botón BOOT (GPIO 9, activo en bajo) | `boton_boot` |
| LED en GPIO 2 | LED RGB integrado (GPIO 8) | `led` (verde = encendido) |

### Software
| Herramienta | Fase |
| :--- | :--- |
| Arduino IDE 2.x + soporte ESP32 de Espressif (placa *ESP32C6 Dev Module*) | 1, 2, 3 |
| Librería **CoAP simple library** (hirotakaster) v1.4.0 | 1 |
| Librerías **WebServer** (incluida) y **ArduinoJson** 7.x | 2 |
| Librería **PubSubClient** (Nick O'Leary) | 3 |
| Python 3.13 con `aiocoap`, `requests` y `paho-mqtt` | 1, 2, 3 |
| Wireshark (filtro `coap`) | 1 |
| `curl.exe` (desde `cmd`) | 2 |
| Cuenta de AWS (nivel gratuito), región **us-east-2 (Ohio)** | 3 |

---

## 🧠 4. Marco teórico

### 4.1 CoAP: la web para dispositivos pequeños
CoAP (*Constrained Application Protocol*, RFC 7252) reproduce el modelo REST de HTTP (recursos, métodos `GET`/`POST`/`PUT`/`DELETE` y códigos de respuesta) pero sobre **UDP** y con una cabecera binaria de solo **4 bytes**. Al no usar TCP, la fiabilidad se decide **mensaje por mensaje**:
- **CON** (confirmable): exige un ACK. Si no llega, el cliente reintenta con espera creciente.
- **NON** (no confirmable): se envía y se olvida. Sirve para lecturas periódicas.
- **ACK** y **RST**: confirmación y rechazo.

El **Message ID** empareja un CON con su ACK, y el **Token** empareja una **respuesta** con su **petición**. En la práctica comprobamos que el Token es indispensable (ver sección 10).

### 4.2 API REST sobre HTTP
En REST, cada dato es un **recurso** identificado por una URL (`/api/sensores`). La **acción** la indica el método HTTP (`GET` lee, `POST` crea o modifica) y el resultado, el **código de estado** (200, 400, 404, 503). La representación viaja en **JSON**. HTTP corre sobre **TCP**, lo que da entrega ordenada y fiable a cambio de un *handshake* y cabeceras en texto más pesadas.

### 4.3 MQTT y publicar/suscribir
MQTT desacopla a quien produce el dato de quien lo consume mediante un **broker**. El nodo **publica** en un *topic* (`esp32/ESP32_Mesa_00/telemetria`) y los interesados se **suscriben**. Ninguno conoce la IP del otro. AWS IoT Core es un broker MQTT gestionado.

### 4.4 Criptografía y autenticación de dispositivos (subtemas 4.4.1 y 4.4.2)
- **TLS** cifra el canal y, en HTTPS normal, solo el **servidor** demuestra su identidad con un certificado.
- En **mTLS** (TLS mutuo), **también el cliente** presenta un certificado **X.509** y prueba que posee la **clave privada** correspondiente. AWS no reconoce al nodo por usuario y contraseña, sino por su certificado.
- La **política de AWS IoT** decide qué puede hacer esa identidad. Con la variable `${iot:Connection.Thing.ThingName}`, cada nodo solo puede conectarse con su propio nombre, publicar en su propio topic de telemetría y recibir sus propios comandos (**mínimos privilegios**).
- TLS valida fechas de vigencia, así que **sin un reloj correcto (NTP) no hay TLS**.

---

## 🔌 5. Esquema de funcionamiento

### 5.1 Diagrama de bloques general: un nodo, tres integraciones

```mermaid
flowchart LR
    subgraph NODO["ESP32-C6 (capa de percepción común)"]
        S1["Sensor interno<br/>temperatureRead()"]
        S2["RSSI Wi-Fi"]
        S3["Botón BOOT"]
        A1["LED RGB<br/>integrado"]
    end

    NODO -- "Fase 1<br/>CoAP / UDP 5683<br/>texto plano" --> C1["Cliente CoAP<br/>(aiocoap / Wireshark)"]
    NODO -- "Fase 2<br/>HTTP / TCP 80<br/>JSON" --> C2["Navegador · curl ·<br/>cliente Python"]
    NODO -- "Fase 3<br/>MQTT / TLS 8883<br/>mTLS + X.509" --> AWS["AWS IoT Core<br/>(broker + política)"]
    AWS --> C3["MQTT Test Client ·<br/>cliente_aws.py"]

    C1 -. "red local" .- C2
    AWS -. "Internet" .- C3
```

Las tres fases **reutilizan la misma capa de percepción**: el mismo `temperatureRead()` y el mismo LED. Lo único que cambia de una fase a otra es **cómo se entrega el dato** y **qué tan protegido viaja**.

### 5.2 Flujo de cada fase

**Fase 1, CoAP:**
```
cliente_coap2.py ──CON GET /sensor (Token)──▶ ESP32 :5683
                 ◀──ACK 2.05 "Temp: 31.6 C" (mismo MID y Token)──
```

**Fase 2, API REST:**
```
curl / navegador / Python ──GET /api/sensores──▶ WebServer ESP32 :80
                          ◀──200 OK + JSON {temperatura_c, rssi_dbm, boton_boot, led}──
```

**Fase 3, AWS IoT Core:**
```
ESP32 ──Wi-Fi──▶ NTP (hora UTC) ──▶ handshake mTLS con AWS (8883)
      ──PUBLISH esp32/ESP32_Mesa_00/telemetria (JSON cada 10 s)──▶ AWS ──▶ Test Client
      ◀──"ON"/"OFF" en esp32/ESP32_Mesa_00/comandos──────────────── AWS ◀── Test Client
```

---

## ⚙️ 6. Configuración del entorno

### 6.1 Común a las tres fases
1. En Arduino IDE: *Herramientas → Placa → Gestor de tarjetas*, instalar **esp32** de Espressif Systems.
2. Seleccionar **ESP32C6 Dev Module** y el puerto COM de la placa. El Monitor Serie va a **115200** baudios.
3. Crear un punto de acceso de **2.4 GHz** (en nuestro caso, el hotspot de Windows) y conectar **la PC y la ESP32 al mismo SSID**.
4. Instalar las dependencias de Python:
   ```bash
   pip install aiocoap requests paho-mqtt
   ```

### 6.2 Fase 1: CoAP
1. Instalar la librería **CoAP simple library** (hirotakaster).
2. Abrir `Fase1_CoAP/codigo/Servidor_CoAP_ESP32/Servidor_CoAP_ESP32.ino`, escribir el SSID y la contraseña, y cargarlo.
3. Copiar la IP que imprime el Monitor Serie en la variable `IP_ESP32` de los clientes de `Fase1_CoAP/clientes/`.
4. En Windows, la red debe estar en perfil **Privado** para que el firewall no bloquee las respuestas UDP.

### 6.3 Fase 2: API REST
1. Instalar **ArduinoJson** (Benoît Blanchon) versión 7.x.
2. Abrir `Fase2_API_REST/codigo/API_REST_ESP32C6/API_REST_ESP32C6.ino`, escribir el SSID y la contraseña, y cargarlo.
3. Poner la IP de la placa en `BASE` de `cliente_api_c6.py`.
4. En PowerShell, `curl` es un alias de `Invoke-WebRequest`. Para los ejemplos hay que usar **`cmd`** o `curl.exe`.

### 6.4 Fase 3: AWS IoT Core
1. Instalar **PubSubClient** (Nick O'Leary).
2. En la consola de AWS IoT Core (región **us-east-2**):
   1. crear el Thing `ESP32_Mesa_00`;
   2. autogenerar el certificado;
   3. crear la política pegando `politica_aws_iot.json`;
   4. descargar el certificado, la clave privada y `AmazonRootCA1.pem` (detalle con capturas en la sección 8.3).
3. Copiar las plantillas y rellenarlas:
   ```
   codigo/ESP32_AWS_IoT/credenciales.example.h  →  credenciales.h   (Wi-Fi, endpoint, Thing)
   codigo/ESP32_AWS_IoT/certificados.example.h  →  certificados.h   (CA, certificado, clave privada)
   ```
4. Para los clientes Python, poner los tres archivos descargados en `Fase3_AWS_IoT_mTLS/clientes/AWS/` y ajustar `ENDPOINT` y las rutas en `cliente_aws.py`.
5. Comprobar con `git status` que **ni `certificados.h` ni los `.pem`/`.key` aparecen** antes de hacer *commit*.

---

## 💻 7. Código explicado por secciones

### 7.1 Fase 1: servidor CoAP (`Servidor_CoAP_ESP32.ino`)

**Registro de recursos.** En `setup()` se asocia cada ruta a su *callback*. Cualquier otra ruta la responde la librería con **4.04 Not Found**:
```cpp
coap.server(callback_led, "led");
coap.server(callback_sensor, "sensor");
coap.start();
```

**Recurso `/sensor`.** Al principio era simulado con `random()`. En el Reto 2 lo cambiamos al sensor interno del chip, y **solo cambió esa línea**:
```cpp
// float temperatura = 25.4 + (random(0, 50) / 10.0);   // antes: simulado
float temperatura = temperatureRead();                    // ahora: sensor interno
String respuesta = "Temp: " + String(temperatura, 1) + " C";
```

**Respuesta con Token: la corrección clave.** La versión corta de `sendResponse()` no devuelve el Token, y `aiocoap` descartaba las respuestas. Usamos la versión completa:
```cpp
coap.sendResponse(ip, port, packet.messageid,
                  respuesta.c_str(), respuesta.length(),
                  COAP_CONTENT, COAP_TEXT_PLAIN,
                  packet.token, packet.tokenlen);
```

**Recurso `/led`, Reto 1.** El *callback* interpreta el payload, actúa sobre el LED RGB integrado y responde con el **código correcto** y el **estado real** del LED:
```cpp
if (packet.code == COAP_GET) {
  codigo = COAP_CONTENT;                            // 2.05: solo consulta
} else if (payloadStr.equalsIgnoreCase("ON")) {
  rgbLedWrite(RGB_BUILTIN, 0, RGB_BRIGHTNESS, 0);   // verde
  ledEncendido = true;                              // 2.04 Changed
} else if (payloadStr.equalsIgnoreCase("OFF")) {
  rgbLedWrite(RGB_BUILTIN, 0, 0, 0);
  ledEncendido = false;                             // 2.04 Changed
} else {
  codigo = COAP_BAD_REQUEST;                        // 4.00: orden inválida
}
```

**Cliente (`cliente_coap2.py`).** Ejecuta P1 a P4 y para cada respuesta imprime el tipo, el código, el MID, el Token, el tamaño y el tiempo. P3 se arma **byte por byte con un socket UDP y sin Token**, porque el 4.04 automático de la librería no devuelve Token.

### 7.2 Fase 2: API REST (`API_REST_ESP32C6.ino`)

**Capa de percepción, la misma que en la Fase 1:**
```cpp
bool leerSensores() {
  float t = temperatureRead();                        // sensor interno del chip
  if (isnan(t)) return false;                         // lectura fallida → 503
  temperatura = t;
  rssi = WiFi.RSSI();                                 // dBm
  botonPresionado = (digitalRead(PIN_BOTON) == LOW);  // BOOT activo en bajo
  return true;
}
```

**Tabla de rutas.** Es el diseño de la API convertido en código. Las rutas son **sustantivos** y el método es la acción:
```cpp
server.on("/api",                       HTTP_GET,  handleIndice);
server.on("/api/estado",                HTTP_GET,  handleEstado);
server.on("/api/sensores",              HTTP_GET,  handleSensores);
server.on("/api/sensores/temperatura",  HTTP_GET,  handleTemperatura);
server.on("/api/historial",             HTTP_GET,  handleHistorial);
server.on("/api/led",                   HTTP_POST, handleLed);
server.onNotFound(handleNoEncontrada);  // 404 en JSON
```

**Validación antes de actuar.** Si el cuerpo falta, no es JSON o `led` no es booleano, la API responde **400** y **no toca el LED**:
```cpp
if (!server.hasArg("plain"))                     → 400 "se esperaba JSON {"led":true}"
if (deserializeJson(doc, server.arg("plain")))   → 400 "JSON invalido"
if (!doc["led"].is<bool>())                      → 400 "falta el campo led (true/false)"
ledEncendido = doc["led"];  ponerLed(ledEncendido);   // solo aquí se actúa
```

**Historial sin bloquear.** Cada 10 s, temporizado con `millis()` en lugar de `delay()`, se guarda una lectura en un arreglo de 10 posiciones. Así `server.handleClient()` nunca se bloquea. Durante la adaptación corregimos el recorrido del arreglo, que empezaba en la posición 0 y devolvía lecturas vacías mientras el historial no estaba lleno.

### 7.3 Fase 3: AWS IoT Core (`ESP32_AWS_IoT.ino`)

**Orden de arranque en `setup()`:** Wi-Fi → **NTP** → `conectarAWS()`. Sin la hora correcta, la validación del certificado de AWS falla.

**Identidad del nodo y conexión:**
```cpp
canalSeguro.setCACert(AWS_CA_RAIZ);               // ¿en quién confío? (Amazon)
canalSeguro.setCertificate(AWS_CERT_DISPOSITIVO); // ¿quién soy?
canalSeguro.setPrivateKey(AWS_CLAVE_PRIVADA);     // lo demuestro con mi clave
clienteMQTT.setServer(AWS_ENDPOINT, 8883);
clienteMQTT.setBufferSize(512);   // el handshake mTLS no cabe en 256 B
clienteMQTT.setKeepAlive(60);
clienteMQTT.setSocketTimeout(30); // el handshake RSA en la C6 superaba 15 s (rc=-4)
clienteMQTT.connect(THING_NAME);  // Client ID = nombre del Thing (lo exige la política)
```

**Telemetría en JSON.** Se arma con `snprintf` en un búfer fijo de 256 bytes y se publica cada 10 s:
```cpp
snprintf(payload, sizeof(payload),
  "{\"dispositivo\":\"%s\",\"temperatura_c\":%.1f,\"rssi_dbm\":%d,"
  "\"heap_libre\":%u,\"led\":%s,\"contador\":%lu}",
  THING_NAME, temperatureRead(), WiFi.RSSI(), ESP.getFreeHeap(),
  ledEncendido ? "true" : "false", contador + 1);
clienteMQTT.publish(topicTelemetria, payload);
```

**Comandos desde la nube.** El *callback* `alRecibirComando()` copia el payload agregando `'\0'`, compara con `ON`/`OFF` y enciende o apaga el LED RGB.

**Reconexión no bloqueante.** En `loop()`, si se cae el Wi-Fi o la sesión MQTT, se reintenta cada 5 s usando `millis()`, sin congelar el programa.

**Política de mínimos privilegios (`politica_aws_iot.json`):**
| Sid | Acción | Recurso |
| :--- | :--- | :--- |
| `ConectarSoloConSuNombre` | `iot:Connect` | `client/${iot:Connection.Thing.ThingName}` |
| `PublicarSoloSuTelemetria` | `iot:Publish` | `topic/esp32/${ThingName}/telemetria` |
| `SuscribirseSoloASusComandos` | `iot:Subscribe` | `topicfilter/esp32/${ThingName}/comandos` |
| `RecibirSoloSusComandos` | `iot:Receive` | `topic/esp32/${ThingName}/comandos` |

---

## ✅ 8. Procedimiento de pruebas con evidencias

### 8.1 Fase 1: CoAP

**Puesta en marcha.** Tras presionar RST, el Monitor Serie muestra la conexión Wi-Fi y la IP del servidor. Al recibir el `POST /led`, registra `Payload recibido: ON`:

![Monitor Serie de la ESP32 con IP y payload recibido](Fase1_CoAP/img/01_serial_ip_y_payload_ON.jpeg)

| # | Petición | Resultado | Tiempo | Evidencia |
| :--- | :--- | :--- | :---: | :--- |
| P1 | `GET coap://<IP>/sensor` | `2.05 Content`, `Temp: 25.80 C` | 0.58 s | [captura](Fase1_CoAP/img/02_P1_get_sensor.jpeg) |
| P2 | `POST coap://<IP>/led` con `ON` | `2.05 Content`; el LED enciende | 0.32 s | [captura](Fase1_CoAP/img/03_P2_post_led.jpeg) |
| P3 | `GET coap://<IP>/temperatura` | `4.04 Not Found` (byte `0x84`) | 0.05 s | [captura](Fase1_CoAP/img/04_P3_ruta_inexistente_404.jpeg) |
| P4 | `GET /sensor` × 5 | 5 valores distintos, MID consecutivos | 0.01–0.25 s | [captura](Fase1_CoAP/img/05_P4_cinco_lecturas.jpeg) |

![P1: GET /sensor](Fase1_CoAP/img/02_P1_get_sensor.jpeg)

El P1 muestra que la respuesta viajó **a cuestas** (*piggyback*): un solo mensaje de tipo **ACK** trae a la vez el código 2.05 y el payload. El Token devuelto (`8d13`) es el mismo que envió el cliente.

![P3: ruta inexistente](Fase1_CoAP/img/04_P3_ruta_inexistente_404.jpeg)

El 4.04 no es un fallo. Solo registramos `/led` y `/sensor`, así que la librería responde *Not Found* a cualquier otra ruta.

**Análisis del tráfico con Wireshark.** Con el filtro `coap` se ven los pares petición/respuesta (CON → ACK) de P1 a P4 y se confirma que todo viaja en **texto plano** sobre UDP 5683:

![Wireshark con filtro coap](Fase1_CoAP/img/06_wireshark_filtro_coap.jpeg)

Decodificamos a mano la respuesta a `GET /sensor`:

| Bytes | Campo | Significado |
| :--- | :--- | :--- |
| `60` | Ver/T/TKL | Versión 1, tipo **ACK**, Token de 0 bytes |
| `45` | Code | **2.05 Content** |
| `12 34` | Message ID | Igual al de la petición |
| `c2 00 00` | Opción | Content-Format = `text/plain` |
| `ff` | Marcador | Empieza el payload |
| `54 65 …` | Payload | `Temp: 25.90 C` (13 bytes) |

**Retos de la Fase 1** (salida en [`evidencias/salida_cliente_retos.txt`](Fase1_CoAP/evidencias/salida_cliente_retos.txt)):

| Reto | Cómo lo adaptamos | Resultado |
| :--- | :--- | :--- |
| **R1: LED real** | LED RGB integrado (GPIO 8) en lugar de un LED en GPIO 2 | `POST ON` → **2.04 Changed**, LED verde; `POST OFF` → 2.04, LED apagado; `POST BLINK` → **4.00 Bad Request** |
| **R2: sensor real** | Sensor interno del chip en lugar del valor simulado | Lecturas de 30.6 a 32.6 °C, más estables que las simuladas |

- **Qué falló en el R1 y cómo lo resolvimos.** El código de la guía usa `digitalWrite(2, HIGH)`, pero la ESP32-C6-DevKitC-1 no tiene un LED simple en el GPIO 2, así que no pasaba nada en la placa. Con `Prueba_LED.ino` confirmamos que el LED integrado es un RGB direccionable en el GPIO 8, que se controla con `rgbLedWrite()`. Además, la respuesta original era un texto fijo. La cambiamos para que devolviera el estado real y el código correcto (2.04, 2.05 o 4.00).
- **Qué falló en el R2 y cómo lo resolvimos.** No teníamos DHT22. Usamos `temperatureRead()` y notamos que marca unos grados más que el ambiente, porque mide el **chip**, que se calienta con el Wi-Fi. Lo documentamos como una limitación. El cliente no tuvo que cambiar en nada: eso es la **abstracción por recursos**.

### 8.2 Fase 2: API REST

**Puesta en marcha.** El nodo se conecta y anuncia su API en `http://192.168.137.80`:

| Arranque en el Monitor Serie | Placa conectada |
| :---: | :---: |
| ![Arranque](Fase2_API_REST/img/01_arranque_serial_ip.png) | ![Placa](Fase2_API_REST/img/02_placa_led_apagado.jpeg) |

**P1: `GET /api/sensores` desde el navegador.** Hicimos dos consultas, una con el botón BOOT presionado y otra sin presionar. Los valores cambian entre ellas (temperatura de 27.1 a 29.1 °C, RSSI de −50 a −24 dBm, `boton_boot` de `true` a `false`), lo que demuestra que son **lecturas reales en cada petición**:

![P1 botón presionado](Fase2_API_REST/img/03_P1_sensores_boton_presionado.png)
![P1 botón libre](Fase2_API_REST/img/04_P1_sensores_boton_libre.png)

**P2: `GET /api/estado` con `curl -i`.** Se ven los encabezados `200 OK` y `Content-Type: application/json`, junto con el chip, la IP, el RSSI y la memoria libre:

![P2 curl estado](Fase2_API_REST/img/05_P2_curl_estado.png)

**P3: `POST /api/led`** con `{"led":true}` y `{"led":false}`. Las dos peticiones responden 200 y el LED cambia físicamente:

![P3 POST led](Fase2_API_REST/img/06_P3_post_led.png)

| `{"led":true}` | `{"led":false}` |
| :---: | :---: |
| ![LED encendido](Fase2_API_REST/img/07_P3_led_encendido.jpeg) | ![LED apagado](Fase2_API_REST/img/02_placa_led_apagado.jpeg) |

**P4: JSON inválido.** Con el LED encendido enviamos `{led:tru`. La API responde **400** `{"error":"JSON invalido"}` y el LED **sigue encendido**: la validación ocurre antes de actuar.

![P4 JSON inválido](Fase2_API_REST/img/08_P4_json_invalido_400.png)

**P5: `GET /api/historial` desde Python.** `cliente_api_c6.py` lee los sensores, enciende el LED, obtiene las 10 lecturas del historial (una cada 10 s) y monitorea 5 lecturas más:

![P5 Python](Fase2_API_REST/img/09_P5_historial_python.png)

**P6: ruta inexistente.** La API responde **404 en JSON** con la ruta solicitada, no con una página en blanco:

![P6 404](Fase2_API_REST/img/10_P6_ruta_inexistente_404.png)

**Registro en el Monitor Serie.** Cada petición queda registrada. Aparece un `404 /favicon.ico` porque el navegador pide el icono automáticamente:

![Registro de peticiones](Fase2_API_REST/img/11_serial_registro_peticiones.png)

| # | Petición | Resultado | Estado |
| :--- | :--- | :--- | :---: |
| P1 | `GET /api/sensores` (navegador) | 200, JSON con valores que cambian | ✅ |
| P2 | `GET /api/estado` (curl) | 200, IP y RSSI del nodo | ✅ |
| P3 | `POST /api/led` true/false | 200; el LED enciende y apaga | ✅ |
| P4 | `POST /api/led` JSON inválido | 400; el LED no cambia | ✅ |
| P5 | `GET /api/historial` (Python) | 10 lecturas + 5 de monitoreo | ✅ |
| P6 | `GET /api/noexiste` | 404 con JSON de error | ✅ |

**Retos de la Fase 2:**

Los tres retos parten de la API ya construida: mismos endpoints, mismo JSON y la misma capa de percepción sin sensores externos.

#### Reto 1: alarma automática con umbrales que sobreviven al reinicio

**Adaptación.** La variable vigilada es la temperatura interna del chip (`temperatureRead()`). El actuador es el **LED RGB integrado**, que se pone **rojo** cuando hay alarma, en lugar de un buzzer o un relé.

**Cómo se realiza:**
1. **Guardar los umbrales en memoria no volátil.** Se usa la librería `Preferences` (NVS). En `setup()` se leen los valores guardados, con valores por defecto si no existen:
   ```cpp
   #include <Preferences.h>
   Preferences prefs;
   float tempMax, tempReset;               // umbral de disparo y de rearme

   prefs.begin("umbrales", false);
   tempMax   = prefs.getFloat("temp_max", 35.0);
   tempReset = prefs.getFloat("temp_reset", 33.0);
   ```
2. **Nuevo endpoint `POST /api/umbrales`.** Recibe un JSON como `{"temp_max": 35, "temp_reset": 33}`. Antes de guardar valida que existan los campos y que `temp_reset < temp_max`; si no, responde **400**. Si todo está bien, guarda con `prefs.putFloat()` y responde **200** con los valores vigentes. Un `GET /api/umbrales` devuelve los valores actuales.
3. **Vigilancia automática con histéresis.** En `loop()`, cada 2 s y con `millis()` (sin `delay()`), se compara la lectura:
   ```cpp
   if (!alarma && temperatura >= tempMax)        { alarma = true;  rgbLedWrite(RGB_BUILTIN, 64, 0, 0); registrarEvento("temp_max", temperatura); }
   else if (alarma && temperatura <= tempReset)  { alarma = false; ponerLed(ledEncendido);            registrarEvento("rearme",   temperatura); }
   ```
   La alarma se enciende en `temp_max` y solo se apaga al bajar hasta `temp_reset`. Así el ruido de la lectura no hace parpadear el LED.
4. **Nuevo endpoint `GET /api/eventos`.** Devuelve un arreglo circular con los últimos 20 eventos. Cada evento incluye el tipo (`temp_max` o `rearme`), el valor medido y el `uptime_s` del momento.
5. **Prueba.**
   1. Se fija un umbral cercano a la temperatura actual del chip, por ejemplo `{"temp_max": 33, "temp_reset": 31}`.
   2. Se calienta el chip tocándolo con el dedo y se ve el LED cambiar a rojo.
   3. Se consulta `/api/eventos`.
   4. Se presiona **RST** y con `GET /api/umbrales` se comprueba que los umbrales **siguen guardados**.

#### Reto 2: red de 3 nodos con tablero en Python y token

**Adaptación.** Cada nodo es una ESP32-C6 con el mismo firmware. Solo cambia el nombre del dispositivo en el código (`esp32c6-mesa-01`, `-02` y `-03`).

**Cómo se realiza:**
1. **Proteger la API con token.** Se agrega una función `autorizado()` que se llama al inicio de cada handler:
   ```cpp
   const char* API_KEY = "clave-equipo";
   bool autorizado() {
     if (server.header("X-API-Key") == API_KEY) return true;
     server.send(401, "application/json", "{\"error\":\"no autorizado\"}");
     return false;
   }
   // en setup(): para que WebServer guarde el encabezado
   const char* encabezados[] = {"X-API-Key"};
   server.collectHeaders(encabezados, 1);
   ```
   Sin el encabezado, o con una clave incorrecta, el nodo responde **401** y no ejecuta nada. `cliente_api_c6.py` y `ejemplos_curl.txt` se actualizan para enviar `-H "X-API-Key: clave-equipo"`.
2. **Tablero en Python con consultas en paralelo.** Con `concurrent.futures.ThreadPoolExecutor` se consulta `/api/sensores` de los 3 nodos al mismo tiempo, con `timeout=3`:
   - si un nodo responde, se muestra su temperatura, RSSI y botón;
   - si da *timeout* o error de conexión, se marca **"sin conexión"** y se conserva su última lectura con la etiqueta *desactualizada*;
   - el ciclo se repite cada 5 s, así que el nodo se **reincorpora solo** cuando vuelve a responder.
3. **Registro en CSV.** Cada lectura se agrega con `csv.writer` a `lecturas.csv` con fecha, hora, nodo y valores.
4. **Prueba.**
   1. Se arranca el tablero con los 3 nodos en línea.
   2. A la mitad del monitoreo se desconecta uno: el tablero lo marca fuera de línea y sigue leyendo los otros dos.
   3. Se reconecta el nodo y se ve cómo se reincorpora.
   4. Se ejecuta `curl.exe -i http://<IP>/api/sensores` **sin token** para obtener el **401**.

#### Reto 3: telemetría a la nube con búfer offline (*store-and-forward*)

**Adaptación.** La plataforma en la nube es **ThingSpeak** (gratuita), con `field1` = temperatura, `field2` = RSSI y `field3` = botón.

**Cómo se realiza:**
1. **Envío periódico.** Cada 30 s, con `millis()`, la ESP32 toma una lectura y la intenta enviar con `HTTPClient` a `https://api.thingspeak.com/update` usando la *Write API Key* del canal.
2. **Búfer circular local.** Si no hay Wi-Fi o la respuesta no es exitosa, la lectura se guarda en un búfer circular de **60 posiciones** (mínimo 50, como pide el reto):
   ```cpp
   struct Lectura { uint32_t id; time_t ts; float t; int rssi; bool boton; };
   Lectura bufer[60];  int cabeza = 0, cantidad = 0;
   ```
   Cada lectura lleva un **identificador incremental** y una **marca de tiempo NTP**.
3. **Reenvío en orden y sin duplicados.** Al recuperar la conexión se vacía el búfer **de la lectura más antigua a la más nueva**:
   - se usa el endpoint *bulk update* de ThingSpeak, que acepta la marca de tiempo original (`created_at`), así cada dato queda en su hora real y no en la del reenvío;
   - una lectura solo se borra del búfer cuando la nube confirma la recepción;
   - el `id` evita contarla dos veces si se reintenta.
4. **Gráfica del día.** El canal de ThingSpeak muestra las gráficas de temperatura y RSSI.
5. **Prueba.**
   1. Con la placa publicando, se apaga el hotspot durante 2 minutos. El Monitor Serie muestra cómo se acumulan las lecturas en el búfer.
   2. Se vuelve a encender el hotspot y la placa reenvía las lecturas guardadas.
   3. En la gráfica de ThingSpeak se comprueba que **el hueco se llenó** con las lecturas guardadas y que no hay puntos duplicados.

### 8.3 Fase 3: AWS IoT Core con mTLS

**Configuración en la consola, paso a paso.**

1. Entramos a **AWS IoT**. Nuestra cuenta de laboratorio está limitada a **us-east-2 (Ohio)**: al intentar usar us-east-1, como sugería la guía, la consola lo bloqueó, así que hicimos todo en Ohio.

   ![Consola AWS IoT](Fase3_AWS_IoT_mTLS/img/01_consola_aws_iot.png)
   ![Región no disponible](Fase3_AWS_IoT_mTLS/img/02_problema_region_no_disponible.png)

2. **Crear el Thing:** *Crear un único objeto* con el nombre `ESP32_Mesa_00`.

   ![Crear objeto](Fase3_AWS_IoT_mTLS/img/03_crear_objeto.png)
   ![Nombre del objeto](Fase3_AWS_IoT_mTLS/img/04_nombre_objeto_ESP32_Mesa_00.png)

3. **Certificado X.509:** *Generar automáticamente un certificado nuevo*.

   ![Generar certificado](Fase3_AWS_IoT_mTLS/img/05_generar_certificado.png)

4. **Política de mínimos privilegios:** `Politica_ESP32_Lab`, creada en modo JSON con el contenido de `politica_aws_iot.json`.

   ![Crear política](Fase3_AWS_IoT_mTLS/img/06_crear_politica.png)
   ![Política JSON](Fase3_AWS_IoT_mTLS/img/07_politica_minimos_privilegios_json.png)
   ![Política creada](Fase3_AWS_IoT_mTLS/img/08_politica_creada.png)

5. **Asociar la política al certificado** y crear el Thing.

   ![Política asociada](Fase3_AWS_IoT_mTLS/img/09_politica_asociada_certificado.png)

6. **Descargar el certificado, la clave pública, la clave privada y la Amazon Root CA 1.** Es la única oportunidad de descargar la clave privada.

   ![Descarga de certificados](Fase3_AWS_IoT_mTLS/img/10_descarga_certificados_y_claves.png)

7. **Verificación:** el certificado queda **Activo** (válido hasta 2049) y el Thing creado con su ARN.

   ![Certificado activo](Fase3_AWS_IoT_mTLS/img/11_certificado_activo.png)
   ![Thing creado](Fase3_AWS_IoT_mTLS/img/12_thing_creado.png)

**P1: arranque y conexión mTLS.** El Monitor Serie muestra las tres etapas: Wi-Fi (IP 192.168.137.137), **reloj sincronizado por NTP** (`Tue Nov 24 23:46:41 2026`) y conexión a AWS. El primer intento falló con `rc=-4` (*timeout*) y el segundo logró **`¡Conexión mTLS establecida!`** y se suscribió a `esp32/ESP32_Mesa_00/comandos`:

![P1 arranque](Fase3_AWS_IoT_mTLS/img/13_P1_serial_arranque_wifi_ntp.png)
![P1 conexión mTLS y telemetría](Fase3_AWS_IoT_mTLS/img/14_P1_serial_conexion_mtls_telemetria.png)

**P2: telemetría en el MQTT Test Client.** Suscritos a `esp32/ESP32_Mesa_00/telemetria`, llega un JSON cada ~10 s con el `contador` creciente:

![P2 Test Client](Fase3_AWS_IoT_mTLS/img/15_P2_test_client_telemetria.png)

La placa publicó al menos 50 mensajes seguidos sin perder ninguno (el contador va del 31 al 50 sin saltos):

![P2 telemetría continua](Fase3_AWS_IoT_mTLS/img/16_P2_serial_telemetria_continua.png)

**P3: comandos desde la nube.** Publicamos `ON` y `OFF` en `esp32/ESP32_Mesa_00/comandos` desde el Test Client:

![P3 comandos](Fase3_AWS_IoT_mTLS/img/17_P3_comandos_on_off.png)

**P5: prueba negativa de la política** (`prueba_p5.py`):
- **Prueba A.** Conectarse con el Client ID ajeno `Invasor` → AWS **cierra la conexión sin CONNACK**. Lo impide la regla `ConectarSoloConSuNombre` (`iot:Connect` solo sobre `client/${iot:Connection.Thing.ThingName}`).
- **Prueba B.** Conectarse correctamente y publicar en `esp32/ESP32_Mesa_01/telemetria`, el topic de otro equipo → AWS **corta la sesión**. Lo impide la regla `PublicarSoloSuTelemetria` (`iot:Publish` solo sobre su propio topic).

![P5 prueba negativa](Fase3_AWS_IoT_mTLS/img/18_P5_prueba_negativa_politica.png)

| # | Prueba | Estado |
| :--- | :--- | :---: |
| P1 | Arranque, NTP y conexión mTLS | ✅ |
| P2 | Telemetría en el Test Client | ✅ |
| P3 | Comandos `ON`/`OFF` desde la nube | ✅ |
| P4 | `cliente_aws.py` recibiendo telemetría y enviando comandos | ⏳ Captura pendiente |
| P5 | Prueba negativa (Client ID ajeno y topic ajeno) | ✅ |

**Retos de la Fase 3:**

#### Reto 1: telemetría real (adaptación del DHT22)

**Adaptación.** Sin DHT22, la lectura real es el **sensor interno del chip**, la misma capa de percepción de las fases 1 y 2.

**Cómo se realiza.** En `publicarTelemetria()` solo cambia la línea que obtiene el valor:
```cpp
temperatureRead(),   // sensor interno (en la guía: dht.readTemperature())
```
Para tener un campo equivalente a la humedad se agrega `"rssi_dbm"`, que ya viene en el JSON. Todo lo demás se queda igual: el topic, el formato JSON, la política y el Test Client. **La nube no nota la diferencia**, y esa es la lección del reto. Las capturas de P1 y P2 ya muestran la telemetría con datos reales del chip (`temperatura_c` entre 30.1 y 32.1 °C).

#### Reto 2: alerta automática con una Regla de IoT

**Cómo se realiza:**
1. En la consola: **Enrutamiento de mensajes → Reglas → Crear regla**, con el nombre `AlertaTemperatura_Mesa00`.
2. Se escribe la sentencia SQL que escucha la telemetría del Thing y filtra por umbral:
   ```sql
   SELECT dispositivo, temperatura_c, contador, timestamp() AS ts
   FROM 'esp32/ESP32_Mesa_00/telemetria'
   WHERE temperatura_c > 31
   ```
3. Se agrega la acción **Volver a publicar en un tema de AWS IoT** (*Republish*) hacia `esp32/ESP32_Mesa_00/alertas`, con un **rol de IAM** que la consola crea al momento y que permite `iot:Publish` solo en ese topic.
4. Como alternativa, se puede usar una acción **SNS** para recibir la alerta por correo, suscribiendo el correo al tema de SNS y confirmando la suscripción.
5. **Prueba.**
   1. Se baja el umbral cerca de la temperatura del chip para dispararla a propósito.
   2. En el Test Client se suscribe a `esp32/ESP32_Mesa_00/alertas`.
   3. Cada telemetría que supera el umbral genera un mensaje de alerta con la temperatura y el `ts`.
   4. Se muestra la regla en la consola.

La política del dispositivo **no cambia**: quien republica es la regla con su propio rol, no la ESP32.

#### Reto 3: estado persistente con Device Shadow

**Cómo se realiza:**
1. **Permisos.** A `politica_aws_iot.json` se agregan los topics reservados del Shadow, siempre limitados al propio Thing:
   ```json
   { "Effect": "Allow", "Action": "iot:Publish",
     "Resource": "arn:aws:iot:*:*:topic/$aws/things/${iot:Connection.Thing.ThingName}/shadow/*" },
   { "Effect": "Allow", "Action": ["iot:Subscribe"],
     "Resource": "arn:aws:iot:*:*:topicfilter/$aws/things/${iot:Connection.Thing.ThingName}/shadow/*" },
   { "Effect": "Allow", "Action": ["iot:Receive"],
     "Resource": "arn:aws:iot:*:*:topic/$aws/things/${iot:Connection.Thing.ThingName}/shadow/*" }
   ```
2. **Reportar el estado.** Cada vez que el LED cambia, la ESP32 publica en `$aws/things/ESP32_Mesa_00/shadow/update`:
   ```json
   {"state":{"reported":{"led":true}}}
   ```
3. **Aplicar el estado deseado al reconectar.** Tras conectarse, la ESP32 se suscribe a:
   - `$aws/things/ESP32_Mesa_00/shadow/get/accepted`
   - `$aws/things/ESP32_Mesa_00/shadow/update/delta`

   Luego publica un mensaje vacío en `.../shadow/get`. AWS responde con el documento completo. Si existe `state.desired.led`, la placa lo aplica al LED y lo reporta como `reported`, lo que elimina el *delta*. Durante la operación, cada mensaje en `update/delta` se aplica de la misma forma.
4. **Búfer.** El documento del Shadow es más grande que la telemetría, así que se mantiene `setBufferSize(512)` y, si hace falta, se sube a 1024.
5. **Prueba.**
   1. Se apaga la placa.
   2. En la consola (**Thing → Sombras de dispositivos → Sombra clásica → Editar**) se cambia el estado a `{"state":{"desired":{"led":true}}}`.
   3. Se enciende la placa: al conectarse lee el `desired` y **arranca con el LED encendido** sin recibir ningún comando por MQTT.
   4. En la consola, `reported` coincide con `desired`.

---

## 🔗 9. Integración y comparativa de las tres fases

Las tres fases forman **un solo sistema** que crece por capas. La **percepción** (sensor interno, RSSI, botón y LED) se construyó una vez y se reutilizó. Lo que cambia en cada fase es el **mecanismo de entrega** y el **nivel de seguridad**:

| Característica | Fase 1: CoAP | Fase 2: API REST | Fase 3: MQTT + mTLS |
| :--- | :--- | :--- | :--- |
| Protocolo | CoAP (RFC 7252) | HTTP/1.1 | MQTT 3.1.1 |
| Transporte | UDP | TCP | TCP + TLS 1.2 |
| Puerto | 5683 | 80 | 8883 |
| Modelo | Petición/respuesta (cliente → nodo) | Petición/respuesta (cliente → nodo) | Publicar/suscribir (nodo → broker → clientes) |
| Formato de datos | Texto plano (`Temp: 31.6 C`) | JSON | JSON |
| Tamaño medido de un mensaje | **23 B** CoAP (51 B con UDP/IP) | ~150 B de JSON + cabeceras HTTP (varios cientos de bytes por intercambio) | ~115 B de JSON + cabeceras MQTT/TLS |
| Tiempo de respuesta observado | 0.01–0.58 s | < 1 s (tras el primer arranque) | Publicación cada 10 s; el *handshake* mTLS inicial tarda varios segundos |
| Fiabilidad | CON/ACK con reintentos (por mensaje) | Garantizada por TCP | TCP + QoS 0 de PubSubClient (50 mensajes consecutivos sin pérdida) |
| Seguridad | Ninguna (sin DTLS) | Ninguna (HTTP sin autenticación) | Cifrado TLS, **autenticación mutua X.509** y política de mínimos privilegios |
| Alcance | Red local | Red local | Internet |
| Consumo de recursos en el nodo | **Muy bajo**: sin conexión, cabecera de 4 B | Medio: TCP + servidor HTTP + JSON | **Alto**: TLS con RSA, búfer de 512 B, NTP obligatorio |

**¿Cuándo conviene cada uno?**
- **CoAP:** nodos con **batería** o redes restringidas, sensores que reportan en una red local y casos donde cada byte y cada milisegundo de radio encendida cuentan.
- **API REST:** cuando el nodo tiene alimentación constante y debe integrarse **fácilmente** con navegadores, apps o scripts. Por ejemplo, la configuración o el diagnóstico local de un equipo.
- **MQTT + mTLS en AWS:** cuando los datos deben **salir de la red local**, llegar a muchos consumidores y ser **confiables y autenticados**. Por ejemplo, la supervisión remota o un sistema con muchos nodos en producción.

La Fase 3 corrige las carencias de seguridad de las fases 1 y 2:
- En CoAP vimos con Wireshark que cualquiera en la red podía leer los datos o mandar `POST /led OFF`.
- En la API cualquier cliente podía encender el LED.
- Con mTLS, el canal va **cifrado**, AWS solo acepta al nodo que posee la **clave privada** de su certificado, y la **política** impide que ese nodo publique fuera de su topic (P5).

---

## 🛠️ 10. Solución de problemas frecuentes

Estos son los problemas **que realmente tuvimos** durante los laboratorios:

| Fase | Síntoma | Causa | Solución |
| :---: | :--- | :--- | :--- |
| 1 | El cliente CoAP hacía *timeout* aunque la ESP32 respondía al `ping` | El Firewall de Windows bloqueaba `python.exe` en el perfil de red **Público** | Cambiar la red a **Privada** y eliminar las reglas de bloqueo de Python |
| 1 | `Destination host unreachable` y `ConRetransmitsExceeded` | La PC se reconectó sola a otra red. Los hotspots de Windows siempre usan `192.168.137.x`, así que las IP **parecían** de la misma red | Conectar la PC al mismo **SSID** que la ESP32 y desactivar la conexión automática a otras redes |
| 1 | Con todo en la misma red, `aiocoap` seguía descartando las respuestas | La versión corta de `sendResponse()` **no devuelve el Token** | Usar la versión completa con `packet.token, packet.tokenlen` |
| 1 | `digitalWrite(2, …)` no encendía nada | La ESP32-C6 no tiene un LED simple en el GPIO 2: tiene un LED RGB en el GPIO 8 | Usar `rgbLedWrite(RGB_BUILTIN, r, g, b)` (comprobado con `Prueba_LED.ino`) |
| 2 | `curl -i` en PowerShell pedía un parámetro `Uri` | En PowerShell 5.1, `curl` es un alias de `Invoke-WebRequest` | Usar `cmd` o `curl.exe` |
| 2 | Las primeras peticiones tras el arranque hacían *timeout* | El nodo terminaba de asociarse al punto de acceso | Repetir la petición. Si persiste, `WiFi.setSleep(false)` |
| 2 | `/api/historial` devolvía lecturas en cero | El recorrido del arreglo empezaba en 0, pero las lecturas válidas están al final | Recorrer de `10 - histTotal` a `9` |
| 2 | `POST /api/sensores` devolvía 404 y no 405 | `WebServer` no distingue entre ruta inexistente y método no permitido | Comportamiento de la librería; documentado |
| 3 | La consola mostró "La región Estados Unidos (Norte de Virginia) no está disponible" | La cuenta del laboratorio está asignada a **us-east-2 (Ohio)** | Crear el Thing, el certificado y la política en **Ohio** y usar el endpoint `-ats.iot.us-east-2` |
| 3 | `rc=-4 \| Error TLS: UNKNOWN ERROR CODE (0030)` en el primer intento | El *handshake* RSA en la C6 tarda más que el *timeout* de 15 s de PubSubClient | `clienteMQTT.setSocketTimeout(30)`. El reintento automático conectó |
| 3 | (Prevención) La sesión no se establece o no se publica | El búfer por defecto de PubSubClient (256 B) no alcanza para el *handshake* mTLS | `clienteMQTT.setBufferSize(512)`, ya incluido en el código |

**Otros síntomas típicos de la Fase 3** (de la guía):
- `rc=-2`: hora sin sincronizar, endpoint equivocado o certificados mal pegados.
- `rc=5`: certificado inactivo o política no adjunta.
- `rc=2`: el Client ID no coincide con el Thing.

---

## ❓ 11. Preguntas de análisis

### Fase 1: CoAP

**1. ¿Por qué CoAP puede usar UDP si UDP no garantiza la entrega?**
Porque pone la fiabilidad en la capa de aplicación **solo cuando hace falta**. Los mensajes CON exigen un ACK y se reenvían con espera creciente. Lo vimos cuando la red falló: `aiocoap` reintentó hasta rendirse con `ConRetransmitsExceeded`. Los NON no tienen ACK, porque perder una lectura periódica no es grave. Así se evita el costo de TCP en los mensajes que no lo necesitan.

**2. ¿La respuesta de `/sensor` fue ACK independiente o *piggyback*?**
Fue *piggyback*: el byte `0x60` indica ACK, y ese mismo mensaje trae el 2.05 y el payload. Si hubiera sido independiente, habríamos visto un ACK vacío (0.00) y después otro mensaje con el contenido.

**3. ¿Qué campo permitió saber que la respuesta era nuestra?**
El **Token**, junto con el Message ID. El MID empareja el ACK con su CON, y el Token empareja la respuesta con la petición. Mientras el servidor no devolvía el Token, `aiocoap` descartaba respuestas correctas.

**4. Tamaño de la respuesta CoAP frente a HTTP.**
La respuesta ocupa **23 bytes** de CoAP: 4 de cabecera, 2 de Token, 3 de opción, 1 de marcador y 13 de payload. Con UDP e IPv4 son **51 bytes** y **2 datagramas**. Un intercambio HTTP/1.1 equivalente necesita el *handshake* TCP, cabeceras de cientos de bytes y el cierre: al menos 7 paquetes.

**5. Bomba de riego con batería que reporta cada minuto: ¿CON o NON?**
**NON** para las lecturas, porque si se pierde una llega otra al minuto y la radio puede dormir de inmediato. **CON** para los comandos a la bomba, porque perder un `OFF` puede inundar el cultivo.

**6. Riesgo de un servidor CoAP sin DTLS.**
Todo va en texto plano y sin autenticación. Cualquiera en el hotspot puede **leer** los datos con Wireshark (como hicimos nosotros), **controlar** el LED con un `POST` y **suplantar** respuestas falsificando la IP de origen. DTLS añadiría cifrado y autenticación.

### Fase 2: API REST

**1. ¿Qué ofrece una plataforma en la nube que la ESP32 sola no puede?**
- Almacenamiento histórico persistente: la ESP32 solo guarda 10 lecturas en RAM.
- Acceso desde Internet con HTTPS.
- Gráficas y análisis.
- Alertas automáticas.
- Escalabilidad, disponibilidad aunque el nodo se apague y seguridad gestionada.

**2. ¿Por qué las rutas son sustantivos y la acción la pone el método? ¿Y si todo fuera GET?**
La URL identifica el recurso y el método la operación, así la API es predecible. Si todo fuera GET (por ejemplo `GET /api/encenderLed`), navegadores, proxies o buscadores que **precargan o repiten** un GET podrían encender el LED solos. Además, los parámetros quedarían en la URL y no se podría enviar un cuerpo JSON validable.

**3. ¿Por qué validar en el servidor?**
Porque el servidor no controla quién le habla: cualquier programa en la red puede enviar basura, por error o a propósito. Lo comprobamos en P4: con `{led:tru` el servidor respondió 400 y el LED **no cambió**. La validación en el cliente mejora la experiencia, pero no protege el hardware.

**4. CoAP/UDP frente a HTTP/TCP + JSON en un nodo con batería.**
HTTP gana en **compatibilidad**, porque cualquier herramienta lo entiende, y en entrega fiable. Pierde en **energía y bytes**: *handshake*, cabeceras en texto, radio más tiempo encendida, más RAM y CPU. Además no tiene *observe* ni multicast. Con batería conviene CoAP. Con alimentación constante y necesidad de integración, HTTP.

**5. Mecanismo sencillo de seguridad.**
Un encabezado `X-API-Key` comprobado en una función `autorizado()` al inicio de cada handler (registrándolo con `server.collectHeaders()`). Si falta o no coincide, se responde **401** sin actuar. Como viajaría en texto plano, en producción debe ir sobre HTTPS y nunca escrito en el código publicado.

**6. Historial persistente en la nube.**
En el mismo bloque temporizado con `millis()`, la ESP32 haría un `POST` a ThingSpeak (`/update` con `field1..3`) o a Firebase (`/historial.json`). Para no perder datos sin Wi-Fi, las lecturas se guardarían en un búfer y se reenviarían al recuperar la conexión, cada una con marca de tiempo para evitar duplicados.

### Fase 3: AWS IoT Core

**1. ¿Quién presenta certificado en HTTPS normal y qué cambia con mTLS?**
En HTTPS normal solo el **servidor** presenta certificado y el cliente lo valida. Con mTLS, **la ESP32 también** presenta su certificado X.509 y demuestra que tiene la clave privada. Esto bloquea la **suplantación de nodos**: alguien que conozca el endpoint y el nombre del Thing no puede hacerse pasar por nuestra placa sin la clave privada.

**2. ¿Por qué el NTP es indispensable y por qué `rc=-2` no menciona la hora?**
Al hacer el *handshake*, la ESP32 comprueba que el certificado de AWS esté **dentro de su periodo de validez**. Sin NTP, la placa arranca creyendo que es 1970, una fecha anterior al inicio de validez de cualquier certificado actual, así que lo rechaza. PubSubClient solo reporta que "no se abrió el canal seguro" (`rc=-2`). No sabe **por qué** falló TLS, y por eso el error no menciona la hora. En nuestra P1 se ve que la placa sincronizó (`Tue Nov 24 23:46:41 2026`) **antes** de intentar conectarse.

**3. Subir `certificados.h` "solo un ratito" a un repositorio público.**
Borrarlo no sirve: el archivo queda en el **historial de git**, en *forks* y en clones, y hay *bots* que rastrean GitHub buscando claves en minutos. Con la clave privada, un atacante puede conectarse **como nuestro Thing**, publicar telemetría falsa y recibir nuestros comandos. La remediación correcta en AWS es:
1. **desactivar** el certificado;
2. **revocarlo** o borrarlo;
3. generar uno nuevo y asociarle la política.

Por eso este repositorio solo tiene plantillas `.example.h` y un `.gitignore` que bloquea `*.pem`, `*.key` y `certificados.h`.

**4. ¿Cómo sirve una sola política para todos los equipos?**
La variable `${iot:Connection.Thing.ThingName}` se resuelve **en el momento de la conexión** con el nombre del Thing dueño del certificado. Así, el mismo documento le permite a `ESP32_Mesa_00` usar solo `esp32/ESP32_Mesa_00/*` y a `ESP32_Mesa_01` solo los suyos. Lo comprobamos en P5. Para que la variable se resuelva deben existir **dos adjuntos**: la **política adjunta al certificado** y el **certificado adjunto al Thing**.

**5. ¿Por qué la ESP32 se desconecta al abrir el cliente Python?**
AWS IoT solo admite **una sesión por Client ID**. Cuando entra una nueva conexión con el mismo ID, el broker cierra la anterior. `cliente_aws.py` usa el mismo certificado y el mismo Client ID que la placa. Lo vimos también en la Prueba B de P5: al terminar el script, la ESP32 se reconecta sola. En producción se resuelve de dos formas:
- dar al cliente de la PC **su propio Thing y certificado**, con una política que le permita leer la telemetría y publicar comandos;
- consumir los datos con una **Regla de IoT** que los reenvíe a otro servicio, sin conectarse como el dispositivo.

**6. QoS 0: ¿qué se pierde?**
Si se pierde un mensaje de telemetría, se pierde **una lectura**, y la siguiente llega 10 s después: aceptable, así que QoS 0 está bien para la telemetría. Si se pierde un `OFF`, el actuador **sigue encendido** sin que nadie lo sepa. Para los **comandos** usaríamos **QoS 1** (entrega al menos una vez), con comandos idempotentes y confirmando el estado en la telemetría o en un Device Shadow.

---

## 🚀 12. Trabajos de mejora

Estas son nuestras propuestas para mejorar las prácticas y el nodo:

1. **Adaptar las guías a la ESP32-C6.** Las guías asumen un LED simple en el GPIO 2, que la C6 no tiene. Proponemos incluir la variante `rgbLedWrite(RGB_BUILTIN, …)` y un sketch de prueba del LED como el nuestro (`Prueba_LED.ino`). Nos habría ahorrado una sesión de diagnóstico.
2. **Corregir el ejemplo de CoAP para devolver el Token.** El ejemplo base usa la versión corta de `sendResponse()`, que no funciona con clientes que cumplen el RFC, como `aiocoap`. Sugerimos usar desde el inicio la versión con `packet.token`.
3. **Plan B sin sensores.** Documentar en las guías la tabla de sustitución que usamos (sensor interno, RSSI, botón BOOT) para que ningún equipo se detenga por falta de material.
4. **Avisar del alias `curl` en PowerShell** y de la región asignada en AWS (us-east-2), dos fallos que nos costaron tiempo y no estaban en la guía.
5. **Agregar `setSocketTimeout(30)` en la Fase 3 desde el inicio.** El *handshake* RSA en la C6 supera los 15 s por defecto y genera un `rc=-4` confuso.
6. **Unificar el nodo en un solo firmware.** Un sketch que sirva CoAP y la API REST en la red local y, a la vez, publique en AWS. El usuario elegiría el canal según el escenario, y así se reutilizaría la misma capa de percepción.
7. **Seguridad local.** Agregar `X-API-Key` (401) a la API y DTLS o OSCORE a CoAP, para que las fases 1 y 2 no queden totalmente abiertas.
8. **Clientes con identidad propia en AWS.** Crear un Thing y un certificado distintos para `cliente_aws.py`, con su propia política, y así evitar la desconexión de la placa en P4.
9. **Medición automatizada.** Un script que mida el tiempo de respuesta y el tamaño de los mensajes de las tres fases con las mismas condiciones y genere una tabla comparativa en CSV.
10. **Integrar los retos en un solo nodo.** Los umbrales con NVS, el búfer *store-and-forward*, la Regla de IoT y el Device Shadow se resuelven por separado, pero se pueden combinar: la alarma de la Fase 2 publicaría su estado en el Shadow, y la Regla de IoT avisaría a los demás nodos.

---

## 📝 13. Conclusiones

**Integrante 1.**
Lo que más me sorprendió fue lo poco que necesita CoAP para funcionar: 23 bytes y una respuesta en fracciones de segundo, sin abrir conexión. Pero también aprendí que casi todos nuestros problemas fueron de **red** y no de código: el firewall, el perfil Público y, sobre todo, que la PC y la placa estuvieran en el mismo SSID. Integrar protocolos ligeros en un nodo es viable, siempre que se revise la red antes de tocar el código.

**Integrante 2.**
La API REST me hizo ver la placa como un **servicio**. Con un contrato claro de rutas, métodos, códigos y JSON, tres clientes distintos (navegador, `curl` y Python) la usaron sin saber nada del hardware. Aunque no tuvimos DHT22 ni LDR, la API siguió funcionando igual con los sensores internos. Eso me convenció de que el diseño de la API es independiente de la fuente del dato, y de que integrar APIs en un nodo IoT es práctico y escalable.

**Integrante 3.**
Para mí la fase de AWS fue la más exigente, pero también la que le dio sentido a todo. En las fases 1 y 2 cualquiera en la red podía leer o mandar comandos. Con mTLS, la placa tiene una identidad que nadie puede copiar sin su clave privada, y la prueba P5 demostró que la política bloquea incluso a quien tiene un certificado válido si intenta salirse de su topic. La telemetría segura en la nube es viable en una ESP32, a cambio de más memoria y de un reloj sincronizado.

**Integrante 4.**
Me quedo con la importancia de los detalles: el Token en CoAP, el búfer de 512 bytes y el *timeout* de 30 s en MQTT, la región de AWS. Ninguno aparece en el error que uno ve, y cada uno nos detuvo hasta que lo diagnosticamos cambiando una sola cosa a la vez. Integrar las tres tecnologías en un nodo es viable, pero exige documentar bien, y por eso este repositorio incluye la tabla de problemas reales.

**Integrante 5.**
Ver las tres fases juntas me ayudó a entender que no hay un protocolo "mejor": CoAP gana en consumo, REST en compatibilidad y MQTT con mTLS en seguridad y alcance. Un nodo real podría combinarlos, por ejemplo con CoAP o REST en la red local para diagnóstico y MQTT seguro hacia la nube para supervisión. También aprendí a tratar las credenciales con cuidado: una clave privada publicada, aunque sea "un ratito", obliga a revocar el certificado.

---

## 📚 14. Referencias

[1] Z. Shelby, K. Hartke y C. Bormann, "The Constrained Application Protocol (CoAP)," IETF, RFC 7252, jun. 2014. [En línea]. Disponible: https://www.rfc-editor.org/rfc/rfc7252

[2] R. T. Fielding, "Architectural Styles and the Design of Network-based Software Architectures," tesis doctoral, Univ. of California, Irvine, CA, EE. UU., 2000.

[3] A. Banks y R. Gupta, Eds., "MQTT Version 3.1.1," OASIS Standard, oct. 2014. [En línea]. Disponible: http://docs.oasis-open.org/mqtt/mqtt/v3.1.1/mqtt-v3.1.1.html

[4] Amazon Web Services, "AWS IoT Core Developer Guide," 2026. [En línea]. Disponible: https://docs.aws.amazon.com/iot/latest/developerguide/

[5] E. Rescorla, "The Transport Layer Security (TLS) Protocol Version 1.3," IETF, RFC 8446, ago. 2018. [En línea]. Disponible: https://www.rfc-editor.org/rfc/rfc8446

[6] D. Cooper *et al.*, "Internet X.509 Public Key Infrastructure Certificate and Certificate Revocation List (CRL) Profile," IETF, RFC 5280, may. 2008.

[7] Espressif Systems, "ESP32-C6 Technical Reference Manual," 2024. [En línea]. Disponible: https://www.espressif.com/en/support/documents/technical-documents

[8] H. Tsuchiya (hirotakaster), "CoAP simple library for Arduino," v1.4.0, GitHub. [En línea]. Disponible: https://github.com/hirotakaster/CoAP-simple-library

[9] C. Amsüss, "aiocoap: The Python CoAP library." [En línea]. Disponible: https://aiocoap.readthedocs.io/

[10] N. O'Leary, "PubSubClient: Arduino client for MQTT." [En línea]. Disponible: https://pubsubclient.knolleary.net/

[11] B. Blanchon, "ArduinoJson," v7. [En línea]. Disponible: https://arduinojson.org/

[12] S. I. Soto Ortiz, "Guías de laboratorio del Tema 4: Servidor CoAP, API REST y AWS IoT Core con mTLS," ITSOEH, 2026.
