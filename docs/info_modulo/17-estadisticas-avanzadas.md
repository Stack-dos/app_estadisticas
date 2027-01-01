# Estadísticas avanzadas: qué miden y cómo se calculan

> **Estado:** es una referencia para más adelante. Nada de esto está programado: las fórmulas son de la **US-202** y la
> comparación entre clubes, de las **US-227 y US-228**. Inicio solo usa el % de tiro y el reparto de los puntos.
>
> **Fuente:** el Excel "Transformacion de datos", hoja "Comparativa de Equipos". Al final están las diferencias con el
> plan, que hay que resolver antes de programar la US-202.

## 1. Las siglas

| En la app | En el Excel | Qué es |
| --- | --- | --- |
| `T2C`, `T3C`, `T1C` | igual | Tiros convertidos de 2, de 3 y libres |
| `T2L`, `T3L`, `T1L` | `T2I`, `T3I`, `T1I` en las hojas de jugadores | Tiros lanzados, hayan entrado o no |
| `REB OF`, `REB DEF` | `RO`, `RD` | Rebotes ofensivos y defensivos |
| `REC`, `PER` | `PR`, `PP` | Pelotas recuperadas y perdidas |
| — | `TCA` | Tiros de campo convertidos: `T2C + T3C` |
| — | `TCL` | Tiros de campo lanzados: `T2L + T3L` |

Si el divisor es 0, el resultado es 0, igual que el `SI.ERROR` del Excel.

## 2. Un ejemplo para todo el documento

Un equipo inventado: **60 puntos**, T2 20/45, T3 4/20, T1 8/20, 12 rebotes ofensivos y 18 pérdidas.
Entonces `TCA` = 24 y `TCL` = 65.

## 3. Plays y posesiones

Comparar puntos totales engaña: un equipo que juega rápido tiene más oportunidades. Por eso se divide por oportunidades.

- **Play:** cada vez que el equipo termina una jugada, con un tiro, con libres o con una pérdida.
- **Posesión:** desde que el equipo tiene la pelota hasta que la tiene el rival. Un rebote ofensivo **no** empieza una
  posesión nueva, pero sí un play nuevo.

| Medida | Fórmula | Ejemplo |
| --- | --- | --- |
| Plays | `TCL + 0,44 × T1L + PER` | 65 + 8,8 + 18 = **91,8** |
| Posesiones | `Plays − REB OF` | 91,8 − 12 = **79,8** |

**¿Por qué 0,44?** No todos los libres terminan una jugada: el primero de dos no lo hace, y el adicional de un doble con
falta tampoco. 0,44 es la parte que sí, estimada con partidos de la NBA. En formativas es una aproximación.

## 4. Eficiencia

| Medida | Qué responde | Fórmula | Ejemplo |
| --- | --- | --- | --- |
| **PPP** (por play) | ¿Cuántos puntos saca de cada jugada? | `PTS / Plays` | 60 / 91,8 = **0,65** |
| **PPT2** | ¿Cuánto rinde cada doble lanzado? | `T2C × 2 / T2L` | 40 / 45 = **0,89** |
| **PPT3** | ¿Cuánto rinde cada triple lanzado? | `T3C × 3 / T3L` | 12 / 20 = **0,60** |
| **PPT1** | ¿Cuánto rinde cada libre? | `T1C / T1L` | 8 / 20 = **0,40** |

PPT2 y PPT3 se comparan entre sí: a este equipo le conviene el doble.

## 5. Tiro

| Medida | Qué responde | Fórmula | Ejemplo |
| --- | --- | --- | --- |
| **%T2, %T3, %T1** | ¿Cuántos mete de los que tira? | `convertidos / lanzados` | 44 %, 20 %, 40 % |
| **%TC** | Lo mismo, con todos los tiros de campo | `TCA / TCL` | 24 / 65 = **37 %** |
| **eFG%** (tiro efectivo) | %TC, pero el triple vale una vez y media | `(TCA + 0,5 × T3C) / TCL` | 26 / 65 = **40 %** |
| **TS%** (tiro real) | Suma también los libres | `PTS / (2 × (TCL + 0,44 × T1L))` | 60 / 147,6 = **41 %** |
| **RTL** (en inglés, FTr) | ¿Cuántos puntos de libre saca por tiro de campo? | `T1C / TCL` | 8 / 65 = **12 %** |

## 6. Reparto

| Medida | Qué responde | Fórmula | Ejemplo |
| --- | --- | --- | --- |
| **PPPT2** | ¿Qué parte de los puntos viene de dobles? | `T2C × 2 / PTS` | **67 %** |
| **PPPT3** | ¿Y de triples? | `T3C × 3 / PTS` | **20 %** |
| **PPPT1** | ¿Y de libres? | `T1C / PTS` | **13 %** |
| **TO%** | ¿Qué parte de las jugadas termina en pérdida? | `PER / Plays` | 18 / 91,8 = **20 %** |

El Excel escribe las tres primeras como `(puntos del tiro / Plays) / PPP`. Es lo mismo: los plays se cancelan. Son las que
muestra Inicio en "De dónde salen los puntos", y siempre suman 100 %.

## 7. Los gráficos del Excel

| Gráfico | Qué muestra | En la app |
| --- | --- | --- |
| % de tiro | %T2, %T3 y %T1 de cada equipo | En Inicio, solo del club activo |
| PPP | Una columna por equipo | Falta: US-202 para el cálculo y US-228 para comparar |
| Finalización de Plays (%) | PPPT1, PPPT2, PPPT3 y TO%, apilados | Falta. Antes hay que corregirlo (sección 8) |

## 8. Lo que hay que resolver antes de programarlas

1. **PPP: ¿por play o por posesión?** El Excel divide por plays y la US-202, por posesiones. En el ejemplo dan **0,65** y
   **0,75**. Las dos son válidas, pero no se comparan entre sí. Por posesión es la más usada; por play no premia el
   rebote ofensivo. Hay que elegir una, o mostrar las dos con nombres distintos.
2. **TO% tiene la misma diferencia:** 18 / 91,8 = **20 %** en el Excel y 18 / 79,8 = **23 %** en la US-202.
3. **"Finalización de Plays" mezcla dos divisores.** PPPT1, PPPT2 y PPPT3 son partes de los *puntos* y ya suman 100 %;
   TO% es una parte de los *plays*. Juntas pasan de 100 % y Excel las achica para que entren. Para saber cómo terminan
   las jugadas, todo se divide por plays:

   | Termina en | Fórmula | Ejemplo |
   | --- | --- | --- |
   | Doble | `T2L / Plays` | 49,0 % |
   | Triple | `T3L / Plays` | 21,8 % |
   | Libres | `0,44 × T1L / Plays` | 9,6 % |
   | Pérdida | `PER / Plays` | 19,6 % |
   | **Total** | | **100 %** |

4. **La fila "Promedios" es un promedio de promedios:** un equipo con 10 partidos pesa igual que uno con 32. Para el
   promedio de la liga, primero se suman los totales y después se divide.
5. **Los PJ del equipo** salen del jugador con más partidos. Si nadie jugó todos, dan de menos y los promedios suben. La
   app puede contar los partidos de verdad.
6. **Qué fórmula usa `VAL`** (AC4 de la US-202). Parece la valoración de FIBA (PIR), que también cuenta las faltas:
   `PTS + REB + AST + REC + TAP realizados + FR − tiros errados − PER − TAP recibidos − FC`. En 280 jugadores del Excel,
   sin contar los tapones (no están en el archivo), coincide justo en 100; la EFF de la US-202 coincide en 30. Lo que
   sobra puede ser de los tapones, pero **no está confirmado**: falta probarlo con una planilla que los traiga.
