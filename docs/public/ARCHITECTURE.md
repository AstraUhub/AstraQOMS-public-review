# Arquitectura pública del núcleo técnico

El paquete de admisión calcula hashes y crea registros JSON locales. No altera su fuente ni contacta una base de datos.

El paquete de lectura recibe del operador el nombre de una base local, el esquema, el término y las cuatro perspectivas esperadas. Construye una única transacción `REPEATABLE READ READ ONLY`, valida hashes recibidos y nunca escribe datos. Las pruebas sustituyen el proceso `psql` por una respuesta sintética.

El software no distribuye configuraciones de conexión, credenciales, identificadores operativos, fuentes documentales ni resultados de consultas.
