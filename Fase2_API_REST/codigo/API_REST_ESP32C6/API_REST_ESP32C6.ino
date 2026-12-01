// ============================================================
// API REST en ESP32-C6 - Practica Tema 4.3 (version SIN sensores)
// No hay DHT22 ni LDR: la API publica datos REALES que mide la
// propia placa, que cambian y se pueden provocar a mano:
//   - temperatura_c : sensor de temperatura INTERNO del chip
//                     (sube si lo tocas / soplas aire caliente)
//   - rssi_dbm      : potencia de la senal Wi-Fi recibida
//                     (cambia si tapas la antena o mueves la placa)
//   - boton_boot    : estado del boton BOOT (GPIO 9)
//   GET  /api, /api/estado, /api/sensores,
//        /api/sensores/temperatura, /api/historial
//   POST /api/led
// Transporte: HTTP sobre TCP, puerto 80. Formato: JSON.
//
// Placa en Arduino IDE: "ESP32C6 Dev Module" (soporte esp32 3.x).
// Si usas el puerto USB nativo y no ves nada en el Monitor
// Serie: Herramientas -> USB CDC On Boot -> Enabled.
// ============================================================

// --- Librerias ----------------------------------------------
#include <WiFi.h>        // Conexion Wi-Fi (la C6 solo usa 2.4 GHz)
#include <WebServer.h>   // Servidor HTTP incluido en el soporte ESP32
#include <ArduinoJson.h> // Construye y lee JSON SIN errores (v7.x)

// --- Credenciales y nombre del nodo --------------------------
const char* ssid     = "TU_SSID_WIFI";
const char* password = "TU_PASSWORD_WIFI";
const char* NOMBRE_NODO = "esp32c6-mesa-03";

// --- Pines ----------------------------------------------------
#define PIN_BOTON 9   // Boton BOOT de la ESP32-C6-DevKitC-1
// LED que controla POST /api/led:
//  - La DevKitC-1 trae un LED RGB direccionable (RGB_BUILTIN, GPIO 8).
//  - Si tu placa trae un LED normal o cableas uno externo
//    (GPIO 2 + 220 ohm a GND), cambia USAR_LED_RGB a 0.
#define USAR_LED_RGB 1
#define PIN_LED_SIMPLE 2

WebServer server(80);

// --- Estado compartido ---------------------------------------
float temperatura = 0;
int   rssi = 0;
bool  botonPresionado = false;
bool  ledEncendido = false;

// --- Historial en memoria (ultimas 10, una cada 10 s) ---------
struct Lectura { float t; int rssi; bool boton; unsigned long seg; };
Lectura historial[10];
int histTotal = 0;

// ============================================================
// leerSensores(): lee las fuentes internas de la placa.
// Devuelve false si el sensor de temperatura no respondio.
// ============================================================
bool leerSensores() {
  float t = temperatureRead();          // Sensor interno del chip, en C
  if (isnan(t)) return false;           // Lectura fallida -> 503
  temperatura = t;
  rssi = WiFi.RSSI();                   // dBm: -30 excelente, -90 muy mala
  botonPresionado = (digitalRead(PIN_BOTON) == LOW);  // BOOT activo en bajo
  return true;
}

// --- Encender / apagar el LED, sea RGB o simple ----------------
void ponerLed(bool encendido) {
#if USAR_LED_RGB && defined(RGB_BUILTIN)
  if (encendido) rgbLedWrite(RGB_BUILTIN, 0, 40, 0);  // verde tenue
  else           rgbLedWrite(RGB_BUILTIN, 0, 0, 0);
#else
  digitalWrite(PIN_LED_SIMPLE, encendido ? HIGH : LOW);
#endif
}

// --- Todas las respuestas salen por aqui (siempre JSON) ---------
void enviarJSON(int codigo, JsonDocument& doc) {
  String cuerpo;
  serializeJson(doc, cuerpo);
  server.send(codigo, "application/json", cuerpo);
}

// --- GET /api/sensores ------------------------------------------
void handleSensores() {
  Serial.println("GET /api/sensores");
  if (!leerSensores()) {
    JsonDocument doc;
    doc["error"] = "sensor no disponible, intenta de nuevo";
    enviarJSON(503, doc);
    return;
  }
  JsonDocument doc;
  doc["dispositivo"]   = NOMBRE_NODO;
  doc["temperatura_c"] = serialized(String(temperatura, 1));
  doc["fuente_temp"]   = "sensor interno del chip";
  doc["rssi_dbm"]      = rssi;
  doc["boton_boot"]    = botonPresionado;
  doc["led"]           = ledEncendido;
  doc["uptime_s"]      = millis() / 1000;
  enviarJSON(200, doc);
}

// --- GET /api -----------------------------------------------------
void handleIndice() {
  Serial.println("GET /api");
  JsonDocument doc;
  doc["api"]         = "API REST de sensores - ESP32-C6";
  doc["version"]     = "1.0";
  doc["dispositivo"] = NOMBRE_NODO;
  JsonArray rutas = doc["endpoints"].to<JsonArray>();
  rutas.add("GET /api/estado");
  rutas.add("GET /api/sensores");
  rutas.add("GET /api/sensores/temperatura");
  rutas.add("GET /api/historial");
  rutas.add("POST /api/led  {\"led\":true}");
  enviarJSON(200, doc);
}

// --- GET /api/estado ----------------------------------------------
void handleEstado() {
  Serial.println("GET /api/estado");
  JsonDocument doc;
  doc["dispositivo"] = NOMBRE_NODO;
  doc["chip"]        = ESP.getChipModel();
  doc["ip"]          = WiFi.localIP().toString();
  doc["rssi_dbm"]    = WiFi.RSSI();
  doc["heap_libre"]  = ESP.getFreeHeap();
  doc["uptime_s"]    = millis() / 1000;
  enviarJSON(200, doc);
}

// --- GET /api/sensores/temperatura ----------------------------------
void handleTemperatura() {
  Serial.println("GET /api/sensores/temperatura");
  if (!leerSensores()) {
    JsonDocument doc; doc["error"] = "sensor no disponible";
    enviarJSON(503, doc); return;
  }
  JsonDocument doc;
  doc["temperatura_c"] = serialized(String(temperatura, 1));
  enviarJSON(200, doc);
}

// --- GET /api/historial ---------------------------------------------
// Las lecturas validas estan al FINAL del arreglo (posiciones
// 10-histTotal .. 9), de la mas vieja a la mas nueva.
void handleHistorial() {
  Serial.println("GET /api/historial");
  JsonDocument doc;
  JsonArray arr = doc["historial"].to<JsonArray>();
  for (int i = 10 - histTotal; i < 10; i++) {
    JsonObject o = arr.add<JsonObject>();
    o["temperatura_c"] = serialized(String(historial[i].t, 1));
    o["rssi_dbm"]      = historial[i].rssi;
    o["boton_boot"]    = historial[i].boton;
    o["uptime_s"]      = historial[i].seg;
  }
  enviarJSON(200, doc);
}

// --- POST /api/led: validar ANTES de actuar ---------------------------
void handleLed() {
  Serial.println("POST /api/led");
  if (!server.hasArg("plain")) {
    JsonDocument e; e["error"] = "se esperaba JSON {\"led\":true}";
    enviarJSON(400, e); return;
  }
  JsonDocument doc;
  if (deserializeJson(doc, server.arg("plain"))) {
    JsonDocument e; e["error"] = "JSON invalido";
    enviarJSON(400, e); return;
  }
  if (!doc["led"].is<bool>()) {
    JsonDocument e; e["error"] = "falta el campo led (true/false)";
    enviarJSON(400, e); return;
  }
  ledEncendido = doc["led"];
  ponerLed(ledEncendido);
  JsonDocument r; r["led"] = ledEncendido;
  enviarJSON(200, r);
}

// --- Cualquier otra ruta: 404 en JSON ---------------------------------
void handleNoEncontrada() {
  Serial.print("404 "); Serial.println(server.uri());
  JsonDocument doc;
  doc["error"] = "ruta no encontrada";
  doc["ruta"]  = server.uri();
  enviarJSON(404, doc);
}

// ============================================================
void setup() {
  Serial.begin(115200);
  delay(1000);  // Da tiempo a que abra el puerto USB nativo

  pinMode(PIN_BOTON, INPUT_PULLUP);
#if !(USAR_LED_RGB && defined(RGB_BUILTIN))
  pinMode(PIN_LED_SIMPLE, OUTPUT);
#endif
  ponerLed(false);

  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);
  Serial.print("Conectando a Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500); Serial.print(".");
  }
  Serial.println("\nConectado a la red");
  Serial.print("Tu API vive en: http://");
  Serial.println(WiFi.localIP());  // ANOTA esta IP

  server.on("/api", HTTP_GET, handleIndice);
  server.on("/api/estado", HTTP_GET, handleEstado);
  server.on("/api/sensores", HTTP_GET, handleSensores);
  server.on("/api/sensores/temperatura", HTTP_GET, handleTemperatura);
  server.on("/api/historial", HTTP_GET, handleHistorial);
  server.on("/api/led", HTTP_POST, handleLed);
  server.onNotFound(handleNoEncontrada);

  server.begin();
  Serial.println("Servidor HTTP iniciado (puerto 80)");
}

// ============================================================
// loop(): atender clientes y, cada 10 s, guardar una lectura.
// Sin delay(): se temporiza con millis().
// ============================================================
unsigned long ultimaLectura = 0;
void loop() {
  server.handleClient();
  if (millis() - ultimaLectura >= 10000) {
    ultimaLectura = millis();
    if (leerSensores()) {
      if (histTotal < 10) histTotal++;
      for (int i = 0; i < 9; i++) historial[i] = historial[i + 1];
      historial[9] = { temperatura, rssi, botonPresionado, millis() / 1000 };
    }
  }
}
