// ============================================================================
//  certificados.h  —  PLANTILLA: copia como certificados.h y rellena (NO COMPARTIR el relleno).
//  Contiene la CLAVE PRIVADA del dispositivo. Está en .gitignore a propósito.
// ============================================================================
#pragma once

// --- 1. Autoridad certificadora raíz de Amazon (AmazonRootCA1.pem) ----------
static const char AWS_CA_RAIZ[] = R"EOF(
-----BEGIN CERTIFICATE-----
PEGA_AQUI_EL_CONTENIDO_DEL_ARCHIVO
-----END CERTIFICATE-----
)EOF";

// --- 2. Certificado del dispositivo (*-certificate.pem.crt) ----------------
static const char AWS_CERT_DISPOSITIVO[] = R"EOF(
-----BEGIN CERTIFICATE-----
PEGA_AQUI_EL_CONTENIDO_DEL_ARCHIVO
-----END CERTIFICATE-----
)EOF";

// --- 3. Clave privada del dispositivo (*-private.pem.key) -------------------
static const char AWS_CLAVE_PRIVADA[] = R"EOF(
-----BEGIN RSA PRIVATE KEY-----
PEGA_AQUI_EL_CONTENIDO_DEL_ARCHIVO
-----END RSA PRIVATE KEY-----
)EOF";
