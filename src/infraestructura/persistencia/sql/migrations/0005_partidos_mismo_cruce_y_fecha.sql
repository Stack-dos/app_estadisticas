-- Dos clubes pueden tener mas de un partido con la misma fecha: la planilla no la trae, y a un torneo viejo se le pone
-- una sola. La 0003 lo impedia. El resultado distingue un partido de otro, pero esta en otras tablas y un indice no
-- lo ve: la regla queda en ImportarPlanillaPartidoUseCase.
-- yoyo-migrations envuelve cada migracion en su propia transaccion, por eso no lleva BEGIN/COMMIT.
DROP INDEX IF EXISTS uq_partido_competencia_categoria_fecha_clubes;
