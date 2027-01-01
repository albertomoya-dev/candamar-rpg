# Fase: el prólogo con su aspecto y sonido finales

**Objetivo:** que el prólogo tenga el aspecto, el sonido y la dificultad definitivos y sirva de modelo para las demás regiones.
**Decidido por el autor (2026-12-31):** arte propio. Quiere mejorar las animaciones de combate, las habilidades, la interfaz y los interiores, y añadir minimapa y hierba en movimiento.
**Validación:** `CLAUDE.md`. Cada entrega pasa por las mesas y después por el autor antes de empezar la siguiente.

## Decisiones técnicas
- El mundo se dibuja en un lienzo de 640×360 y se amplía ×2 a 720p, ×3 a 1080p, ×4 a 1440p y ×6 a 4K, siempre exacto. Los textos van a la resolución de la pantalla.
- Casilla de 32×24 píxeles del lienzo. Las reglas (`src/core`) no cambian.
- Los dibujos salen de `tools/arte/` (Python) y se guardan en `assets/img/`. Cada personaje es una hoja recortada con su índice en JSON.
- `Stage` (`src/ui/stage.gd`): lienzo, suelo, piezas, luz y clima. `Actor` (`src/ui/actor.gd`): un personaje animado. `Effects` (`src/ui/effects.gd`): partículas, proyectiles y destellos. `data/scenery.json`: qué piezas y luces tiene cada lugar.

## Cambio de escala (decidido por el autor el 2027-01-01)
Entre las muestras de `prototipos/escala/muestra/`, el autor eligió la **C**: una vez y media más píxeles, humano de unos 60 de alto, cinco tonos por material. La distancia de cámara no cambia. Se trabaja en la rama `arte-fino`; `main` sigue jugable.

Orden:
1. [x] Prueba de movimiento del héroe a la escala nueva: andar, correr y golpear. Aprobada por el autor el 2027-01-01.
2. [ ] Medidas fijas del combate reunidas en `Stage.ART`, con valor 1 y sin cambios a la vista.
3. [ ] **Primer mapa: la aldea**, recorrida con la cámara y la luz de `Stage`. Casa propia, taberna, molino, casa de Jimena, caminos, bosque y roble.
4. [ ] Sonido y música de ese mapa (véase abajo).
5. [ ] Interiores, molino y cueva a la escala nueva; `Stage.ART` pasa a 1,5.
6. [ ] Los demás personajes, uno a uno. Después, efectos, retratos e iconos.

Casilla nueva: 48×36 píxeles. En el monitor de 1440 cada píxel se amplía ×2 exacto; en el de 1080, ×1,5 con el ajuste que ya hace `Stage`.

## Sonido
La primera tanda (MOSS-SoundEffect) no le valió al autor: los golpes no suenan a corte ni el aire a aire. Solo se salva la mesa volcada B. Se retoma cuando esté la aldea:
- Probar otro método con **un solo sonido**, la espada al aire, antes de hacer más: por capas con un programa propio, y comparado con otro modelo.
- El autor quiere música de ambiente además de efectos.
- Sin decidir: el motivo musical del plato de barro y si la nana se esconde en la música (esto último pasa antes por la mesa de historia).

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
