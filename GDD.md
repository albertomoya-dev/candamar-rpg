# GDD: RPG del trono vacío (título provisional)

Borrador 1 · 29 de diciembre de 2026

**Cómo leer este documento**
- **[D]** Decidido.
- **[P]** Propuesta, pendiente de confirmar.
- **[?]** Sin definir.

Todos los nombres propios son provisionales.

## 1. Visión

**[D]** RPG de fantasía medieval en pixel art, con el encanto de Stardew Valley y más detalle, en el que las decisiones cambian la historia como en un juego de rol de mesa. Empiezas siendo un simple campesino y compites por un trono vacío.

**Pilares**
1. **Tus decisiones pesan.** Cambian la historia, los personajes y las zonas disponibles.
2. **Te forjas a ti mismo.** No eliges clase: surge de cómo juegas.
3. **El mundo premia la curiosidad.** Está lleno de secretos que el juego no señala.
4. **Solo o en grupo.** Todo se puede completar en solitario; en grupo se abren otras vías.

**Proyecto [D]:** personal, con intención de publicarlo. El autor decide qué juego se hace; Claude lleva la programación y el diseño técnico, con su ayuda.

## 2. Historia

**[D]** Historia larga, lo más cerca posible de 40 horas.
**[D]** Tono oscuro y cruel.
**[P]** Trama completa en `docs/historia/01-trama.md` (contiene todos los secretos). Amplía lo que sigue y, si algo no coincide, manda ese documento.
**[P]** El prototipo es el comienzo real: el campesino consigue la convocatoria y parte hacia la capital, y lo que hizo con el sello tiene consecuencias más adelante.

### Premisa [D]
El rey ha muerto sin descendencia y nadie es digno del trono. Se convoca a quienes quieran optar a él, y tú, un campesino, te presentas. Tendrás que recorrer el mundo superando pruebas y ganando **galardones** por derrotar o apresar a distintas amenazas.

- Otros pretendientes recorren el mismo camino. Te los encontrarás varias veces y a menudo tendrás que luchar contra ellos.
- Otros reinos quieren eliminar en secreto a todos los pretendientes para conquistar el reino.
- La historia culmina con la llegada al trono, por múltiples caminos y a distinto ritmo.

### Por qué puede presentarse un campesino [P]
Una ley antigua, la **Ley del Trono Vacío**, dice que si se extingue la sangre real, la corona queda abierta a cualquiera que reúna los galardones. Los nobles la consideran una vergüenza y harán lo posible por que no gane alguien del pueblo.

### El secreto de fondo [P]
El rey sí tuvo descendencia. Alguien borró ese recuerdo de todo el reino, incluida la memoria del propio heredero.

- **El heredero es uno de los pretendientes, y no lo sabe.** Cambia en cada partida.
- Las pistas están en rumores que no cuadran, retratos con una figura raspada, reliquias rotas y muertos que recuerdan lo que los vivos olvidaron.
- Se puede terminar el juego sin descubrirlo. Quien preste atención desbloquea otros desenlaces.

### Los pretendientes [P]
Avanzan por su cuenta: ganan galardones y cambian de bando. Ninguno muere fuera de escena antes de que lo conozcas bien, y el heredero solo puede morir por una decisión tuya. A cada uno puedes vencerlo, humillarlo, perdonarlo, aliarte con él o traicionarlo, y lo recordará.

| Pretendiente | Quién es | Qué lo mueve |
|---|---|---|
| La capitana | Veterana de la guardia real | Cree que falló al rey |
| El noble arruinado | Último de una casa caída | Recuperar su apellido |
| La curandera | Muy querida por el pueblo | Acabar con la nobleza |
| El impostor | Falsifica sus galardones | Sobrevivir a sus deudas |
| El niño prodigio | Mago manejado por su tutor | Que lo dejen en paz |

### Los reinos vecinos [P]
| Reino | Método |
|---|---|
| Imperio del sur | Compra voluntades y financia a un pretendiente títere |
| Clanes del norte | Ataque directo a los pretendientes |
| Ciudad de la Marea (parte de una región, no un reino) | Asesinos y espías |

### Estructura [P]
1. **Prólogo:** tu aldea, tu vida de campesino y la convocatoria.
2. **La llamada:** llegada a la capital, primeros rivales y primer galardón.
3. **Los galardones:** mundo abierto. Hay siete regiones, tres grandes y cuatro medianas, y necesitas cinco galardones, en el orden que quieras.
4. **La caza:** empiezan a aparecer pretendientes muertos y se destapa la conspiración.
5. **El trono:** tus alianzas, enemigos y descubrimientos determinan el desenlace.

### Desenlaces
**[D]** Se aceptan los cinco desenlaces. En todos, quien completa la historia acaba liderando el reino, aunque no lleve la corona.

| Desenlace | Qué ocurre | Cómo lideras [P] |
|---|---|---|
| **Rey del pueblo** | Te coronan por méritos y apoyo popular | Reinas con el pueblo de tu lado y los nobles en contra |
| **Rey conquistador** | Tomas el trono por la fuerza | Reinas por miedo, con rebeliones |
| **Rey títere** | Un reino vecino te corona y te cobra el favor | Reinas, y puedes obedecer o preparar la ruptura |
| **La mano del heredero** | Descubres la verdad y coronas a otro | El heredero no sabe gobernar y te nombra regente: él lleva la corona y tú decides |
| **El trono roto** | Acabas con la monarquía | El pueblo te elige Protector del reino: mismo poder, sin corona |

### El final en cooperativo: el Concilio [D]
En grupo, la historia cambia ligeramente: el reino pasa a regirse por un concilio formado por todos los jugadores, de 2 a 5 miembros.

**[P]**
- La Ley del Trono Vacío permite presentarse como **concilio**, una fórmula antigua que nadie usaba desde hace siglos.
- Los cinco desenlaces se mantienen, adaptados: concilio del pueblo, conquistador, títere, regente o protector.
- Cada miembro ocupa un asiento según cómo haya jugado: Guerra, Sombras, Saber, Tesoro o Pueblo.
- Las decisiones importantes se votan. En caso de empate decide el Portavoz, un cargo que rota.

### Después del final
**[D]** Se puede seguir jugando en el mismo mundo.
**[P]** El mundo te trata según tu desenlace. Como líder del reino, puedes viajar de incógnito para seguir encontrando eventos.

## 3. Mundo y eventos

- **[D]** Mundo amplio, con muchos eventos aleatorios. El mapa puede ser el mismo entre partidas, pero cambian NPCs, zonas accesibles y sucesos.
- **[D] Eventos errantes:** encuentros, encargos y tesoros. Si los ignoras, pueden volver a salir. Si los completas, no se repiten.
- **[D] Eventos con consecuencias:** muertes, alianzas o zonas que se cierran. Son permanentes en esa partida, y el juego da pistas de que algo importante está en marcha.
- **[D] Compensación de mala suerte:** un evento raro se vuelve algo más probable cuanto más tarda en salir.
- **[D] Secretos:** easter eggs y pistas escondidas en los textos. Ejemplo: una misión menciona de pasada un tesoro; si lo buscas por tu cuenta, está allí y tiene guardianes.
- **[D] Mazmorras repetibles** dentro de la partida.

## 4. Modos de juego

### Mundo individual [D]
- Solo juega su dueño. No se puede invitar a nadie, salvo en mazmorras y zonas similares.

### Mundo cooperativo [D]
- El grupo juega la historia junto de principio a fin.
- Si falta alguien, el mundo queda cerrado hasta que estén todos.
- Al terminar la historia, el grupo puede seguir jugando junto, y cada jugador recibe una copia del mundo para jugar por separado.

- De 2 a 5 jugadores.

### Reglas propuestas [P]
- Se copia el mundo, no el personaje: hay un solo inventario y un solo nivel.
- Cada objeto único se consigue una sola vez por personaje.
- Tras 14 días sin conectarse un jugador, el resto puede votar por unanimidad seguir sin él. El mundo se adapta y quien se va recibe una copia para terminarla solo.
- En mazmorras, cada jugador tiene su propio botín.

### Diseño para uno o varios
- **[D]** Todo obstáculo se puede superar en solitario. Ejemplo: entre dos se mueve un tronco para cruzar el río; solo, hay que buscar otro camino.
- **[P]** Ninguna parte obligatoria exige un número exacto de jugadores.

### Arena
- **[D]** Multijugador en el que se usan los personajes de tus partidas, con todo lo que han conseguido.
- **[P]** Los turnos tienen tiempo límite.
- **[?]** Formatos, emparejamiento, recompensas y equilibrio del equipo.

## 5. Personaje

### Creación [D]
- Se elige raza o se genera al azar.
- Se empieza como campesino, sin clase.
- **[P]** Las primeras armas son herramientas: azada, hoz, honda, cayado.

### Razas
- **[D]** No hay razas villanas ni bandos por raza. En cualquier reino conviven todas, y los conflictos son entre reinos.
- **[D]** En cooperativo, cada jugador puede ser de la raza que quiera.
- **[D]** Humano, elfo, enano, orco, trol y trasgo, más cuatro razas originales: dos vistosas y dos corpulentas.
- **[P]** Las cuatro originales y los rasgos de todas.
- **[P]** Cada raza da un rasgo de combate o exploración, pero no cierra ningún camino ni clase.

| Raza | Cómo es | Rasgo |
|---|---|---|
| Humano | Adaptable y ambicioso | Avanza algo más rápido en su segundo camino |
| Elfo | Longevo y observador | Percibe secretos cercanos |
| Enano | Bajo, recio y artesano | Ve en la oscuridad y saca más de los minerales |
| Orco | Fuerte y de palabra firme | Pega más fuerte cuando está malherido |
| Trol | Enorme y desgarbado | Se regenera poco a poco, salvo de las quemaduras |
| Trasgo | Pequeño, listo y rápido | Cabe por pasos estrechos y regatea mejor |
| **Nocturno** (vistosa) | Piel como el cielo nocturno, con constelaciones que brillan | De noche ilumina y sus habilidades mejoran |
| **Florecido** (vistosa) | Piel de corteza clara y pelo de hojas y flores que cambia con la estación | Su rasgo cambia con cada estación |
| **Astado** (corpulenta) | Grande, con cuernos de toro, ciervo o carnero | Embiste y empuja enemigos y obstáculos |
| **Pétreo** (corpulenta) | Cuerpo de roca con vetas de mineral | Muy resistente, pero lento; no se le puede empujar |

**[P]** Toda ruta que abra un rasgo de raza tiene alternativa para las demás.

### Forja de clases
- **[D]** Tus acciones, equipo, habilidades y puntos te acercan a un camino. Cada camino tiene su árbol de talentos y se pueden mezclar.
- **[D]** Hay misiones de clase. **[P]** Completar una da el paso final a la clase.
- **[P]** Máximo de dos caminos. El primero es para siempre y el segundo se puede cambiar.

**Caminos [P]:** Acero (armas), Furia (bárbaro), Acecho (arco y sigilo), Arcano (magia), Muerte (nigromante) y Savia (naturaleza y curación).

| Mezcla | Clase | Rasgo |
|---|---|---|
| Acero + Furia | Rompeasedios | Destroza el escenario y lo usa como arma |
| Acero + Acecho | Cazarrecompensas | Marca una presa y usa trampas y redes |
| Acero + Arcano | Caballero arcano | Guarda hechizos en su espada |
| Acero + Muerte | Juramentado hueco | Cuando cae, pelea un turno más |
| Acero + Savia | Guardián de espinas | Su armadura viva hiere a quien le golpea |
| Furia + Acecho | Montero salvaje | Caza junto a una bestia |
| Furia + Arcano | Portatormentas | Magia potente que no controla del todo |
| Furia + Muerte | Devorador de almas | Se fortalece con cada muerte cercana |
| Furia + Savia | Pielbestia | Se transforma por partes |
| Acecho + Arcano | Arquero arcano | Flechas que atraviesan muros o se teletransportan |
| Acecho + Muerte | Susurratumbas | Los muertos espían para él |
| Acecho + Savia | Ponzoñero | Cultiva y combina venenos |
| Arcano + Muerte | Tejealmas | Une vidas: si hieres a uno, sufre el otro |
| Arcano + Savia | Tejedor de estaciones | Cambia el clima del combate |
| Muerte + Savia | Micomante | Levanta cadáveres con hongos |

## 6. Combate

**Referencias [D]:** Stoneshard (combate táctico por casillas) y Dungeons & Dragons (tiradas y libertad de acción).

### Base [D]
- Mixto: exploración libre y peleas por turnos.
- La pelea ocurre en el mismo mapa, sin cambiar de pantalla: aparece una cuadrícula y empiezan los turnos.
- Importan la posición, la distancia, los obstáculos y el entorno: volcar mesas, prender fuego, empujar.
- Pocas habilidades: 6 equipadas, que se cambian fuera de combate. Gastan energía y tardan unos turnos en volver a estar disponibles.
- Los ataques casi nunca fallan del todo: dan de lleno, rozan o son críticos.
- Heridas por zonas: una pierna herida frena y un brazo herido reduce el daño.
- La comida da ventajas, pero no es obligatoria para sobrevivir.

### Tiradas de dado [D]
- Se usan en acciones arriesgadas: engañar, intimidar, robar, volcar la mesa, saltar por la ventana.
- Mejoran según el personaje.
- Fallar cambia la situación, no se limita a negar la acción.

### Propuestas [P]
- El grupo actúa a la vez en su turno, para evitar esperas.
- Algunas peleas se pueden evitar hablando, engañando o huyendo.
- Contra pretendientes se puede vencer sin matar.
- **Al caer en combate:** despiertas en un lugar seguro con una herida que hay que curar y algo menos de oro. No pierdes objetos únicos, pero el mundo sigue: quien te venció puede haber avanzado o haberse llevado un galardón.
- **Modo de muerte permanente** opcional, para quien busque un reto.

**[?]** Orden de los turnos, acciones por turno y números concretos.

## 7. Profesiones

### Para todos [D]
Cocina, pesca y peletería. No ocupan hueco.

### De recolección
**[D]** Minería y herboristería, que alimentan a otras profesiones.
**[P]** Se añaden Arqueología y Captación de esencias.

| Recolección | Qué obtiene |
|---|---|
| Minería | Metales, gemas, minerales |
| Herboristería | Plantas, hongos, pigmentos |
| Arqueología | Reliquias, fragmentos, textos antiguos |
| Captación de esencias | Restos de magia de lugares, tormentas y criaturas |

### Especialidades
**[D]** la lista. **[P]** las dependencias.

| Especialidad | Qué hace | Necesita |
|---|---|---|
| Herrería | Armas y armaduras | Minería |
| Alquimia | Pociones, venenos, bombas | Herboristería |
| Encantamiento | Mejora el equipo con magia | Esencias y gemas de minería |
| Tatuador de runas | Graba poderes en la piel | Pigmentos de herboristería y esencias |
| Falsificador | Cartas y sellos falsos que abren diálogos | Tintas de herboristería y metal de minería |
| Domador de ecos | Habla con los recuerdos de los muertos | Reliquias de arqueología |
| Cartógrafo | Mapas que revelan zonas ocultas | Nada: explorar |
| Rumorólogo | Cruza rumores para localizar secretos | Nada: hablar |

### Reglas [P]
- Cada personaje tiene una recolección y una especialidad, además de las de todos.
- Los materiales básicos que no recolectas se pueden comprar a NPCs, para que jugar solo no te bloquee.
- El arqueólogo también restaura las reliquias que encuentra.

## 8. Objetos

- **[D]** Botín base fijo y parecido para todos, más objetos raros con poca probabilidad.
- **[D]** Existen objetos únicos.
- **[D]** No se pueden pasar objetos entre tus personajes.
- **[P]** Los legendarios abren formas nuevas de jugar, en vez de ser solo más fuertes.
- **[?]** Intercambio entre jugadores de un mismo grupo.

## 9. Arte y sonido

- **[D]** Pixel art más detallado que Stardew Valley.
- **[?]** Tamaño de los personajes, paleta, quién hace el arte y música.

## 10. Fases de desarrollo [P]

1. **Prototipo:** la aldea, una pelea por turnos y un encargo con dos o tres desenlaces.
2. **Primera región en solitario:** pueblo, bosque, una mazmorra, eventos, secretos, un pretendiente rival y tres caminos (Acero, Acecho y Arcano) con sus mezclas. Tres razas: humano, enano y orco.
3. **Historia completa en solitario.**
4. **Cooperativo:** mazmorras con invitados y después mundos de grupo.
5. **Arena.**

El código tendrá en cuenta el online desde el principio, aunque se active más tarde.

**[D]** Godot 4, empezando por PC. Las decisiones técnicas están delegadas en Claude. Diseño del prototipo en `docs/superpowers/specs/2026-12-29-prototipo-design.md`.

## 11. Preguntas abiertas

1. Combate: orden de turnos, acciones y números.
2. Arena.
3. Arte: propio, comprado o encargado.
