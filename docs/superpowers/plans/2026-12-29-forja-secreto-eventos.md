# Forja, secreto y eventos errantes: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Completar el prototipo (paso 4) y mostrar el daño y la vida en cifras.

**Architecture:** Los puntos de forja, los objetos y los eventos viven en `GameState`. Los datos dicen qué suma cada acto. Los lugares con pelea declaran en `areas.json` qué pasa al ganar y al perder.

**Spec:** `docs/superpowers/specs/2026-12-29-prototipo-design.md` (paso 4)

## Decisiones
- Forja: Acero, Acecho y Arcano. Al sumar 6 puntos se forja el primer camino, que es definitivo. Transforma una habilidad (siguen siendo 6) y da +2 a una tirada.
- Roble: cualquiera puede cavar, sin que ninguna misión lo diga. Debajo hay una cueva con guardián y un medallón (+1 de energía por turno) que apunta al heredero olvidado.
- Eventos: al entrar en la aldea, cada uno sale con un 35 %, y sube 15 puntos cada vez que no sale. Ignorado, se va y puede volver. Completado, no se repite.

## Review Focus
1. Caer en la cueva no debe afectar a la conversación con la jefa.
2. Entrar y salir de un diálogo no vuelve a sortear eventos.
3. Un evento completado no vuelve, ni siquiera en la misma visita.
4. Solo se forja un camino aunque dos lleguen a 6 a la vez.
5. El tesoro no se puede coger dos veces.

## Tareas
- [x] Cifras de daño y vida
- [x] Forja, objetos y eventos en las reglas, con pruebas
- [x] Cueva, buhonera y mensajero
