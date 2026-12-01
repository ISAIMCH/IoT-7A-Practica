# 📝 Reporte de Práctica: Servidor CoAP en ESP32 con Arduino IDE

**Institución:** Instituto Tecnológico Superior del Occidente del Estado de Hidalgo
**División:** Ingeniería en Tecnologías de la Información y Comunicaciones
**Profesor:** Prof. Saúl Isaí Soto Ortiz
**Alumno(s):** _[nombre(s)]_
**Fecha:** 10 de noviembre de 2026

---

## 1. Objetivo

Configurar una ESP32 como servidor CoAP con dos recursos (`/sensor` y `/led`), validar la comunicación desde un cliente externo en Python (`aiocoap`) e interpretar los campos del protocolo observados en el tráfico real.

## 2. Entorno utilizado

| Elemento | Detalle |
| :--- | :--- |
| Placa | ESP32-C6 (ROM `esp32c6-20220919`) |
| IDE | Arduino IDE 2.x con soporte ESP32 de Espressif |
| Librería servidor | CoAP simple library (hirotakaster) v1.4.0 |
| Cliente | Python 3.13 + `aiocoap` |
| Red | Zona con cobertura inalámbrica móvil "SebasLap" (2.4 GHz, rango 192.168.137.0/24) |
| IP del servidor CoAP | `192.168.137.31` (en una sesión anterior fue `192.168.137.33`) |
| Puerto | UDP 5683 |

Archivos entregados:

| Archivo | Descripción |
| :--- | :--- |
| `Servidor_CoAP_ESP32/Servidor_CoAP_ESP32.ino` | Servidor CoAP con la corrección del Token (sección 4.3) y los dos retos (sección 7.1) |
| `cliente_coap.py` | Cliente original del laboratorio (P1 y P2) |
| `cliente_coap2.py` | Cliente ampliado que ejecuta P1, P2, P3 y P4 e imprime los campos CoAP |
| `cliente_retos.py` | Pruebas de los retos opcionales (LED integrado y sensor interno) |
| `evidencias/salida_cliente_coap2.txt` | Salida de la ejecución de las cuatro pruebas |
| `evidencias/salida_cliente_retos.txt` | Salida de la ejecución de los retos |

---

## 3. Puesta en marcha (evidencia: 15 pts)

Salida del Monitor Serie a 115200 baudios después de presionar RST:

```
ESP-ROM:esp32c6-20220919
rst:0x1 (POWERON),boot:0x1c (SPI_FAST_FLASH_BOOT)
...
Conectando a Wi-Fi............
Conectado a la red
Dirección IP del Servidor CoAP: 192.168.137.33
```

> 📷 _[Insertar captura del Monitor Serie mostrando la IP asignada]_

---

## 4. Problemas encontrados y solución

Antes de que las pruebas funcionaran se presentaron tres problemas. Cada uno se aisló cambiando una sola cosa a la vez, como indica la regla del laboratorio.

### 4.1 El firewall de Windows bloqueaba las respuestas UDP

- **Síntoma:** el cliente se quedaba esperando (*timeout*) aunque la ESP32 respondía al `ping`.
- **Causa:** existían reglas del Firewall de Windows que bloqueaban la entrada a `python.exe` en el perfil **Público**, y la red Wi-Fi estaba clasificada como Pública.
- **Solución:** se cambió la red a **Privada** y se eliminaron las reglas de bloqueo de Python.

### 4.2 La PC y la ESP32 estaban en redes distintas

- **Síntoma:** `ping` respondía *Destination host unreachable* y el cliente terminaba con `ConRetransmitsExceeded`.
- **Causa:** la PC se reconectó automáticamente a otra red ("1guano" y luego "Docentes-ITSOEH"), mientras la ESP32 seguía en "SebasLap". Las zonas con cobertura de Windows usan siempre el rango `192.168.137.x`, así que las dos IP *parecían* estar en la misma red aunque no lo estaban.
- **Solución:** conectar la PC a "SebasLap" y desactivar la conexión automática a las otras redes.
- **Lección:** que dos IP compartan el prefijo no garantiza que estén en la misma red. Hay que comprobar el **SSID**.

### 4.3 La respuesta del servidor no incluía el Token

- **Síntoma:** con la PC y la ESP32 en la misma red, `aiocoap` seguía sin aceptar las respuestas.
- **Diagnóstico:** se envió a mano un `GET /sensor` **sin Token** usando un socket UDP, y la ESP32 sí respondió:
  ```
  60 45 12 34 c2 00 00 ff 54 65 6d 70 3a 20 32 35 2e 39 30 20 43
  ACK 2.05 MID=0x1234       0xFF  "Temp: 25.90 C"
  ```
  El problema era el Token. `aiocoap` siempre envía un Token y empareja la respuesta por ese campo. La versión corta `coap.sendResponse(ip, port, messageid, payload)` del código original **no lo devuelve**, así que el cliente descartaba la respuesta como si no fuera suya.
- **Solución:** en los dos *callbacks* se usó la versión completa de `sendResponse`, que devuelve el Token de la petición:
  ```cpp
  coap.sendResponse(ip, port, packet.messageid,
                    respuesta.c_str(), respuesta.length(),
                    COAP_CONTENT, COAP_TEXT_PLAIN,
                    packet.token, packet.tokenlen);
  ```
- **Limitación de la librería:** para rutas no registradas, CoAPSimple genera el 4.04 internamente (`coap-simple.cpp`, línea 424) con `NULL, 0` como Token. Ese caso no se puede corregir desde el `.ino`. Por eso, en `cliente_coap2.py` la prueba P3 se arma byte por byte y **sin Token**.

---

## 5. Resultados de las pruebas

Salida completa en `evidencias/salida_cliente_coap2.txt`.

| # | Petición | Resultado obtenido | Tiempo | ¿Cumple? |
| :--- | :--- | :--- | :---: | :---: |
| **P1** | `GET coap://192.168.137.31/sensor` | `2.05 Content` — `Temp: 25.80 C` | 0.58 s | ✅ |
| **P2** | `POST coap://192.168.137.31/led`, payload `ON` | `2.05 Content` — `Estado: OK desde ESP32 CoAP Server` | 0.32 s | ✅ |
| **P3** | `GET coap://192.168.137.31/temperatura` | `4.04 Not Found` | 0.05 s | ✅ |
| **P4** | `GET /sensor` × 5 | 5 valores distintos dentro del rango | — | ✅ |

### P1: GET /sensor (20 pts)

```
Código: 2.05 Content   Payload: Temp: 25.80 C   (0.58 s)
   tipo=ACK  código=2.05 Content  MID=0x40E6  token=8d13
```

> 📷 _[Insertar captura de la terminal con la respuesta de P1]_

### P2: POST /led (20 pts)

```
Código: 2.05 Content   Payload: Estado: OK desde ESP32 CoAP Server   (0.32 s)
   tipo=ACK  código=2.05 Content  MID=0x40E7  token=8d14
```

En el Monitor Serie de la ESP32 debe aparecer:
```
Petición CoAP recibida en /led
Payload recibido: ON
```

> 📷 _[Insertar captura de la terminal Y del Monitor Serie con "Payload recibido: ON"]_

### P3: ruta inexistente (parte de 15 pts)

```
Código: 4.04 Not Found   (0.05 s)
   tipo=ACK  MID=0x0303  token=(vacío)  tamaño=7 bytes  bytes=60 84 03 03 c2 ff ff
```

**¿Por qué ocurre?** No es un fallo del código. En `setup()` solo se registraron dos recursos, `coap.server(callback_led, "led")` y `coap.server(callback_sensor, "sensor")`. Cuando llega una petición con `Uri-Path = "temperatura"`, CoAPSimple no encuentra un *callback* asociado a ese nombre y responde **4.04 Not Found**, el equivalente a un HTTP 404. El byte `0x84` de la respuesta es justamente el código: clase 4 (`100`) y detalle 04 (`00100`).

> 📷 _[Insertar captura de la respuesta 4.04]_

### P4: cinco lecturas de /sensor (parte de 15 pts)

| Lectura | Temperatura | Message ID | Tiempo de respuesta |
| :---: | :---: | :---: | :---: |
| 1 | 28.60 °C | 0x40E8 | 0.25 s |
| 2 | 28.00 °C | 0x40E9 | 0.01 s |
| 3 | 29.70 °C | 0x40EA | 0.01 s |
| 4 | 26.80 °C | 0x40EB | 0.08 s |
| 5 | 25.40 °C | 0x40EC | 0.09 s |

Los cinco valores son distintos y están dentro del rango esperado (25.4 a 30.3 °C), lo que confirma que se habló con nuestra placa y que cada petición ejecuta de nuevo `random()` en el *callback*. El Message ID aumenta de uno en uno: cada petición es un mensaje nuevo.

> 📷 _[Insertar captura de la tabla de P4]_

---

## 6. Análisis del tráfico (Wireshark, 15 pts)

> ⚠️ **Pendiente de captura.** Se intentó capturar con `tshark` en la interfaz Wi-Fi, pero la PC cambió de red durante la prueba y no se registró el tráfico CoAP. Hay que repetir la captura en Wireshark con el filtro `coap` mientras se ejecuta `python cliente_coap2.py`.
>
> 📷 _[Insertar captura de Wireshark con el par petición/respuesta de P1]_

Mientras tanto, los campos se identificaron con los bytes crudos obtenidos por socket y con los datos que reporta `aiocoap`:

**Respuesta a `GET /sensor` (bytes reales):**

| Bytes | Campo | Valor | Significado |
| :--- | :--- | :--- | :--- |
| `60` | Ver / T / TKL | `01 10 0000` | Versión 1, tipo **ACK**, Token de 0 bytes |
| `45` | Code | `010 00101` | **2.05 Content** |
| `12 34` | Message ID | `0x1234` | Igual al de la petición (`0x1234`) |
| `c2 00 00` | Opción | Content-Format = 0 | `text/plain` |
| `ff` | Marcador | — | A partir de aquí va el payload |
| `54 65 … 43` | Payload | `Temp: 25.90 C` | 13 bytes de texto |

Tamaño del mensaje CoAP: **21 bytes** sin Token y **23 bytes** con el Token de 2 bytes que usa `aiocoap`.

**Datos para llenar al tener la captura de Wireshark:**

| Campo | Petición (P1) | Respuesta (P1) |
| :--- | :--- | :--- |
| Tipo | CON | ACK |
| Código | 0.01 GET | 2.05 Content |
| Message ID | _[anotar]_ | _[igual al de la petición]_ |
| Token | _[anotar]_ | _[igual al de la petición]_ |
| Payload | — | `Temp: XX.XX C` |

---

## 7. Preguntas de análisis (15 pts)

**1. ¿Por qué CoAP puede permitirse usar UDP si UDP no garantiza la entrega? ¿Qué lo compensa y cuándo no se usa?**

CoAP pone la fiabilidad en la capa de aplicación y solo cuando hace falta. Los mensajes **CON** exigen un ACK; si no llega, el cliente reenvía el mismo mensaje con el mismo Message ID y espera cada vez más tiempo entre intentos. Lo vimos en la práctica: con la red inestable, `aiocoap` reintentó varias veces antes de rendirse con `ConRetransmitsExceeded`. En los mensajes **NON** no hay ACK ni reintentos, porque perder una lectura periódica no es grave. Así se evita el costo de TCP (*handshake*, control de flujo, conexión abierta) en todos los mensajes que no lo necesitan.

**2. ¿La respuesta de `/sensor` fue un ACK independiente o viajó "a cuestas" (*piggyback*)?**

Viajó **a cuestas**. El primer byte de la respuesta (`0x60`) indica tipo ACK, y ese mismo mensaje trae el código 2.05 y el payload `Temp: …`. Si hubiera sido un ACK independiente, se habrían visto dos mensajes: un ACK vacío (código 0.00) y después otro mensaje CON o NON con el contenido. CoAPSimple siempre contesta de inmediato dentro del ACK.

**3. ¿Qué campo permitió saber que la respuesta correspondía a nuestra petición?**

El **Token**, junto con el **Message ID**. El Message ID empareja el ACK con su CON (enviamos `0x1234` y volvió `0x1234`), y el Token empareja la *respuesta* con la *petición*. En esta práctica la importancia del Token quedó clara: mientras el servidor no lo devolvía, `aiocoap` descartaba respuestas correctas porque no podía confirmar que eran suyas. Al devolver `packet.token` la comunicación funcionó (por ejemplo, petición y respuesta con token `8d13`).

**4. Tamaño de la respuesta CoAP comparado con HTTP**

La respuesta de P1 ocupa **23 bytes** de CoAP: 4 de cabecera, 2 de Token, 3 de opción, 1 de marcador y 13 de payload. Con las cabeceras UDP (8 bytes) e IPv4 (20 bytes) son **51 bytes** en la red. Un intercambio HTTP/1.1 equivalente necesita el *handshake* TCP (3 segmentos), una petición con cabeceras de unos 100 a 200 bytes, una respuesta con cabeceras de unos 150 bytes o más, y el cierre de la conexión. En total son varios cientos de bytes y al menos 7 paquetes, contra **2 datagramas** en CoAP.

**5. Bomba de riego con batería que reporta humedad cada minuto: ¿CON o NON?**

**NON** para los reportes de humedad. Si se pierde una lectura, la siguiente llega un minuto después, y con NON la radio transmite una vez y puede volver a dormir de inmediato, sin esperar un ACK ni hacer reintentos que gastan batería. En cambio, los **comandos** a la bomba (encenderla o apagarla) deben ser **CON**, porque perder un "OFF" podría inundar el cultivo o gastar agua.

**6. Riesgo de un servidor CoAP sin DTLS en una red compartida**

Todo viaja en **texto plano y sin autenticación**:
- **Espionaje:** cualquiera conectado al hotspot puede leer las temperaturas y los comandos con Wireshark, como hicimos nosotros.
- **Control no autorizado:** cualquier compañero en la misma red puede enviar `POST /led OFF` y el servidor lo obedece, porque no verifica quién lo envía.
- **Suplantación:** al usar UDP, un atacante puede falsificar la IP de origen o responder antes que la ESP32 con datos falsos.

En el laboratorio podría aprovecharlo cualquier alumno conectado a la misma red. DTLS añadiría cifrado y autenticación con claves o certificados.

---

## 7.1 Retos opcionales (puntos extra)

No se contaba con LED ni sensores externos, así que ambos retos se resolvieron con el hardware **integrado en la ESP32-C6**. El código está en `Servidor_CoAP_ESP32.ino` y las pruebas en `cliente_retos.py` (salida en `evidencias/salida_cliente_retos.txt`). En esta sesión la IP del servidor fue `192.168.137.39`.

> **Nota:** la sección 5 se ejecutó con la versión del código anterior a los retos. Por eso P2 respondió con el texto fijo `Estado: OK desde ESP32 CoAP Server` y P4 dio valores simulados entre 25.4 y 30.3 °C. Con el código actual, `/led` responde su estado real (`LED: ON`) y `/sensor` entrega la temperatura del chip.

### Reto 1: `/led` controla un LED real

En lugar de un LED externo en el GPIO 2 se usó el **LED RGB integrado (GPIO 8)** con `rgbLedWrite()`. Ahora el *callback* interpreta el payload, cambia el LED y responde con su **estado real**:

```cpp
if (packet.code == COAP_GET) {
  codigo = COAP_CONTENT;                            // solo consulta
} else if (payloadStr.equalsIgnoreCase("ON")) {
  rgbLedWrite(RGB_BUILTIN, 0, RGB_BRIGHTNESS, 0);   // verde
  ledEncendido = true;
} else if (payloadStr.equalsIgnoreCase("OFF")) {
  rgbLedWrite(RGB_BUILTIN, 0, 0, 0);                // apagado
  ledEncendido = false;
} else {
  codigo = COAP_BAD_REQUEST;                        // orden inválida
}
```

| Petición | Código | Respuesta | LED en la placa |
| :--- | :--- | :--- | :--- |
| `GET /led` | 2.05 Content | `LED: OFF` | Apagado |
| `POST /led "ON"` | **2.04 Changed** | `LED: ON` | 🟢 Verde |
| `GET /led` | 2.05 Content | `LED: ON` | 🟢 Verde |
| `POST /led "OFF"` | **2.04 Changed** | `LED: OFF` | Apagado |
| `POST /led "BLINK"` | **4.00 Bad Request** | `Error: usa ON u OFF` | Sin cambio |
| `GET /led` | 2.05 Content | `LED: OFF` | Apagado |

Mejoras respecto al código original:
- La respuesta refleja el **estado real** del actuador y no un texto fijo.
- Se usa el código correcto para cada caso: **2.04 Changed** cuando el POST modifica el recurso, **2.05 Content** cuando solo se consulta y **4.00 Bad Request** cuando la orden no es válida.
- El mismo recurso atiende dos métodos: `GET` lee el estado y `POST` lo cambia, como en REST.

> 📷 _[Insertar foto de la placa con el LED verde encendido y captura de la terminal]_

### Reto 2: sensor real

Se reemplazó la temperatura simulada por el **sensor de temperatura interno del chip**:

```cpp
// Antes (simulado):
// float temperatura = 25.4 + (random(0, 50) / 10.0);
// Ahora (lectura real):
float temperatura = temperatureRead();
String respuesta = "Temp: " + String(temperatura, 1) + " C";
```

| Lectura | Temperatura |
| :---: | :---: |
| 1 | 31.6 °C |
| 2 | 30.6 °C |
| 3 | 32.6 °C |
| 4 | 32.6 °C |
| 5 | 32.6 °C |

**Qué cambió y qué no:**
- **Cambió** una sola línea, la que obtiene el valor: `random()` se sustituyó por `temperatureRead()`.
- **No cambió** nada más: ni el nombre del recurso (`/sensor`), ni el método (`GET`), ni el formato de respuesta (`Temp: XX.X C`), ni el código del cliente. El cliente no nota la diferencia; eso es la **abstracción por recursos** de CoAP/REST.

Observaciones:
- Las lecturas son más estables que las simuladas: varían poco entre sí, como pasa con un sensor real.
- Salen unos grados por encima de la temperatura ambiente porque el sensor mide el **chip**, que se calienta con el uso del Wi-Fi. Para medir el ambiente se necesitaría un sensor externo como el DHT22.

> 📷 _[Insertar captura de la terminal con las lecturas del Reto 2]_

---

## 8. Conclusiones

- La ESP32 funcionó como servidor CoAP con dos recursos y respondió en fracciones de segundo, con mensajes de alrededor de 20 bytes y sin abrir ninguna conexión.
- La mayoría de los problemas fueron **de red**, no de código: el firewall, el perfil de red y, sobre todo, que la PC y la placa estuvieran en el mismo SSID. Comprobar la red antes de tocar el código ahorra mucho tiempo.
- El **Token** no es un campo decorativo. Si el servidor no lo devuelve, un cliente que cumple el RFC 7252 descarta la respuesta. La versión corta de `sendResponse` de CoAPSimple no lo hace, y la respuesta 4.04 automática de la librería tampoco.
- La fiabilidad en CoAP se decide en cada mensaje (CON o NON), y los reintentos del cliente se observaron directamente cuando la red fallaba.
- Sin DTLS, el servidor queda expuesto a cualquiera que esté en la red. Es un buen ejercicio de laboratorio, pero no sirve para producción.

## 9. Lista de evidencias pendientes

- [ ] Captura del Monitor Serie con la IP asignada (sección 3)
- [ ] Captura de P1 (sección 5)
- [ ] Captura de P2: terminal y Monitor Serie con `Payload recibido: ON` (sección 5)
- [ ] Captura de P3 (sección 5)
- [ ] Captura de P4 (sección 5)
- [ ] Captura de Wireshark y tabla de la sección 6 completada
- [ ] Foto del LED verde encendido y captura del Reto 1 (sección 7.1)
- [ ] Captura de las lecturas del Reto 2 (sección 7.1)
- [ ] Nombre(s) del alumno o alumnos en el encabezado

## Referencias

- Shelby, Z., Hartke, K. y Bormann, C. (2014). *The Constrained Application Protocol (CoAP)*, RFC 7252, IETF.
- hirotakaster. *CoAP simple library* v1.4.0 para Arduino.
- Amsüss, C. *aiocoap: The Python CoAP library*.
