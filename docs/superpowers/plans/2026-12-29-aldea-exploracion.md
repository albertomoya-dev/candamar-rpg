# Aldea y exploración: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Recorrer libremente la aldea y sus interiores, y que la pelea del molino empiece y termine en el mismo mapa.

**Architecture:** `Area` (mapa, colisiones, rutas) y `GameState` (vida, heridas, sucesos) son reglas sin pantalla. `ExploreView` dibuja y mueve; `BattleView` pelea; `Game` pasa de una a otra. Ambas vistas comparten posición del tablero y dibujos (`Art`).

**Spec:** `docs/superpowers/specs/2026-12-29-prototipo-design.md` (paso 2)

## Decisiones
- Posición continua en unidades de casilla; el cuerpo mide 0,6 casillas y resbala por las paredes.
- WASD o flechas, o clic para ir. E o clic para hablar y usar.
- La pelea empieza al llegar a la columna 5 del molino, con la vida y heridas que lleves.
- Ganar: sello recuperado y bandidos fuera. Perder: despiertas en casa con media vida y una herida. Dormir cura todo.
- Los personajes dicen frases sueltas que dependen de lo ocurrido. Los diálogos con opciones son el paso 3.

## Review Focus
1. Caída de fotogramas: un paso grande no atraviesa paredes.
2. Salir de un interior no te devuelve dentro al instante.
3. Clic en un sitio inaccesible: no hace nada.
4. Perder varias veces seguidas: siempre se puede dormir y volver.
5. Volver al molino tras ganar: no se repite la pelea.

## Tareas
- [x] `Area` y `GameState` con pruebas
- [x] `Art`, `ExploreView`, `Game` y adaptación de `BattleView`, con pruebas y capturas
