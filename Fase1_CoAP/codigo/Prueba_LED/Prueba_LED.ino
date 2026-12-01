// ============================================================
// Prueba_LED - ¿En qué pin está el LED integrado de mi ESP32-C6?
// Prueba cada opción por turnos, 3 segundos cada una, y lo anuncia
// en el Monitor Serie (115200). Observa la placa y anota con cuál
// opción se encendió algo.
// ============================================================

void apagarTodo() {
  rgbLedWrite(RGB_BUILTIN, 0, 0, 0);
  pinMode(15, OUTPUT); digitalWrite(15, LOW);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println("\n=== Prueba de LED integrado ===");
}

void loop() {
  apagarTodo();
  Serial.println("Opcion A: LED RGB en GPIO 8 -> ROJO");
  rgbLedWrite(RGB_BUILTIN, 64, 0, 0);  delay(3000);
  Serial.println("Opcion A: LED RGB en GPIO 8 -> VERDE");
  rgbLedWrite(RGB_BUILTIN, 0, 64, 0);  delay(3000);
  Serial.println("Opcion A: LED RGB en GPIO 8 -> AZUL");
  rgbLedWrite(RGB_BUILTIN, 0, 0, 64);  delay(3000);

  apagarTodo();
  Serial.println("Opcion B: LED sencillo en GPIO 15 -> HIGH");
  digitalWrite(15, HIGH);  delay(3000);
  Serial.println("Opcion C: LED sencillo en GPIO 15 -> LOW");
  digitalWrite(15, LOW);   delay(3000);

  apagarTodo();
  Serial.println("--- todo apagado, se repite ---\n");
  delay(2000);
}
