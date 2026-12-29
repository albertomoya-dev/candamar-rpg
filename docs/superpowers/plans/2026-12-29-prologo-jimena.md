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
