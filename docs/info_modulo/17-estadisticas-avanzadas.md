# Estadísticas: qué miden y cómo se calculan

> **Estado:** es la referencia de las épicas H2-E2 y H2-E3. Las fórmulas todavía no están programadas: las de tiro y
> posesiones son de la **US-202** y las que necesitan al rival, de la **US-243**. La página de la app que las explica es la
> **US-244**. Hoy la app muestra totales, promedios, % de tiro y de dónde salen los puntos.
>
> **Fuentes:** dos Excel del club. "Transformacion de datos", hoja "Comparativa de Equipos" (**Excel A**), y
> "Estadisticas U13 Universitario 2024", hojas "Leyendas", "Total", "Medias" y una por partido (**Excel B**). Lo que no está
> en ninguno de los dos dice **nueva**. La sección 11 cuenta en qué se aparta la app de los Excel y por qué.

## 1. Las siglas

| En la app | En los Excel | Qué es |
| --- | --- | --- |
| `PJ` | `Pj`, `Partidos` | Partidos jugados |
| `T2C`, `T3C`, `T1C` | `T2A`, `T3A`, `T1A` en el B | Tiros convertidos (anotados) de 2, de 3 y libres |
| `T2L`, `T3L`, `T1L` | `T2I`… en el A, `T2R`… en el B | Tiros lanzados, hayan entrado o no |
| `TCC`, `TCL` | `TCA`, `TCL` o `TCI` | Tiros de campo convertidos y lanzados: dobles + triples, sin libres |
| `RO`, `RD` | `RebO`, `RebD` en el B | Rebotes ofensivos y defensivos |
| `REC`, `PER` | `PR` y `PP` en el A | Pelotas recuperadas y perdidas |
| `AST` | `AS`, `Asistencias` | Asistencias |
| `TAP+`, `TAP-` | — | Tapones realizados y recibidos |
| `FC`, `FR` | `Falt` es `FC` en el B | Faltas cometidas y recibidas |

## 2. Un ejemplo para todo el documento

Son datos inventados, de un partido de 40 minutos.

| | PTS | T2 | T3 | T1 | RO | RD | AST | REC | PER |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **El equipo** | 60 | 20/45 | 4/20 | 8/20 | 12 | 25 | 12 | 10 | 18 |
| **El rival** | 52 | 18/48 | 3/15 | 7/14 | 10 | 28 | 9 | 8 | 20 |
| **Una jugadora del equipo** (24 minutos) | 12 | 4/8 | 1/3 | 1/2 | 2 | 5 | 3 | 1 | 2 |

La jugadora, además, recibió 2 faltas, cometió 3 y no tuvo tapones.

## 3. Reglas para todas las cuentas

1. **Primero se suma y después se divide.** El % de tiro de un año es `convertidos del año / lanzados del año`. Promediar
   los porcentajes de cada partido está mal: un 1 de 1 pesaría igual que un 5 de 20.
2. **Si el divisor es 0, no hay dato.** La app muestra "—" y no 0. Quien no tiró triples no tiene 0 % de triples, y una
   eficiencia defensiva de 0 parecería una defensa perfecta. Los Excel ponen 0.
3. **Lo que necesita al rival usa solo los partidos que tienen sus datos.** Del rival se puede cargar solo el resultado, y
   ahí sus tiros y rebotes quedan en 0. Contarlos daría 100 % de rebotes defensivos. Esos partidos no entran en la cuenta y
   se avisa: "sobre 7 de 9 partidos".
4. **Un promedio siempre va con sus PJ.** Con menos de 3 partidos lleva el aviso de muestra chica.
5. **Los mismos filtros para todo:** año, competencia, categoría y local o visitante. Sin filtros es el total. En un jugador
   se suma el club: sin los otros filtros, es su carrera en ese club.

## 4. Totales y promedios

| Medida | Fórmula | Ejemplo |
| --- | --- | --- |
| **Total** | La suma de los partidos elegidos | — |
| **Promedio por partido** | `Total / PJ` | 180 puntos en 9 partidos = **20,0** |
| **Cada 40 minutos** (solo jugadores, **nueva**) | `Total × 40 / minutos jugados` | 12 × 40 / 24 = **20,0** |

Valen para puntos, minutos, `T2`, `T3`, `T1`, tiros de campo, rebotes, asistencias, recuperos, pérdidas, tapones, faltas y
valoración. **Cada 40 minutos** compara a quien juega mucho con quien juega poco, y solo se calcula con 3 partidos o más: con
pocos minutos el número se dispara.

## 5. Tiro

| Medida | Qué responde | Fórmula | Ejemplo |
| --- | --- | --- | --- |
| **%T2, %T3, %T1** | ¿Cuántos mete de los que tira? | `convertidos / lanzados` | 44 %, 20 %, 40 % |
| **%TC** | Lo mismo, con dobles y triples juntos | `TCC / TCL` | 24 / 65 = **37 %** |
| **eFG%** (tiro efectivo) | %TC, pero el triple vale una vez y media | `(TCC + 0,5 × T3C) / TCL` | 26 / 65 = **40 %** |
| **TS%** (tiro real) | Suma también los libres | `PTS / (2 × (TCL + 0,44 × T1L))` | 60 / 147,6 = **41 %** |
| **3P/FG** (peso del triple) | ¿Qué parte de sus tiros de campo son triples? | `T3L / TCL` | 20 / 65 = **31 %** |
| **RTL** (en inglés, FTr) | ¿Cuántos libres convierte por tiro de campo lanzado? | `T1C / TCL` | 8 / 65 = **12 %** |

**¿Por qué eFG% y no solo %TC?** Un 4 de 10 en triples da 12 puntos y un 5 de 10 en dobles da 10. El %TC dice que tira mejor
el segundo; el eFG% (60 % contra 50 %) dice la verdad.

**3P/FG no dice si tira bien**, dice cuánto depende del triple. Se lee junto con el %T3: acá uno de cada tres tiros es un
triple, y entra uno de cada cinco.

## 6. Cuánto rinde cada tiro y de dónde salen los puntos

| Medida | Qué responde | Fórmula | Ejemplo |
| --- | --- | --- | --- |
| **PPT2** | ¿Cuántos puntos da cada doble lanzado? | `T2C × 2 / T2L` | 40 / 45 = **0,89** |
| **PPT3** | ¿Y cada triple? | `T3C × 3 / T3L` | 12 / 20 = **0,60** |
| **PPT1** | ¿Y cada libre? | `T1C / T1L` | 8 / 20 = **0,40** |
| **PPPT2** | ¿Qué parte de los puntos viene de dobles? | `T2C × 2 / PTS` | 40 / 60 = **67 %** |
| **PPPT3** | ¿Y de triples? | `T3C × 3 / PTS` | 12 / 60 = **20 %** |
| **PPPT1** | ¿Y de libres? | `T1C / PTS` | 8 / 60 = **13 %** |

- **PPT** compara tiros entre sí: a este equipo le conviene el doble.
- **PPPT** siempre suma 100 %. Es el **gráfico de composición de puntos** ("De dónde salen los puntos").

## 7. Plays y posesiones

Comparar puntos totales engaña: un equipo que juega rápido tiene más oportunidades. Por eso se divide por oportunidades.

- **Play:** cada vez que se termina una jugada, con un tiro, con libres o con una pérdida.
- **Posesión:** desde que el equipo tiene la pelota hasta que la tiene el rival. Un rebote ofensivo **no** empieza una
  posesión nueva, pero sí un play nuevo.

| Medida | Fórmula | El equipo | El rival |
| --- | --- | --- | --- |
| **Plays** | `TCL + 0,44 × T1L + PER` | 65 + 8,8 + 18 = **91,8** | 63 + 6,16 + 20 = **89,2** |
| **Posesiones** | `Plays − RO` | 91,8 − 12 = **79,8** | 89,2 − 10 = **79,2** |

Las posesiones de los dos equipos tienen que dar parecido, porque se alternan la pelota. Si no, falta cargar algo.

**¿Por qué 0,44?** No todos los libres terminan una jugada: el primero de dos no lo hace, y el adicional de un doble con falta
tampoco. 0,44 es la parte que sí, estimada con partidos de la NBA. En formativas es una aproximación.

**Un jugador no tiene posesiones propias:** la pelota es del equipo. De un jugador se cuentan los **plays que terminó**, con la
misma fórmula. Restarle sus rebotes ofensivos no tiene sentido, y a un pívot le podría dar negativo.

## 8. Eficiencia

| Medida | Qué responde | Fórmula | Ejemplo |
| --- | --- | --- | --- |
| **PPP** o **eficiencia ofensiva** (equipo) | ¿Cuántos puntos saca de cada posesión? | `PTS / Posesiones` | 60 / 79,8 = **0,75** |
| **PPP** (jugador) | ¿Cuántos puntos saca de cada play que termina? | `PTS / Plays` | 12 / 13,88 = **0,86** |
| **Eficiencia defensiva** | ¿Cuántos puntos recibe por posesión del rival? **Menos es mejor** | `PTS del rival / Posesiones del rival` | 52 / 79,2 = **0,66** |
| **Diferencia de eficiencia** | ¿Gana o pierde en cada posesión? | `Ofensiva − Defensiva` | 0,75 − 0,66 = **+0,10** |

La diferencia se calcula con los números completos (0,752 − 0,657 = 0,095) y recién después se redondea.

**Las de defensa no son de un jugador.** La planilla no dice quién estaba en cancha cuando anotó el rival. En la ficha del
jugador se muestra la de **su equipo en los partidos que jugó**, con ese nombre, y no sirve para rankear. Lo más cercano a un dato
propio es el **+/-** de la planilla: la diferencia de puntos mientras él estaba en cancha.

## 9. Rebotes, asistencias, pérdidas y recuperos

### De un equipo

| Medida | Qué responde | Fórmula | Ejemplo |
| --- | --- | --- | --- |
| **%RD** | De los tiros que erró el rival, ¿cuántos rebotes se quedó? | `RD / (RD + RO del rival)` | 25 / 35 = **71 %** |
| **%RO** | De los tiros propios errados, ¿cuántos recuperó? | `RO / (RO + RD del rival)` | 12 / 40 = **30 %** |
| **%AST** | ¿En qué parte de las posesiones hubo asistencia? | `AST / Posesiones` | 12 / 79,8 = **15 %** |
| **%PER** | ¿Qué parte de las posesiones perdió? | `PER / Posesiones` | 18 / 79,8 = **23 %** |
| **TO%** | ¿Qué parte de los plays terminó en pérdida? | `PER / Plays` | 18 / 91,8 = **20 %** |
| **%REC** | ¿En qué parte de las posesiones del rival robó la pelota? | `REC / Posesiones del rival` | 10 / 79,2 = **13 %** |

**%PER y TO% miden lo mismo con distinto divisor.** El %PER se compara con las otras medidas por posesión. El TO% va en el
gráfico de cómo terminan las jugadas (sección 10). En la app llevan nombres distintos y no se comparan entre sí.

El rebote disponible **no** es el total del partido: un rebote defensivo propio se disputa con los ofensivos del rival, bajo el
mismo aro.

### De un jugador

Un jugador compite solo por lo que pasa mientras está en cancha. Como no se sabe qué pasó en esos minutos, se estima con su
**parte del partido**:

`Parte = minutos del jugador / (minutos del equipo / 5)` → 24 / (200 / 5) = **60 %**

Los minutos del equipo son la suma de los de todos sus jugadores: 200 en un partido de 40.

| Medida | Fórmula | Ejemplo |
| --- | --- | --- |
| **%RD** | `RD / (Parte × (RD del equipo + RO del rival))` | 5 / (0,6 × 35) = **24 %** |
| **%RO** | `RO / (Parte × (RO del equipo + RD del rival))` | 2 / (0,6 × 40) = **8 %** |
| **%AST** | `AST / (Parte × Posesiones del equipo)` | 3 / (0,6 × 79,8) = **6 %** |
| **%PER** | `PER / (Parte × Posesiones del equipo)` | 2 / (0,6 × 79,8) = **4 %** |
| **%REC** | `REC / (Parte × Posesiones del rival)` | 1 / (0,6 × 79,2) = **2 %** |
| **TO%** | `PER / Plays que terminó` | 2 / 13,88 = **14 %** |

Es la misma estimación que usan los sitios de la NBA. Con varios partidos se suman los minutos, los rebotes y las posesiones
de los partidos **que jugó**, y se divide al final. Los números de un jugador son más chicos que los del equipo porque los cinco
en cancha se reparten lo mismo: un 20 % de rebotes disponibles es lo que tocaría por partes iguales.

## 10. Medidas que juntan varias

### Valoración (VAL)

Un solo número que resume el partido de un jugador: suma lo bueno y resta lo malo.

`PTS + RO + RD + AST + REC + TAP+ + FR − tiros errados − PER − TAP- − FC`

En el ejemplo: 12 + 2 + 5 + 3 + 1 + 0 + 2 − 7 − 2 − 0 − 3 = **13**. Los tiros errados son todos, también los libres.

Es la valoración de FIBA (**PIR**) y **es la que usa la federación**: se comparó con la `VAL` de las planillas de prueba del
proyecto (2026 y 2024) y coincide en los 46 jugadores, 10 de ellos con tapones. La app la calcula también para los partidos
cargados a mano, que no la traen.

### Los cuatro factores (**nueva**)

Dean Oliver mostró que casi todo el resultado de un partido sale de cuatro cosas: **eFG%**, **%PER**, **%RO** y **RTL**. No son
fórmulas nuevas: se muestran juntas, las del equipo al lado de las del rival.

### Cómo terminan las jugadas (**nueva**)

| Termina en | Fórmula | Ejemplo |
| --- | --- | --- |
| Doble | `T2L / Plays` | 49,0 % |
| Triple | `T3L / Plays` | 21,8 % |
| Libres | `0,44 × T1L / Plays` | 9,6 % |
| Pérdida (**TO%**) | `PER / Plays` | 19,6 % |
| **Total** | | **100 %** |

### Puntos por cuarto (**nueva**)

El promedio de puntos a favor y en contra en cada cuarto, solo con los partidos que los tienen cargados, y diciendo cuántos son.

## 11. En qué se aparta la app de los Excel

| Tema | En el Excel | En la app |
| --- | --- | --- |
| **PPP** | El A divide por plays (0,65) y el B, por posesiones (0,75) | Por posesión en el equipo. Por eso **no coincide con el Excel A** |
| **Eficiencia defensiva** | El B divide los puntos del rival por las posesiones **propias** | Por las del rival, que son las que se defienden. Da casi igual (0,65 y 0,66) |
| **% de recuperos** | El B divide por las posesiones propias | Por las del rival: la pelota se le roba a él |
| **"Finalización de Plays"** | El A apila PPPT1, PPPT2, PPPT3 (partes de los *puntos*) con TO% (parte de los *plays*): pasa de 100 % y Excel lo achica | Dos gráficos: composición de puntos y cómo terminan las jugadas |
| **Valoración** | El B no cuenta faltas recibidas ni tapones, y en las hojas de cada partido tampoco las asistencias de los jugadores | La de FIBA, igual que la planilla |
| **Promedios de la liga** | La fila final del A promedia promedios: un equipo con 10 partidos pesa igual que uno con 32 | Se suma todo y se divide al final |
| **PJ del equipo** | El A toma los del jugador con más partidos. Si nadie jugó todos, da de menos | Se cuentan los partidos |
| **Sin datos** | 0 | "—" |

### Errores de fórmula para corregir en los Excel

- **Excel A, `T16`:** el promedio de %T1 toma 10 de los 13 equipos (`T3:T12`; las otras columnas usan `3:15`).
- **Excel B, "Medias", columna `O`:** divide los rebotes totales de todos por los partidos del **primer** jugador
  (`Total!$W$5`). Cada fila tiene que usar los suyos (`Total!W5`, `Total!W6`…).
- **Excel B, "Total", fila 28:** los totales del rival suman hasta la hoja `J23`, y los de los jugadores, hasta la `J26`. Si
  esas tres hojas tienen partidos, al rival le faltan y la eficiencia defensiva da mejor de lo que es.

## 12. Qué falta y por qué

- **PER (el de la NBA):** necesita promedios de toda la liga. No se hace (US-202).
- **Eficiencia defensiva propia de un jugador y quintetos:** hace falta el jugada por jugada (Hito 7).
- **Zonas de tiro:** la planilla no dice desde dónde se tiró (Hito 7).
