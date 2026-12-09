# Núcleo técnico curado

Repositorio público curado con dos herramientas Python autocontenidas y sus pruebas sintéticas. No contiene bases de datos, documentos, expedientes, salidas, credenciales, rutas locales ni historial del sistema de origen.

## Paquetes

- `packages/document-intake/`: envoltura local de control documental que preserva los bytes fuente y genera cuatro JSON en un directorio nuevo elegido por el operador.
- `packages/inspection-read/`: lector genérico de un conjunto terminológico versionado. Requiere parámetros explícitos y ejecuta únicamente una transacción de lectura.

## Verificación

```bash
PYTHONPATH=packages/inspection-read python3 -m unittest discover -s tests -v
python3 tests/test_document_intake_envelope.py
```

Este repositorio se distribuye bajo Apache-2.0. La atribución disponible corresponde a Eduardo Benitez Carreon (2026). Se publica en `AstraUhub/AstraQOMS-public-review`.
