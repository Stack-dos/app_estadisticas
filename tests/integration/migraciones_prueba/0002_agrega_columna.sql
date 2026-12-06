-- Migracion aditiva de prueba para US-204 (usada solo en tests/integration/test_migraciones.py).
ALTER TABLE club ADD COLUMN nota_migracion text DEFAULT '';
