# 📘 Práctica de Laboratorio: ESP32 a AWS IoT Core con MQTT sobre mTLS

**Institución:** Instituto Tecnológico Superior del Occidente del Estado de Hidalgo
**División:** Ingeniería en Tecnologías de la Información y Comunicaciones
**Elaborado por:** Prof. Saúl Isaí Soto Ortiz

---

## 📖 Introducción

En las prácticas anteriores el tráfico de la ESP32 se quedaba dentro de la red local: un servidor CoAP sobre UDP sin cifrar y una API REST sobre HTTP en texto plano. Funcionaban, pero cualquier equipo de la misma red podía escuchar —o suplantar— a la placa. Esta práctica da el salto que separa un prototipo de laboratorio de un sistema IoT real: **sacar la telemetría a la nube, por un canal cifrado y con autenticación en ambos sentidos**.

El destino es **AWS IoT Core**, el broker MQTT administrado de Amazon. La ESP32 se conecta por el puerto **8883** usando **MQTT sobre TLS con autenticación mutua (mTLS)**: el servidor demuestra quién es con su certificado, y el dispositivo también. No hay usuarios ni contraseñas: la identidad de cada nodo es un **certificado X.509** con su clave privada, y lo que ese nodo tiene permitido hacer lo define una **política de seguridad** escrita en JSON.

El flujo completo de la práctica es bidireccional:

| Dirección | Topic | Contenido |
| :--- | :--- | :--- |
| ESP32 → Nube (telemetría) | `esp32/<Thing>/telemetria` | JSON cada 10 s: temperatura interna, RSSI, memoria libre, estado del LED |
| Nube → ESP32 (comandos) | `esp32/<Thing>/comandos` | Texto `ON` / `OFF` que enciende y apaga el LED integrado (GPIO 2) |

**Duración estimada:** 2 sesiones de laboratorio (90–120 min en total).
**Entregable:** reporte con evidencias de las pruebas (sección 9) y respuestas de análisis (sección 11).

### 🎯 Objetivo

Comprender cómo un dispositivo restringido establece una sesión segura con una plataforma IoT en la nube, provisionando su identidad criptográfica y sus permisos, y verificar la comunicación en ambos sentidos.

Al terminar, el alumno será capaz de:

- Explicar la diferencia entre TLS y mTLS, y qué presenta cada parte durante el *handshake*.
- Provisionar un dispositivo en AWS IoT Core: crear el *Thing*, su certificado X.509 y una política de **mínimos privilegios**.
- Explicar por qué la sincronización NTP es un requisito previo del TLS y diagnosticar su falla.
- Publicar telemetría en JSON y recibir comandos por MQTT, verificando ambos flujos en la consola de AWS y con un cliente de escritorio.
- Demostrar con una prueba negativa que la política impide operar fuera del espacio de topics propio.

> **Regla de oro del laboratorio:** un paso a la vez y una evidencia por paso. Si algo falla, cambia una sola cosa y vuelve a probar; si cambias tres, no sabrás cuál era el problema.

> **Regla de seguridad (no negociable):** la clave privada es la identidad de tu dispositivo. **Jamás** se sube a un repositorio, se comparte por mensajería ni aparece en una captura del reporte. Una clave publicada queda comprometida para siempre: el certificado debe desactivarse y regenerarse. Por eso este repositorio solo contiene **plantillas vacías**.

---

## 📁 Archivos de este repositorio

Siguiendo la estructura de los demás laboratorios de este autor, los archivos están en la raíz del repositorio, listos para descargar:

| Archivo | Contenido |
| :--- | :--- |
| `README.md` | Esta práctica completa: teoría, procedimiento en AWS, pruebas y rúbrica. |
| `ESP32_AWS_IoT.ino` | Sketch principal, comentado línea por línea. |
| `credenciales.h` | **Plantilla** de configuración: Wi-Fi, endpoint de AWS y nombre del Thing. |
| `certificados.h` | **Plantilla** para pegar la CA raíz, el certificado y la clave que descarga cada equipo. |
| `politica_aws_iot.json` | Política de mínimos privilegios lista para pegar en AWS (una sola sirve para todos los equipos). |
| `cliente_aws.py` | Cliente MQTT en Python con el mismo certificado: recibe telemetría y envía comandos. Requiere `pip install paho-mqtt`. |
| `.gitignore` | Impide que los archivos ya rellenados con secretos se suban a un repositorio por accidente. |

Para descargar todo el laboratorio: **Code → Download ZIP**, o descarga cada archivo con el botón *Raw*.

> Nota sobre las plantillas: en este repositorio `credenciales.h` y `certificados.h` se subieron de forma forzada **como plantillas vacías**. En tu copia de trabajo, el `.gitignore` hará que git ignore tus versiones ya rellenadas: así debe ser.

---

## 🛠 2. Materiales y requisitos previos

### Hardware

- 1 tarjeta de desarrollo ESP32 (NodeMCU / DevKit).
- 1 cable USB **de datos** (muchos cables de carga no transmiten datos: es la causa núm. 1 de que la placa no aparezca).
- 1 computadora (Windows, macOS o Linux).
- Red Wi-Fi de **2.4 GHz** con salida a Internet. La ESP32 no se conecta a redes de 5 GHz, y esta práctica necesita Internet de verdad: NTP (UDP 123) y el endpoint de AWS (TCP 8883).

### Software y cuentas

- Arduino IDE (versión 2.x recomendada) con el soporte para tarjetas ESP32 instalado.
- Librería **PubSubClient** (de Nick O'Leary) desde el Administrador de Librerías.
- **Cuenta de AWS** con acceso a AWS IoT Core (una por equipo). El registro pide una tarjeta como verificación de identidad, pero el nivel gratuito cubre de sobra el volumen de mensajes de esta práctica: **antes de crear cualquier recurso, sigue el blindaje contra gastos de la sección 5** (presupuesto de gasto cero y alertas del nivel gratuito), y al terminar el curso borra tus Things y certificados para no dejar recursos huérfanos.
- Python 3 con `paho-mqtt` para el cliente de la sección 8 (`pip install paho-mqtt`).
- Los tres archivos que AWS genera para tu dispositivo (se descargan en la sección 5): la CA raíz de Amazon, el certificado del dispositivo y su clave privada.

> Antes de empezar: elige **una sola región de AWS** (se sugiere **US East (N. Virginia) `us-east-1`**) y trabaja todo —Thing, certificado, política y endpoint— en esa región. Mezclar regiones es la causa más común de "todo está bien pero no conecta".

---

## 🧠 3. Marco teórico

### 3.1 MQTT en dos ideas: topics y publicar/suscribir

MQTT es un protocolo de mensajería ligero pensado para dispositivos con poco ancho de banda. No hay conexiones punto a punto entre dispositivos: todos hablan con un intermediario, el **broker** (aquí, AWS IoT Core), y se comunican por **topics**, rutas de texto como `esp32/ESP32_Mesa_03/telemetria`.

- **Publicar**: un cliente envía un mensaje a un topic. No sabe (ni le importa) quién lo leerá.
- **Suscribirse**: un cliente declara interés en un topic y el broker le entrega copia de cada mensaje que llegue a él.

Cada mensaje puede llevar un nivel de **calidad de servicio (QoS)**: QoS 0 "como mucho una vez" (se envía y se olvida; puede perderse), QoS 1 "al menos una vez" (el broker confirma y puede duplicar) y QoS 2 "exactamente una vez". En esta práctica PubSubClient publica en QoS 0: para telemetría que se repite cada 10 s es razonable; en las preguntas de análisis discutirás si lo es también para los comandos.

### 3.2 TLS y mTLS: quién se identifica ante quién

**TLS** cifra el canal y permite al cliente comprobar que el servidor es quien dice ser, porque el servidor presenta un **certificado X.509** firmado por una autoridad certificadora (CA) en la que el cliente confía. Es lo que usa HTTPS: tu navegador valida al banco, pero el banco no recibe ningún certificado tuyo.

**mTLS** (*mutual* TLS) agrega la vuelta: el servidor también exige un certificado al cliente, firmado por una CA que el servidor reconoce, y el cliente demuestra poseer la **clave privada** correspondiente. Resultado: ambos extremos están cifrados **y** autenticados, sin contraseñas.

```
ESP32 (cliente)                                    AWS IoT Core (servidor)
    |--- ClientHello ---------------------------------->|
    |<-- Certificado del servidor (firmado por Amazon) -|  La ESP32 lo valida
    |                                                   |  con la CA raíz cargada
    |<-- "Presenta tu certificado" ---------------------|
    |--- Certificado del dispositivo + prueba de -------|  AWS valida la firma
    |    posesión de la clave privada                   |  y revisa la POLÍTICA
    |=== Canal cifrado: MQTT sobre el puerto 8883 ======|
```

Las tres piezas que la ESP32 carga antes de conectar tienen cada una un papel:

| Pieza | Archivo de AWS | Pregunta que responde |
| :--- | :--- | :--- |
| CA raíz de Amazon | `AmazonRootCA1.pem` | ¿En quién confío para validar al servidor? |
| Certificado del dispositivo | `*-certificate.pem.crt` | ¿Quién soy? (mi identidad pública) |
| Clave privada | `*-private.pem.key` | Lo demuestro: solo yo puedo firmar con ella |

### 3.3 El reloj manda: NTP antes que TLS

Todo certificado tiene ventana de validez: "válido desde el 17-nov-2026 hasta el 31-dic-2049". La ESP32 arranca sin saber la hora (su reloj parte de 1970). Si intenta el *handshake* así, el certificado de AWS parece "aún no válido" y la conexión muere antes de empezar, con un error genérico que no menciona la hora. Por eso el sketch **sincroniza por NTP primero y reintenta de verdad** si el servidor de hora no responde. Cuando veas un `rc=-2` en esta práctica, tu primer sospechoso es el reloj, no los certificados.

### 3.4 Las piezas de AWS IoT Core

| Pieza | Qué es | Analogía |
| :--- | :--- | :--- |
| **Thing** (Objeto) | La ficha del dispositivo en la nube: su nombre es su identidad administrativa | El expediente del alumno |
| **Certificado X.509** | La identidad criptográfica; se adjunta (*attach*) al Thing | La credencial con fotografía |
| **Política (Policy)** | Documento JSON adjunto al certificado: qué acciones (`iot:Connect`, `iot:Publish`, `iot:Subscribe`, `iot:Receive`) y sobre qué recursos (Client ID, topics) | El reglamento de qué puertas puede abrir esa credencial |
| **Endpoint** | La dirección del broker de **tu** cuenta en **tu** región: `xxxx-ats.iot.<region>.amazonaws.com` | La dirección del plantel |
| **MQTT Test Client** | Cliente web de la consola para ver mensajes en vivo y publicar a mano | El monitor serie, pero de la nube |

### 3.5 La política de esta práctica: mínimos privilegios con variables

La política ingenua que circula en tutoriales es `"Action": "iot:*", "Resource": "*"` —todo permitido— y funciona… igual que funcionaría dejar la credencial con acceso a todo el plantel. En su lugar, `politica_aws_iot.json` usa **variables de política**: el texto `${iot:Connection.Thing.ThingName}` lo sustituye AWS, al momento de conectar, por el nombre del Thing dueño del certificado. Así, **una sola política sirve a todo el grupo** y, al mismo tiempo, cada equipo queda encerrado en su propio espacio:

- Solo puede **conectar** usando como Client ID su propio nombre de Thing.
- Solo puede **publicar** en `esp32/<su Thing>/telemetria`.
- Solo puede **suscribirse y recibir** de `esp32/<su Thing>/comandos`.

Para que la variable se resuelva, el certificado debe estar **adjunto al Thing** y la política **adjunta al certificado**: el procedimiento de la sección 5 lo deja así. En la prueba P5 comprobarás que el encierro funciona intentando salir de él.


---

## 🔌 4. Esquema de funcionamiento y flujo de información

```
ESP32 (nodo)                     AWS IoT Core                       Consola / PC
Wi-Fi + NTP                      Broker MQTT (puerto 8883)          MQTT Test Client
Certificado X.509      mTLS      Valida certificado + política      cliente_aws.py
        |        <========== canal cifrado ==========> |
        |--- PUBLISH esp32/<Thing>/telemetria -------->|---> se ve en vivo (P2)
        |<-- PUBLISH esp32/<Thing>/comandos -----------|<--- "ON" / "OFF" (P3)
        v
   LED GPIO 2 + Monitor Serie (115200)
```

### El viaje de un mensaje de telemetría, en 6 pasos

1. **Arranque:** la ESP32 se conecta al Wi-Fi y sincroniza su reloj por NTP.
2. **Handshake mTLS:** presenta su certificado, AWS lo valida, revisa la política adjunta y se establece el canal cifrado sobre el puerto 8883.
3. **Suscripción:** al conectar, la placa se suscribe a su topic de comandos y queda escuchando.
4. **Publicación:** cada 10 s construye un JSON con sus lecturas y lo publica en su topic de telemetría.
5. **Distribución:** el broker entrega el mensaje a quien esté suscrito a ese topic: el MQTT Test Client de la consola (o el cliente Python).
6. **Vuelta:** un `ON` publicado en el topic de comandos viaja en sentido contrario; el *callback* de la placa enciende el LED y la siguiente telemetría ya reporta `"led":true`.

**Idea clave para el reporte:** en MQTT el emisor y el receptor nunca se conocen; se conocen los topics. La identidad no está en el mensaje: está en el certificado con el que se abrió la sesión, y los permisos, en la política.

---

## ☁️ 5. Configuración en AWS IoT Core, paso a paso

Todo ocurre en la consola de AWS, servicio **AWS IoT Core**, en la región elegida.

**Antes de empezar (cuenta, tarjeta y región).** Necesitas una cuenta de AWS: se crea en [aws.amazon.com](https://aws.amazon.com) con un correo y una tarjeta. **Ojo con la tarjeta: AWS la pide para verificar tu identidad al abrir la cuenta, pero esta práctica está diseñada para vivir completa en el nivel gratuito (Free Tier)**, cuyo volumen de mensajes de IoT Core alcanza de sobra: en el laboratorio publicarás un mensaje cada 10 s, es decir, unos 360 por hora de sesión. La tarjeta no debería recibir ningún cargo **si configuras tu cuenta como se indica aquí abajo y borras los recursos al terminar**. Ya dentro de la consola, revisa el **selector de región de la esquina superior derecha** y déjalo en **US East (N. Virginia) `us-east-1`** (o la región que tu profesor indique): el Thing, el certificado, la política y el endpoint deben quedar **todos en esa misma región**, y la consola no avisa si creas algo en otra.

**Blinda tu cuenta contra gastos (hazlo ANTES de crear el Thing, toma 3 minutos):**

1. **Crea un presupuesto de gasto cero.** En la consola busca el servicio **AWS Budgets** → **Create budget** → elige la plantilla **Zero spend budget** (presupuesto de gasto cero) y registra tu correo. Si cualquier servicio intenta cobrar **un solo centavo**, AWS te avisará por correo: es tu alarma temprana.
2. **Activa las alertas del nivel gratuito.** En **Billing → Billing preferences** marca **Receive AWS Free Tier usage alerts** con tu correo. Así AWS te avisa si el consumo de algún servicio se acerca al límite gratuito.
3. **Trabaja en una sola región.** Los recursos olvidados en otras regiones son la causa clásica de cargos sorpresa. Todo lo de esta práctica vive en la región elegida, sin excepción.
4. **Crea solo lo que la práctica pide:** un Thing, un certificado y una política. No actives servicios adicionales "para probar" (bases de datos, servidores, almacenamiento): varios cobran por hora aunque no los uses.
5. **No dejes la placa publicando por días.** La práctica se evalúa en el laboratorio; al terminar la sesión, apaga la ESP32. Y al concluir el curso, **borra** tu Thing, **desactiva y borra** tu certificado y **borra** la política: recurso borrado no genera consumo ni queda huérfano.
6. **Verifica tu consumo cuando quieras.** En **Billing → Free tier** puedes ver en cualquier momento cuánto llevas usado de IoT Core contra el límite gratuito: durante esta práctica debe verse siempre en una fracción mínima.

1. **Crear el Thing.** Menú lateral: **Manage → All devices → Things → Create things**. Elige *Create single thing*, escribe el nombre con la convención del laboratorio, **`ESP32_Mesa_##`** (sin espacios), en *Device shadow* elige **No shadow** y avanza.
2. **Certificado.** En *Configure device certificate* elige **Auto-generate a new certificate (recommended)** y avanza.
3. **Crear la política.** En *Attach policies*, clic en **Create policy**. Nombre sugerido: `Politica_ESP32_Lab`. En *Policy document* cambia a **JSON** y pega el contenido completo de **`politica_aws_iot.json`** de este repositorio, sin modificar nada: las variables se resuelven solas para cada equipo. Clic en **Create**.
4. **Adjuntar y crear.** De regreso en la pestaña del Thing, marca la política recién creada y clic en **Create thing**. Con esto, el certificado queda adjunto al Thing y la política adjunta al certificado: la cadena completa de la sección 3.5.
5. **Descargar las credenciales (momento crítico).** En la ventana emergente descarga **uno por uno** los tres archivos: el certificado del dispositivo (`*-certificate.pem.crt`), la clave privada (`*-private.pem.key`) y la **Amazon Root CA 1**. **No cierres la ventana sin descargarlos: la clave privada NO se puede volver a descargar; si la pierdes, hay que crear otro certificado.** Verifica además que el certificado quede **Active** (si aparece *Inactive*, actívalo desde su menú de acciones).
6. **Obtener el endpoint.** En **Settings** (menú lateral, abajo) copia el **Device data endpoint**: algo como `a1b2c3d4e5f6g7-ats.iot.us-east-1.amazonaws.com`. Ese texto va en `AWS_ENDPOINT` de tu `credenciales.h`.
7. **Preparar el cliente de prueba.** En **Test → MQTT test client** deja abierta la pestaña: ahí harás las pruebas P2 y P3.

| Archivo descargado | A dónde va | ¿Secreto? |
| :--- | :--- | :--- |
| `AmazonRootCA1.pem` | `AWS_CA_RAIZ` en `certificados.h` (y lo usa el cliente Python) | No |
| `*-certificate.pem.crt` | `AWS_CERT_DISPOSITIVO` en `certificados.h` | No (es público por diseño) |
| `*-private.pem.key` | `AWS_CLAVE_PRIVADA` en `certificados.h` | **SÍ: nunca se comparte** |

---

## ⚙️ 6. Configuración del entorno e instalación

1. Instala el soporte ESP32. En Arduino IDE: *Herramientas → Placa → Administrador de Tarjetas*, busca `"esp32"` (de Espressif Systems) e instálalo.
2. Instala **PubSubClient**: *Herramientas → Administrar Bibliotecas* (Ctrl + Mayús + I), busca **PubSubClient, de Nick O'Leary**.
3. Crea una carpeta de trabajo llamada `ESP32_AWS_IoT` y mete dentro los tres archivos del sketch con estos nombres exactos: **`ESP32_AWS_IoT.ino`**, **`credenciales.h`** y **`certificados.h`**. Arduino IDE solo compila juntos los archivos que viven en la misma carpeta que el `.ino`; al abrirlo, los `.h` aparecerán como pestañas.
4. Rellena **`credenciales.h`**: SSID y contraseña de la red de 2.4 GHz, tu endpoint (paso 6 de AWS) y el nombre de tu Thing, letra por letra.
5. Rellena **`certificados.h`**: pega el contenido completo de cada archivo descargado entre las marcas `BEGIN`/`END` que le corresponden (la plantilla ya trae las marcas: sustituye solo la línea de relleno).
6. Conecta la ESP32 por USB, selecciona *ESP32 Dev Module* (o tu modelo) y el puerto serie correcto.

### Lista de verificación antes de compilar

- [ ] Los tres archivos están en la **misma carpeta** y el `.ino` se llama `ESP32_AWS_IoT.ino`.
- [ ] El Monitor Serie quedará a **115200** baudios.
- [ ] `THING_NAME` coincide **exactamente** con el Thing de AWS (mayúsculas incluidas).
- [ ] El endpoint es el de **tu** cuenta y **tu** región, y termina en `-ats.iot.<region>.amazonaws.com`.
- [ ] Pegaste **cada certificado en su constante**: CA, certificado y clave son tres textos distintos.
- [ ] Tu `certificados.h` relleno **no** va a subirse a ningún repositorio (revisa el `.gitignore`).

### ¿Cómo se organiza el programa? `setup()` y `loop()`

```
ENCENDIDO / RST
        |
        v
setup()
  1. Inicia el puerto serie y el LED
  2. Construye los topics con el nombre del Thing
  3. Conecta el Wi-Fi
  4. Sincroniza el reloj por NTP  <- sin esto, el paso 5 fracasa
  5. conectarAWS(): carga certificados, abre mTLS y se suscribe
        |
        v
loop()  -- se repite para siempre --
  ¿Wi-Fi caído? -> reconectar Wi-Fi
  ¿MQTT caído?  -> un intento de reconexión cada 5 s (sin bloquear)
  clienteMQTT.loop() atiende latido y comandos
  cada 10 s -> publicarTelemetria()
```

**Error clásico:** "optimizar" el código quitando la sincronización NTP o metiendo un `delay()` largo en `loop()`. Lo primero mata el TLS; lo segundo deja comandos sin atender y el broker corta la sesión por falta de latido.

---

## 💻 7. El código, explicado por bloques

El código completo está en **`ESP32_AWS_IoT.ino`** con sus dos archivos compañeros. Léelo con los comentarios; aquí va el mapa de cada bloque y el porqué de sus decisiones:

- **`sincronizarHora()`:** configura NTP con desplazamiento **0 (UTC)** —la validación de certificados se hace contra la hora universal— y espera hasta que el reloj supere una fecha razonable, con hasta 3 rondas de reintento. Devuelve `true`/`false` y lo dice por el Monitor Serie.
- **`conectarAWS()`:** carga las tres piezas (`setCACert`, `setCertificate`, `setPrivateKey`), fija el servidor y el puerto 8883, **amplía el búfer MQTT a 512 bytes** (el *handshake* mTLS no cabe en los 256 por defecto de PubSubClient), fija el *keep-alive* en 60 s y conecta usando **el nombre del Thing como Client ID**, porque la política no admite otro. Si falla, imprime el código `rc` de PubSubClient y el detalle del error TLS: tu primera herramienta de diagnóstico.
- **`alRecibirComando()`:** es el *callback* de la suscripción. Copia el payload byte a byte agregando `'\0'` (los payloads MQTT no terminan en nulo), compara contra `"ON"`/`"OFF"` y actúa sobre el GPIO 2. Lo que no reconoce, lo ignora y lo dice.
- **`publicarTelemetria()`:** arma el JSON con `snprintf` en un búfer fijo de 256 bytes —tamaño controlado, sin sorpresas— con el sensor **interno** de temperatura del chip (`temperatureRead()`, valor aproximado), el RSSI del Wi-Fi, la RAM libre y el estado real del LED.
- **`loop()`:** reconexión **no bloqueante** temporizada con `millis()`: si la sesión cae, reintenta cada 5 s sin congelar el programa, y recupera primero el Wi-Fi si lo que cayó fue la red.

> Para discutir en clase: el tutorial típico de internet conecta con un `while (!client.connected())` que congela la placa hasta lograrlo. ¿Qué se pierde con ese enfoque si la red tarda 3 minutos en volver? ¿Qué gana el enfoque por `millis()` de esta práctica?

---

## 🐍 8. Un cliente en Python con la misma identidad

El MQTT Test Client sirve para mirar, pero un script permite operar el nodo desde la computadora. **`cliente_aws.py`** se conecta a AWS IoT Core **con los mismos tres archivos** que usa la ESP32 (TLS con certificado de cliente, vía `paho-mqtt`), se suscribe a tu telemetría y te deja escribir `ON`/`OFF` en la consola para el LED.

```bash
pip install paho-mqtt
python cliente_aws.py
```

Antes de correrlo, edita sus cinco valores de configuración: endpoint, nombre del Thing y las rutas a tus tres archivos descargados.

**Lo que debes observar al ejecutarlo (es materia de la prueba P4):** en cuanto el script conecta, **la ESP32 se desconecta**. La política solo permite el Client ID igual al nombre del Thing, este cliente usa ese mismo Client ID, y AWS IoT Core admite **una sola sesión por Client ID**: la sesión nueva expulsa a la anterior. Al cerrar el script, la ESP32 se reconecta sola en segundos gracias a la reconexión no bloqueante. No es una falla de tu código: es el broker haciendo cumplir una regla, y en la sección 11 explicarás cómo se resolvería en un sistema en producción.


---

## ✅ 9. Procedimiento de pruebas y validación

### 9.1 Puesta en marcha

1. Carga el sketch y abre el Monitor Serie a **115200** baudios.
2. Presiona RST y observa el arranque completo: Wi-Fi, sincronización NTP con la fecha impresa, y el intento de conexión a AWS.
3. No avances a las pruebas hasta leer **`¡Conexión mTLS establecida!`** y la suscripción al topic de comandos. Todo lo demás se construye sobre esa línea.

### 9.2 Pruebas obligatorias

| # | Acción | Resultado esperado | Evidencia a entregar |
| :--- | :--- | :--- | :--- |
| **P1** | Arrancar la ESP32 y observar el Monitor Serie | Wi-Fi conectado, reloj sincronizado con fecha real y `¡Conexión mTLS establecida!` | Captura del Monitor Serie con las tres etapas |
| **P2** | En el **MQTT Test Client**: *Subscribe to a topic* con `esp32/<tu Thing>/telemetria` | Un JSON nuevo cada ~10 s con `dispositivo`, `temperatura_c`, `rssi_dbm`, `heap_libre`, `led` y `contador` creciente | Captura del Test Client con al menos 3 mensajes |
| **P3** | En el Test Client: *Publish to a topic* en `esp32/<tu Thing>/comandos` con payload `ON` y luego `OFF` (texto plano) | El LED integrado enciende y apaga; el Monitor Serie registra `Comando recibido... -> LED ENCENDIDO/APAGADO`; la telemetría siguiente ya trae el nuevo valor de `led` | Foto o video corto del LED + captura del Monitor Serie |
| **P4** | Ejecutar `cliente_aws.py`: recibir telemetría, enviar `ON` y `OFF` desde la consola, y cerrar el script | El script muestra la telemetría y los comandos actúan; **la ESP32 se desconecta mientras el script vive y se reconecta al cerrarlo** | Captura de la consola del script + una frase explicando el fenómeno (se desarrolla en la pregunta 5) |
| **P5** | **Prueba negativa:** en `cliente_aws.py` cambia el Client ID por otro nombre (p. ej. `Invasor`) y vuelve a conectar; después, ya con el nombre correcto, intenta publicar al topic de telemetría de **otro** equipo | AWS **rechaza** la conexión con Client ID ajeno, y el mensaje al topic prohibido **no llega** (el broker corta la sesión que viola la política) | Capturas de ambos rechazos + qué regla de la política impidió cada uno |

**Criterio de práctica aprobada:** P1, P2 y P3 funcionan y están documentadas; P4 muestra el cliente operando el nodo; en P5 ambos intentos son rechazados y la explicación cita las reglas concretas de `politica_aws_iot.json` (no basta "no se pudo"). Si P1 falla, no es falta de intentos: es diagnóstico, y la sección 10 está ordenada por síntoma.

> En ninguna evidencia debe aparecer tu clave privada ni tu contraseña de Wi-Fi. Una captura que la muestre invalida la evidencia y obliga a regenerar el certificado.

### 9.3 Validación con el instructor: qué debes mostrar

**En vivo, en el laboratorio (sin editar nada frente al instructor):**

1. El Monitor Serie con el arranque completo de la placa y la línea **`¡Conexión mTLS establecida!`** (P1).
2. El **MQTT Test Client** recibiendo tu telemetría en tiempo real, con el `contador` avanzando (P2).
3. Publicar **`ON` y `OFF`** desde el Test Client y que el **LED de la placa física** responda en el momento (P3).
4. Si te lo pide: **reinicia la placa con el botón RST** y todo debe volver a funcionar solo, sin tocar el código ni la consola. Eso demuestra que la configuración quedó guardada en AWS y en tus archivos, no en un ajuste de último minuto.
5. El cliente **Python** recibiendo telemetría y enviando un comando (P4), si el instructor lo solicita.

**En el reporte (el entregable que se queda el instructor):**

- Las evidencias de **P1 a P5** exactamente como las pide la tabla de la sección 9.2, todas sin secretos visibles.
- En **P5**, la explicación citando **las reglas concretas de la política** que bloquearon cada intento (qué `Action` y qué `Resource`).
- Una captura de la **consola de AWS** con tu Thing creado y la política de mínimos privilegios adjunta a tu certificado (criterio de infraestructura de la rúbrica).
- Las respuestas a las **6 preguntas de análisis** de la sección 11.
- Por cada **reto** entregado: la evidencia que el reto indica **y** el párrafo de "qué falló durante las pruebas y cómo lo resolviste".

---

## 🛠️ 10. Solución de problemas frecuentes

| Síntoma | Causa más probable | Qué hacer |
| :--- | :--- | :--- |
| La ESP32 no aparece en el puerto serie | Cable USB solo de carga, o falta el controlador | Cambia el cable por uno de datos; prueba otro puerto USB |
| Puntos infinitos en "Conectando al Wi-Fi" | SSID/contraseña incorrectos o red de 5 GHz | Revisa mayúsculas; usa una red de 2.4 GHz con Internet |
| "No se pudo sincronizar el reloj" | La red bloquea NTP (UDP 123) o no hay Internet real | Prueba con el hotspot de un teléfono; sin hora no hay TLS |
| `rc=-2` al conectar a AWS | Canal seguro no abierto: hora sin sincronizar, certificados mal pegados o endpoint equivocado | Lee la línea `Error TLS:` que imprime el sketch; revisa en ese orden: hora → endpoint → pegado de certificados |
| `rc=5` (no autorizado) | Certificado **inactivo**, política no adjunta al certificado, o certificado no adjunto al Thing | En la consola: activa el certificado y verifica sus adjuntos (*Attachments*) |
| `rc=2` (Client ID rechazado) | `THING_NAME` no coincide con el Thing dueño del certificado | Compara letra por letra con la consola de AWS |
| Conecta, pero se desconecta al publicar | La política no permite ese topic (nombre distinto al del Thing) | Verifica que los topics se construyen con TU `THING_NAME`; es la P5 actuando sobre ti |
| La ESP32 se desconecta cuando abro el cliente Python | Mismo Client ID: AWS admite una sesión por Client ID | Es el comportamiento esperado (P4); cierra el script y la placa se reconecta sola |
| El Test Client no muestra mensajes | Suscripción a otro topic, otra región, o la placa no está publicando | Copia el topic desde el Monitor Serie; confirma la región de la consola |
| Compila mal: "credenciales.h: No such file" | Los `.h` no están en la carpeta del `.ino` | Deja los tres archivos juntos, como indica la sección 6 |
| El LED no responde pero la telemetría sí | Comandos publicados en un topic distinto o con comillas extra en el payload | Publica `ON` en texto plano, sin comillas, en `esp32/<tu Thing>/comandos` |

---

## ❓ 11. Preguntas de análisis

Responde en el reporte con tus propias palabras y citando lo que observaste en tus pruebas.

1. En HTTPS normal, ¿quién presenta certificado y quién lo valida? En esta práctica, ¿qué cambia con mTLS y qué ataque concreto (suplantación de un nodo) queda bloqueado por ese cambio?
2. Tu práctica entera depende de que el NTP responda antes del *handshake*. Explica la cadena completa: qué valida la ESP32 contra su reloj, qué fecha trae un certificado típico de AWS y por qué el error que se observa (`rc=-2`) no menciona la hora en ninguna parte.
3. Supón que un compañero sube su `certificados.h` ya rellenado a un repositorio público "solo un ratito" y lo borra después. ¿Por qué borrarlo no resuelve nada? ¿Qué puede hacer un atacante con ese material y cuál es la remediación correcta dentro de AWS?
4. La política usa la variable `${iot:Connection.Thing.ThingName}`. Explica cómo una sola política sirve a todos los equipos del grupo sin que un equipo pueda leer ni publicar en los topics de otro, y qué dos adjuntos (*attachments*) deben existir para que la variable se resuelva.
5. En P4, la ESP32 se desconectó al abrir el cliente Python. Explica la regla del broker que lo causó y propón dos formas de resolverlo en un sistema en producción donde la PC y el nodo deben estar conectados a la vez.
6. PubSubClient publica en QoS 0. Si se pierde un mensaje de telemetría, ¿qué se pierde en realidad? Si se pierde el comando `OFF` que apaga un actuador, ¿qué pasa? Elige y justifica el QoS que usarías para cada topic en un sistema real.

### Retos opcionales (puntos extra)

Cada reto vale **10 puntos extra** sobre la práctica (máximo 30). Como en los laboratorios anteriores: la evidencia es física y cada entrega incluye un párrafo con **qué falló durante las pruebas y cómo lo resolviste**.

**Reto 1: telemetría real con DHT22.**
Reutiliza el montaje de la práctica de API REST (DHT22 en el GPIO 15) y sustituye el sensor interno por lecturas reales de temperatura y humedad en el mismo JSON, conservando los demás campos. Documenta qué líneas de `publicarTelemetria()` cambiaron y cuáles no: la nube no nota la diferencia, y esa es la lección.

**Reto 2: alerta automática con una Regla de IoT.**
Crea una **IoT Rule** en AWS que escuche la telemetría de tu Thing y, cuando `temperatura_c` supere un umbral que definas, ejecute una acción real: republicar en un topic `esp32/<tu Thing>/alertas` o enviarte un correo con **SNS**. Evidencia: la alerta disparada a propósito (calienta el sensor o baja el umbral) y la regla mostrada en la consola.

**Reto 3: estado persistente con Device Shadow.**
Registra tu Thing **con shadow** y haz que la ESP32 reporte el estado del LED en el *shadow* cada vez que cambia, y que al reconectar lea el estado deseado (`desired`) y lo aplique. Evidencia: apaga la placa, cambia el `desired` desde la consola, enciéndela y muestra que arranca con el LED en el estado pedido.

---

## 🏆 Rúbrica de evaluación (100 puntos)

| Criterio | Puntos | Evidencia |
| :--- | :---: | :--- |
| Infraestructura AWS: Thing, certificado activo y política de mínimos privilegios adjunta | 15 | Capturas de la consola (sin clave privada) |
| P1: conexión mTLS establecida | 15 | Monitor Serie con Wi-Fi, NTP y conexión |
| P2: telemetría publicada y visible en la nube | 20 | Test Client con 3+ mensajes JSON |
| P3: comandos desde la nube y LED actuando | 20 | Foto/video del LED + Monitor Serie |
| P4: cliente Python operando el nodo | 10 | Consola del script con telemetría y comandos |
| P5: prueba negativa de seguridad interpretada | 10 | Capturas de ambos rechazos y reglas citadas |
| Preguntas de análisis | 10 | Respuestas fundamentadas en lo observado |

---

## 📝 12. Conclusiones

- La identidad en IoT industrial no es una contraseña: es un par de claves. El certificado dice quién es el nodo y la política dice qué puede hacer; separar ambas cosas es lo que permite dar de baja a un nodo comprometido sin tocar a los demás.
- El eslabón más frágil de la cadena resultó ser el más humilde: un reloj sin sincronizar invalida todo el TLS. En sistemas reales, la mitad del diagnóstico de "no conecta" es verificar supuestos previos —hora, región, nombres exactos— antes de tocar el código.
- MQTT desacopla por completo emisor y receptor: la ESP32, el Test Client y el script de Python jamás se hablaron entre sí, y sin embargo el sistema completo funcionó en ambos sentidos.
- La seguridad se pudo **probar**, no solo afirmar: la prueba negativa P5 vale más que cualquier declaración de "conexión segura", porque demuestra que los permisos existen cuando alguien intenta violarlos.

## Referencias

- Amazon Web Services. *AWS IoT Core Developer Guide*: Things, certificados X.509, políticas y variables de política. https://docs.aws.amazon.com/iot/latest/developerguide/
- OASIS (2014). *MQTT Version 3.1.1*, estándar OASIS. http://docs.oasis-open.org/mqtt/mqtt/v3.1.1/
- Rescorla, E. (2018). *The Transport Layer Security (TLS) Protocol Version 1.3*, RFC 8446, IETF.
- Cooper, D. et al. (2008). *Internet X.509 Public Key Infrastructure Certificate and Certificate Revocation List (CRL) Profile*, RFC 5280, IETF.
- Librería PubSubClient para Arduino, de Nick O'Leary. https://pubsubclient.knolleary.net/
