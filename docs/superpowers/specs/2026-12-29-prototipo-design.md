# Diseño del prototipo

29 de diciembre de 2026 · Pendiente de aprobación · Visión completa en `GDD.md`

## Para qué sirve
Comprobar, antes de invertir en arte e historia, si divierten las tres cosas que sostienen el juego: el combate por turnos, las decisiones con consecuencias y la forja de clase.

**Ha funcionado si** el autor termina una partida de 10 a 15 minutos y le apetece repetirla para probar otro camino.
**Ha fracasado si** el combate se hace lento, o si las decisiones parecen distintas pero llevan a lo mismo.

## Qué se juega
**Lugar:** una aldea pequeña con taberna, molino, casa del jugador y un trozo de bosque.

**Encargo: "El sello del heraldo".** Llega un heraldo con la convocatoria al trono, pero tres bandidos le han robado el sello y se esconden en el molino. Sin sello, nadie de la aldea puede presentarse.

| Cómo lo resuelves | Consecuencia visible |
|---|---|
| Peleas y vences | Recuperas el sello; la aldea te admira y el molino queda dañado |
| Convences o intimidas (dado) | Los bandidos se van; su jefa te recordará |
| Robas el sello con sigilo (dado) | Nadie sabe que fuiste tú; los bandidos se vengan de otro vecino |
| Les dejas quedárselo a cambio de una parte | Consigues un sello falso y oro; el heraldo desconfía |

Fallar una tirada no termina el encargo: empeora la situación y puede acabar en pelea. Perder la pelea tampoco lo termina: despiertas en casa herido y los bandidos exigen un pago por el sello.

**Secreto:** un vecino menciona de pasada un roble donde su abuelo enterró algo. Ninguna misión lo señala. Si vas, hay un objeto y un enemigo que lo guarda.

**Eventos errantes:** dos encuentros que salen al azar, vuelven si los ignoras y no se repiten si los completas.

**Final:** el heraldo te entrega la convocatoria, con un resumen de lo que has provocado y del camino que estás forjando.

## Sistemas incluidos
- **Exploración** libre con teclado y ratón.
- **Combate** en el mismo mapa: cuadrícula, 6 huecos de habilidad, energía, esperas entre usos, cobertura, empujones y heridas en brazo y pierna. Golpe pleno, roce o crítico.
- **Turnos:** primero actúa tu bando y luego el enemigo. Cada personaje tiene un movimiento y una acción.
- **Diálogos** con opciones y tiradas de d20 más bonificación. La dificultad se muestra antes de elegir.
- **Forja:** tus actos suman hacia Acero, Acecho o Arcano. Al llegar al umbral aparece el aviso y se desbloquea una habilidad.
- **Personaje:** humano, enano u orco.

## Fuera del prototipo
Cooperativo, arena, profesiones, árboles de talentos completos, mezclas de clases, guardado de partida, sonido definitivo y arte final.

## Formas de abordarlo
1. **Solo combate.** Lo más rápido, pero no prueba las decisiones, que son la mitad del juego.
2. **Historia en texto y combate después.** Prueba las decisiones, pero deja el mayor riesgo para el final.
3. **Una pieza pequeña con todo, empezando por el combate. Elegida.** Cuesta algo más, pero es lo único que muestra cómo se siente el juego completo.

## Decisiones técnicas (delegadas en Claude)
- **Godot 4, en PC con Windows, con GDScript tipado.** Los proyectos son archivos de texto y se pueden probar desde la terminal, así que Claude puede programar y verificar sin depender del editor.
- **Reglas separadas de lo visual.** Combate, dados, eventos y forja funcionan sin pantalla y tienen pruebas automáticas.
- **Toda acción es una orden** que las reglas validan y aplican, y el azar parte de una semilla. Es lo que permitirá añadir el online sin rehacer el juego.
- **Contenido en archivos de datos:** diálogos, habilidades, objetos, enemigos y eventos se cambian sin tocar código.
- **Casillas de 32×32** y dibujos provisionales sencillos.
- **Git** desde el primer día.

## Orden de construcción
1. Pelea contra tres bandidos con dibujos provisionales.
2. Aldea y exploración, con entrada y salida del combate.
3. Diálogos, dados y las cuatro soluciones del encargo.
4. Forja, eventos errantes y secreto.
5. Partida completa y ajustes con las impresiones del autor.

Al final de cada paso hay algo que probar.
