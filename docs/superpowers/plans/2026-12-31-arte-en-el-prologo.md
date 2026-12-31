# Fase: el prólogo con su aspecto y sonido finales

**Objetivo:** que el prólogo tenga el aspecto, el sonido y la dificultad definitivos y sirva de modelo para las demás regiones.
**Decidido por el autor (2026-12-31):** arte propio. Quiere mejorar las animaciones de combate, las habilidades, la interfaz y los interiores, y añadir minimapa y hierba en movimiento.
**Validación:** `CLAUDE.md`. Cada entrega pasa por las mesas y después por el autor antes de empezar la siguiente.

## Decisiones técnicas
- El mundo se dibuja en un lienzo de 640×360 y se amplía ×2 a 720p, ×3 a 1080p, ×4 a 1440p y ×6 a 4K, siempre exacto. Los textos van a la resolución de la pantalla.
- Casilla de 32×24 píxeles del lienzo. Las reglas (`src/core`) no cambian.
- Los dibujos salen de `tools/arte/` (Python) y se guardan en `assets/img/`. Cada personaje es una hoja recortada con su índice en JSON.
- `Stage` (`src/ui/stage.gd`): lienzo, suelo, piezas, luz y clima. `Actor` (`src/ui/actor.gd`): un personaje animado. `Effects` (`src/ui/effects.gd`): partículas, proyectiles y destellos. `data/scenery.json`: qué piezas y luces tiene cada lugar.

## Entregas
1. **Pelea**
   - [ ] Personajes: humano, enano, orco, bandido, arquero (la arquera), jefa, raigón y raicilla.
   - [ ] Un gesto por habilidad: golpe, empujón, honda, arco, hoja cargada, volcar mesa, aliento, látigo. También esquivar, herida y muerte.
   - [ ] Molino y cueva con piezas propias; mesas que se vuelcan.
   - [ ] Interfaz de combate: retratos con vida, tarjetas de habilidad con icono, avisos de turno y cifras de daño.
   - [ ] Legibilidad cuerpo a cuerpo: los muertos, apagados y debajo; objetivos marcados; cifra sobre la cabeza.
2. **Mundo:** aldea, casas y cueva para pasear; hierba, árboles y animales en movimiento; minimapa; noche, robo y eventos.
3. **Interfaz y diálogos:** título, retratos al hablar, dado, Decir, final del prólogo.
4. **Sonido:** ambiente, golpes, pasos, interfaz y música.
5. **Dificultad, guardado y opciones.**
6. **Guía de estilo** para las demás regiones.

## Casos que hay que probar en la pelea
- Toda habilidad y todo personaje tienen gesto y dibujo: ninguna combinación se queda sin animación.
- La vida mostrada coincide con la de las reglas al acabar cada orden.
- Clic real en la casilla correcta con el nuevo tamaño, en los bordes y fuera del tablero.
- Empujar contra pared, mesa, otra unidad y hasta la muerte.
- Emboscada: el enemigo actúa primero.
- Cambiar de pelea sin restos de la anterior.
