# Changelog

Qué trae cada versión de StatsPro, contado para quien usa la app. La más nueva va arriba.

La numeración es propia del proyecto: el primer número sube al cerrar cada etapa grande, el segundo con cada
grupo de funciones nuevas y el tercero con cada corrección. **Ninguna versión borra ni rompe los datos que ya
cargaste**: actualizar es instalar la nueva encima de la anterior.

## [1.2.1] - 2027-01-02

Esta versión corrige la importación de planillas. Como sale el mismo día que la 1.2.0, acá abajo está también todo lo que trajo esa versión: si venís de la 1.1.0, con leer esta sección alcanza.

### Lo que se corrigió

El importador ahora entiende más planillas. Lee las de las ligas provinciales, donde el club figura con su ciudad ("TIRO - Morteros") y el título no dice dónde se jugó, y las que alguien abrió y guardó en Excel, que a veces convierte los tiros en fechas: un 3/7 pasa a ser 3 de julio. La app recupera el dato solo si coincide con el porcentaje de al lado. Si una planilla no se puede leer, ahora te dice qué le falta en lugar de mostrar un error inesperado.

### Lo nuevo desde la 1.1.0

StatsPro estrena interfaz. Todas las pantallas se hicieron de nuevo, con un diseño inspirado en el tablero de un estadio, y ahora muestran mucho más que una lista de datos: cómo viene el club, quién se destacó en cada partido y cómo le va a cada jugador. Todo lo que hacías en la 1.1.0 lo seguís haciendo, sin internet y con los mismos datos: la app actualiza la base sola al abrir y antes guarda una copia.

### Una interfaz nueva

El menú está arriba y queda fijo al bajar, con el club activo siempre a la vista. La app abre en modo oscuro, y con un botón pasás al claro. Tu club se ve en naranja en los partidos y en los boxscores, para encontrarlo de un vistazo. Cuando sale una versión nueva, un aviso te deja descargarla, omitirla o dejarla para después.

### Inicio

Al entrar ves el último partido con su resultado y sus cuartos, y debajo cómo viene el club: la racha, los ganados y perdidos, y los puntos a favor y en contra por partido. También están los cinco jugadores con mejor promedio, los cinco partidos anteriores, los líderes en puntos, rebotes y tiros convertidos, y dos gráficos que muestran cómo tira el equipo y de dónde salen sus puntos.

### La ficha de cada jugador

Tocando el nombre de un jugador se abre su ficha, con sus promedios y el puesto que ocupa en el equipo. Está dividida en tres pestañas: **Resumen**, **Partidos** y **Tiro**. Ahí ves su evolución partido a partido, sus mejores marcas, sus porcentajes y el historial completo, y si jugó más de una temporada podés elegir cuál mirar. La lista de jugadores también muestra los promedios de cada uno y los puntos de sus últimos cinco partidos, para comparar al plantel sin abrir una ficha por vez.

### Unir jugadores repetidos

Si una misma persona quedó cargada dos veces, por un error de tipeo o porque la planilla trae el nombre completo, ahora podés unir las dos en una sola y sus partidos suman juntos. En **"Jugadores"**, la app te sugiere los **"Posibles duplicados"**. Antes de confirmar ves qué va a pasar, y viene elegido el que más partidos tiene. Revisalo bien, porque una fusión no se puede deshacer.

### Partidos

Los partidos están agrupados por mes, con el más nuevo arriba. Al abrir uno ves el marcador con los cuartos y los mejores en puntos, rebotes, asistencias y valoración. Al cargar un partido a mano, el marcador queda siempre visible, la fila en la que escribís se resalta y los tiros están separados para no confundir un doble con un triple. También podés anotar el número de camiseta y quiénes fueron titulares.

Al importar una planilla, la app guarda además el número de camiseta, los titulares, la valoración y el +/- cuando el archivo los trae. Los partidos que importaste con una versión anterior no tienen esos datos. Si no te acordás de las fechas de un torneo viejo, podés ponerles la misma a todas las planillas: dos partidos entre los mismos clubes se cargan los dos si el resultado es distinto, y solo se rechaza el que ya estaba cargado.

### Antes de actualizar

En Windows, instalá la 1.2.1 encima de la que tenés. La app usa WebView2, un componente de Microsoft que Windows 11 ya trae; si te falta, el instalador lo agrega solo, y para eso necesita internet. En Linux ahora hace falta Ubuntu 24.04 o Debian 13, o una versión más nueva. Una vez que abras tus datos con la 1.2.1, la 1.1.0 ya no los va a poder abrir; la copia anterior queda en `~/.statspro/backups`.

### Lo que todavía no hace

Las estadísticas avanzadas, como la eficiencia y las posesiones, y las comparativas llegan en las próximas versiones. El +/- se guarda, pero todavía no se muestra. A mano solo se cargan partidos de tus clubes; los partidos entre otros clubes entran importando la planilla. La sesión recordada todavía no vence, así que cualquiera que use tu usuario de la computadora entra sin contraseña, y un club propio todavía no se puede renombrar ni borrar. El instalador de Windows sigue sin firmar: la primera vez Windows muestra "Windows protegió su PC", y se abre con _Más información → Ejecutar de todas formas_.

### Quiénes la hicieron

- Nicolas Piñera ([nicopinera](https://github.com/nicopinera))

## [1.2.0] - 2027-01-02

StatsPro estrena interfaz. Todas las pantallas se hicieron de nuevo, con un diseño inspirado en el tablero de un estadio, y ahora muestran mucho más que una lista de datos: cómo viene el club, quién se destacó en cada partido y cómo le va a cada jugador. Todo lo que hacías en la 1.1.0 lo seguís haciendo, sin internet y con los mismos datos: la app actualiza la base sola al abrir y antes guarda una copia.

### Una interfaz nueva

El menú está arriba y queda fijo al bajar, con el club activo siempre a la vista. La app abre en modo oscuro, y con un botón pasás al claro. Tu club se ve en naranja en los partidos y en los boxscores, para encontrarlo de un vistazo. Cuando sale una versión nueva, un aviso te deja descargarla, omitirla o dejarla para después.

### Inicio

Al entrar ves el último partido con su resultado y sus cuartos, y debajo cómo viene el club: la racha, los ganados y perdidos, y los puntos a favor y en contra por partido. También están los cinco jugadores con mejor promedio, los cinco partidos anteriores, los líderes en puntos, rebotes y tiros convertidos, y dos gráficos que muestran cómo tira el equipo y de dónde salen sus puntos.

### La ficha de cada jugador

Tocando el nombre de un jugador se abre su ficha, con sus promedios y el puesto que ocupa en el equipo. Está dividida en tres pestañas: **Resumen**, **Partidos** y **Tiro**. Ahí ves su evolución partido a partido, sus mejores marcas, sus porcentajes y el historial completo, y si jugó más de una temporada podés elegir cuál mirar. La lista de jugadores también muestra los promedios de cada uno y los puntos de sus últimos cinco partidos, para comparar al plantel sin abrir una ficha por vez.

### Unir jugadores repetidos

Si una misma persona quedó cargada dos veces, por un error de tipeo o porque la planilla trae el nombre completo, ahora podés unir las dos en una sola y sus partidos suman juntos. En **"Jugadores"**, la app te sugiere los **"Posibles duplicados"**. Antes de confirmar ves qué va a pasar, y viene elegido el que más partidos tiene. Revisalo bien, porque una fusión no se puede deshacer.

### Partidos

Los partidos están agrupados por mes, con el más nuevo arriba. Al abrir uno ves el marcador con los cuartos y los mejores en puntos, rebotes, asistencias y valoración. Al cargar un partido a mano, el marcador queda siempre visible, la fila en la que escribís se resalta y los tiros están separados para no confundir un doble con un triple. También podés anotar el número de camiseta y quiénes fueron titulares.

Al importar una planilla, la app guarda además el número de camiseta, los titulares, la valoración y el +/- cuando el archivo los trae. Los partidos que importaste con una versión anterior no tienen esos datos. Si no te acordás de las fechas de un torneo viejo, podés ponerles la misma a todas las planillas: dos partidos entre los mismos clubes se cargan los dos si el resultado es distinto, y solo se rechaza el que ya estaba cargado.

### Antes de actualizar

En Windows, instalá la 1.2.0 encima de la que tenés. La app usa WebView2, un componente de Microsoft que Windows 11 ya trae; si te falta, el instalador lo agrega solo, y para eso necesita internet. En Linux ahora hace falta Ubuntu 24.04 o Debian 13, o una versión más nueva. Una vez que abras tus datos con la 1.2.0, la 1.1.0 ya no los va a poder abrir; la copia anterior queda en `~/.statspro/backups`.

### Lo que todavía no hace

Las estadísticas avanzadas, como la eficiencia y las posesiones, y las comparativas llegan en las próximas versiones. El +/- se guarda, pero todavía no se muestra. A mano solo se cargan partidos de tus clubes; los partidos entre otros clubes entran importando la planilla. La sesión recordada todavía no vence, así que cualquiera que use tu usuario de la computadora entra sin contraseña, y un club propio todavía no se puede renombrar ni borrar. El instalador de Windows sigue sin firmar: la primera vez Windows muestra "Windows protegió su PC", y se abre con _Más información → Ejecutar de todas formas_.

### Quiénes la hicieron

- Nicolas Piñera ([nicopinera](https://github.com/nicopinera))

## [1.1.0] - 2026-12-24

Esta versión hace que dejes de tipear lo que la federación ya tiene. Los listados de jugadores y las planillas de partido que bajás de Gesdeportiva, en Excel o en PDF, se importan directamente: la app los lee, te muestra qué va a cargar y te deja revisar antes de guardar. Una fecha entera del torneo se carga en unos minutos, en vez de una tarde copiando boxscores. Tus datos de la 1.0.0 siguen intactos: la app actualiza la base sola al abrir y antes guarda una copia.

### Importar la lista de buena fe

En la lista de buena fe de una inscripción hay un botón **"Importar desde archivo"**. Elegís el listado de jugadores de la CAB y la app te muestra quiénes son nuevos, quiénes ya estaban en el club y quiénes podrían ser más de una persona. Para esos últimos elegís vos de un desplegable, y hasta que no los resolvés no se confirma nada. Importar dos veces el mismo listado no duplica a nadie, y si el archivo trae un nombre repetido, la app te lo muestra.

### Importar planillas de partido

En el menú aparece **"Importar planilla"**. Elegís uno o varios archivos, por ejemplo todas las planillas de una fecha, y completás una sola vez la fecha, la competencia y la categoría. Cada planilla se revisa por separado: ves el boxscore de los dos equipos, el resultado y los jugadores que hay que identificar. Las que están listas las podés tildar e importar juntas, y al terminar ves un resumen con lo que se importó, lo que ya estaba y lo que se descartó.

La app te cuida de los errores más comunes. Si la suma de los jugadores no coincide con la fila de **TOTALES** del archivo, te avisa, y podés descartar la planilla o importarla con los totales recalculados, sabiendo lo que hacés. Si dos archivos de la tanda son el mismo partido, o si el partido ya estaba cargado, no se carga dos veces. Lee las planillas de la CABB de 2024 y las de 2026, y también los PDF de varias páginas.

### Ver los partidos de todos los clubes

Como al importar entran partidos entre otros clubes, en **"Partidos"** ahora elegís de qué club los querés ver, o "Todos los clubes". El detalle de cualquiera de ellos se abre igual que los tuyos, y se puede editar o borrar para corregir lo que se importó.

### Más cómoda de usar

El club activo ahora se cambia desde la barra de arriba, sin volver a Inicio. "Victoria" se ve en verde y "Derrota" en rojo, y los botones que borran datos están en rojo y piden confirmación. Los números de las tablas van alineados a la derecha, y una tabla vacía te dice qué hacer: cargar un partido, sumar jugadores o inscribirte. La carga de partido ya no corta textos, y la guía ya no pide un DNI que la app no usa.

### Tus datos, más protegidos

Antes de cambiar la base para una versión nueva, la app guarda una copia en `~/.statspro/backups` y conserva las últimas cinco. Si abrís con una versión vieja una base de una versión más nueva, la app no la toca y te avisa. Un partido se guarda entero o no se guarda: si algo falla a mitad de camino, no quedan jugadores ni partidos a medias. Tampoco se puede cargar dos veces el mismo partido ni la misma inscripción, y un jugador puede sumar hasta 50 minutos en un partido, para contemplar las prórrogas.

Si el rival tiene dos jugadores con el mismo nombre, la app ya no le asigna las estadísticas a uno cualquiera: frena la carga y te dice cuál es el problema. Los nombres se comparan igual en todos lados, sin que importen las mayúsculas, las tildes ni los espacios de más. El archivo de registro ya no guarda nombres de jugadores, que en las formativas son menores de edad. Si la app no puede arrancar o una pantalla falla al abrir, ves un mensaje claro en lugar de que se cierre, y el motivo queda en el registro. Además, el instalador pesa menos, porque se sacó una librería que viajaba adentro sin usarse.

### Lo que todavía no hace

Las estadísticas avanzadas, como la eficiencia, las posesiones, los líderes y las comparativas, llegan en las próximas versiones. A mano solo se cargan partidos de tus clubes; los partidos entre otros clubes entran importando la planilla. La sesión recordada todavía no vence, así que cualquiera que use tu usuario de la computadora entra sin contraseña, y un club propio todavía no se puede renombrar ni borrar. El instalador de Windows sigue sin firmar: la primera vez Windows muestra "Windows protegió su PC", y se abre con _Más información → Ejecutar de todas formas_.

### Quiénes la hicieron

- Nicolas Piñera ([nicopinera](https://github.com/nicopinera))
- Marcos Battigane ([marcosbattigane](https://github.com/marcosbattigane))

## [1.0.0] - 2026-11-28

La primera versión de StatsPro. Es una aplicación de escritorio para que un entrenador de básquet registre los
partidos de su club y tenga a mano las estadísticas de su plantel, sin planillas sueltas ni internet. Se instala en
Windows o en Linux, no necesita tener Python y guarda todo en tu computadora.

### Tu cuenta y tus clubes

Te creás una cuenta con nombre, email y contraseña. Si marcás **"Recordarme"**, la próxima vez que abras la app
entrás directo, con el mismo club con el que estabas trabajando. Podés tener más de un club propio y elegir con cuál
trabajar; el club activo se ve siempre en la barra de arriba. Los clubes rivales se crean solos cuando cargás un
partido contra ellos, y si escribiste mal un nombre lo podés corregir o borrar desde "Mis clubes".

### El plantel

En "Jugadores" está tu plantel, con un buscador que filtra mientras escribís. Podés agregar jugadores, editarlos y
darlos de baja con su fecha. Si querés sumar a alguien que ya existe, la app te avisa en qué club está, y si quedó
sin club te ofrece sumarlo en vez de crearlo dos veces. También podés ver a todos los jugadores de todos los clubes.

### Torneos, inscripciones y listas de buena fe

En "Torneos" cargás las competencias con sus categorías (U13, U15, Primera...), inscribís a tu club y armás la lista
de buena fe de cada inscripción. Al inscribirte, todo el plantel puede entrar a la lista de una vez; después podés
sumar o sacar jugadores de a varios. Si alguno no puede entrar, la app te dice por qué.

### Cargar un partido

Un asistente de tres pasos:

1. **Datos del partido:** torneo, fecha, estadio, rival y si jugaste de local o de visitante.
2. **Boxscore:** elegís hasta 12 convocados de tu lista y completás la planilla, que se maneja como un Excel. Los
   puntos y los totales del equipo se calculan solos. Del rival podés cargar solo el resultado, sus totales o el
   boxscore de cada jugador. Los puntos por cuarto son opcionales.
3. **Confirmar:** un resumen con el marcador antes de guardar. Te avisa si cargaste menos de 5 jugadores o si el
   partido parece repetido.

Si algo está mal, la planilla marca el jugador y la columna con el error, y no se guarda nada a medias.

### Ver tus partidos y tus números

En "Partidos" están todos los partidos del club, con el resultado y si ganaste o perdiste. Cada uno se abre en su
propia pantalla, con el marcador, los puntos por cuarto, los totales de cada equipo y el boxscore completo. Desde ahí
se puede **editar** o **eliminar**. La pantalla de inicio muestra el último partido y los líderes del club en
promedio de puntos, rebotes y asistencias.

### Ayuda y avisos

- El botón **"Guía"** del menú abre un manual corto de uso.
- Al abrir, la app se fija si hay una **versión nueva** y, si la hay, te ofrece descargarla. Lo hace como mucho una
  vez por día y, si no hay internet, sigue sin avisar.
- Si algo falla, la app te muestra un mensaje claro y guarda el detalle en un archivo de registro para poder
  reportarlo.

### Lo que todavía no hace

- La sesión recordada no vence: cualquiera que use tu usuario de la computadora entra sin contraseña.
- No se pueden cargar partidos entre dos clubes que no son tuyos.
- No se puede renombrar ni borrar un club propio.
- El instalador de Windows no está firmado: la primera vez Windows muestra "Windows protegió su PC". Se abre con
  _Más información → Ejecutar de todas formas_.

### Quiénes la hicieron

- Nicolas Piñera ([nicopinera](https://github.com/nicopinera))
- Marcos Battigane ([marcosbattigane](https://github.com/marcosbattigane))
