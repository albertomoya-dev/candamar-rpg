# Mejoras de combate, diálogos y dados: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Resolver el encargo del sello de varias formas, con tiradas y consecuencias visibles, y aplicar los comentarios del autor sobre el combate.

**Architecture:** `Dialogue` recorre nodos de `data/dialogues.json`, tira dados y cambia `GameState`, sin pantalla. `DialogueView` lo muestra. `Game` ejecuta la acción final: pelear, emboscada o final.

**Spec:** `docs/superpowers/specs/2026-12-29-prototipo-design.md` (paso 3)

## Decisiones
- Deshacer: solo si lo último que hizo el personaje fue moverse. Orden `undo_move`.
- d20 más bonificación de raza. Un 1 siempre falla y un 20 siempre acierta. Se muestra el porcentaje antes de elegir.
- Cada tirada fallida cierra esa vía y empeora la situación; en una emboscada los bandidos actúan primero.
- Salidas: pelea, convencidos, robo, trato y pago (solo tras perder). Todas cambian la aldea.

## Review Focus
1. Deshacer después de atacar o dos veces: se ignora.
2. Repetir una tirada fallida saliendo y volviendo a entrar: no se puede.
3. Ningún diálogo deja sin opciones ni en bucle sin salida.
4. Elegir opción mientras rueda el dado: se ignora.
5. Pagar sin oro suficiente: la opción no aparece.

## Tareas
- [x] Deshacer, esperas y alcance desde la casilla
- [x] `Dialogue` y contenido, con pruebas de todas las salidas
- [x] `DialogueView`, consecuencias en la aldea y final
