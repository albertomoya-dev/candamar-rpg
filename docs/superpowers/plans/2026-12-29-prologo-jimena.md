# Fase: el prólogo de Jimena

**Objetivo:** llevar al prólogo jugable los cambios que piden la trama (apartado 12) y la región del Hambre (apartado 8).
**Fuentes:** `docs/historia/01-trama.md`, `docs/historia/02-hambre.md`. **Validación:** `CLAUDE.md`.

## Tareas
- [x] **Nombre:** `GameState.create(race, hero_name)`, `GameState.name_problem(text)` y `GameState.fill(text)`, que sustituye `{nombre}`. Campo en el título; sin nombre válido no se empieza.
- [x] **Decir:** `Voice.normalize(text)` y `Voice.speak(state, area, text)` en `src/core/voice.gd`; respuestas en `data/voices.json`. Tecla Q y botón. Sin respuesta: «Nadie contesta.»
- [x] **Plato de más:** mesa de tu casa y de la taberna, dibujado y con texto. La apertura lo menciona.
- [x] **Jimena y Remedios** con nombre. Conversación `jimena` en la aldea y gallina Condesa, que acude si la llamas.
- [x] **Víspera:** tras hablar con el heraldo anochece y Jimena espera en tu casa. Pregunta para qué quieres la corona (cuatro respuestas) y después sale el resumen. Si robaste el sello, puedes confesárselo.
- [x] **Siembra:** Tomé pide la silla junto al fuego; pan de Hartura en la taberna.

## Casos que hay que probar
- Nombre vacío, con espacios, símbolos o igual al de un vecino.
- Decir con tildes, mayúsculas, artículo o dentro de una frase; línea vacía; escribir sin que se mueva el personaje.
- Condesa llamada antes o después del robo.
- La víspera con y sin robo, y que no se repita.
- Que ninguna conversación deje la partida sin salida.

## Revisión de las mesas (2026-12-30)
Dos rondas: ocho agentes en la primera y cuatro en la segunda. Todos los fallos señalados para esta fase están corregidos. Falta la validación del autor.

**Lo decide el autor**
- Que el rey muriera hace «tres semanas» (antes, «tres días»). Ya está puesto.
- Qué ocurre si alguien dice «Elia» en la cueva en una segunda partida. Hoy: «Nadie contesta.»

**Para la región del Hambre**
- `voices.json` necesita respuestas de frase exacta («Aquí vive el olvido» no debe contar como llamar a Olvido) y oyentes que sean objetos, como la puerta.

## Siguiente fase (acordada con el autor el 2026-12-30)
Antes de Hartura, el prólogo se lleva al aspecto y sonido finales y sirve de modelo para las demás regiones: dirección visual, mundo vivo, interfaz y diálogos, sonido, dificultad y guardado. Se parte de packs de sprites con licencia que permita vender el juego. No se compra nada sin preguntar al autor. Primer paso: dos o tres estilos de la misma escena de la aldea para que elija.

### Prueba de arte propio (2026-12-30)
**El autor eligió arte propio el 2026-12-31.** Sigue en `2026-12-31-arte-en-el-prologo.md`.

El autor prefirió intentar sprites propios antes que comprar un pack. La prueba está en `prototipos/arte/` y se abre con `probar_arte.bat`: aldea, pelea en rejilla e interior.

Cuatro rondas de la mesa de arte. Notas finales del director de arte (vendible: 7): escenario 7, personajes 7, animación 6,5, luz 7,5, tono 7,5, pelea 6. Veredicto: arte propio para todo, sin comprar pack. Han juzgado imágenes fijas y código, no el movimiento.

Arreglos que pidió la mesa, por orden:
1. Lienzo: el mundo a 480×270 (casillas de 32×24) y los textos a resolución nativa; decidir qué pasa a 720p y 1440p, que no son múltiplos enteros.
2. Cuerpo a cuerpo legible: muertos apagados y debajo, cifra por encima de la cabeza, vida bajo cada retrato y objetivos posibles marcados.
3. Cuartos por piezas, con tamaño, puertas y ventanas variables.
4. Lobo: cabeza de frente y espaldas, retrato de perfil y dos casillas de ancho.
5. Lecturas falsas: la cama parece un cuadro, el enano junto a la hoguera parece arder, el bandido de espaldas es un bulto y a la casa quemada le quedan paredes demasiado enteras. Jimena necesita una pose de luto.

Sin probar: rendimiento en gráficas integradas y ritmo de producción para una región entera.
