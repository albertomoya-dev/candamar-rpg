# Pelea contra los bandidos: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Una pelea por turnos jugable contra tres bandidos en el molino, con dibujos provisionales.

**Architecture:** `Battle` contiene el estado y las reglas, sin nodos ni pantalla. Recibe órdenes (diccionarios), las valida, las aplica y devuelve una lista de eventos. `BattleView` solo dibuja el estado, envía órdenes y anima los eventos. La IA envía las mismas órdenes que el jugador.

**Tech Stack:** Godot 4.8, GDScript tipado, datos en JSON, ejecutor de pruebas propio sin dependencias.

**Spec:** `docs/superpowers/specs/2026-12-29-prototipo-design.md` (paso 1)

## Global Constraints

- Godot 4, PC con Windows, GDScript tipado.
- Reglas separadas de lo visual y con pruebas automáticas sin pantalla.
- Toda acción es una orden validada; el azar parte de una semilla.
- Contenido en archivos de datos.
- Casillas de 32×32 y dibujos provisionales.
- 6 huecos de habilidad. Cada personaje tiene un movimiento y una acción por turno.
- Primero actúa el bando del jugador y luego el enemigo.
- Resultado de un ataque: pleno, roce o crítico. Nunca fallo total.
- Razas: humano, enano y orco. Textos del juego en español.

## Review Focus

1. Orden ilegal (fuera de alcance, sin energía, casilla ocupada, turno ajeno): se rechaza y el estado no cambia.
2. Empujar contra un muro, el borde u otra unidad: no se solapan ni salen del mapa; hay daño por choque.
3. Enemigo sin camino hasta el jugador: termina su turno sin bloquear el juego.
4. Pierna herida: siempre queda al menos 1 casilla de movimiento.
5. Órdenes tras acabar la pelea o clics durante las animaciones: se ignoran.

Los cinco se prueban en las tareas 1 y 2, salvo los clics durante animaciones, que se prueban en la 3.

---

### Task 1: Reglas del combate

**Files:**
- Create: `project.godot`, `src/core/unit.gd`, `src/core/battle.gd`, `src/core/game_data.gd`, `data/abilities.json`, `data/units.json`, `data/battles.json`
- Test: `tests/run_tests.gd`, `tests/test_battle.gd`

**Interfaces:**
- `Unit`: `id: String`, `team: int` (0 jugador, 1 enemigo), `cell: Vector2i`, `hp`, `max_hp`, `energy`, `max_energy`, `base_move: int`, `power: int`, `abilities: Array[String]`, `cooldowns: Dictionary`, `wounds: Dictionary`, `moved: bool`, `acted: bool`, `is_alive() -> bool`, `move_range() -> int`
- `Battle.create(battle_id: String, race: String, seed: int) -> Battle`
- `Battle.apply(command: Dictionary) -> Array[Dictionary]`; una orden ilegal devuelve `[]`
- Órdenes: `{type="move", unit, to}`, `{type="ability", unit, ability, target}`, `{type="end_turn", team}`
- `Battle.reachable(unit: Unit) -> Dictionary` (casilla → coste), `Battle.targets(unit: Unit, ability_id: String) -> Array[Vector2i]`, `Battle.has_cover(attacker: Unit, target: Unit) -> bool`, `Battle.winner: int` (-1 mientras dura)

**Valores**
- Tirada de ataque 1-100: roce hasta 20 (50 % de daño), crítico desde 91 (150 %). La cobertura sube el roce a 50.
- Un crítico hiere al azar brazo (−25 % de daño) o pierna (−2 de movimiento, mínimo 1).
- La energía sube 2 por turno. El choque hace 4 de daño. Volcar una mesa adyacente crea cobertura que bloquea el paso.
- Humano: 40 vida, movimiento 5, poder 8. Enano: 48, 4, 8. Orco: 44, 5, 8, y +30 % de daño con menos de la mitad de la vida.
- Habilidades del jugador: tajo, empujón, honda, hoja cargada, volcar mesa, aliento.

- [x] Escribir las pruebas: movimiento y bloqueo, órdenes ilegales sin cambios, roce/pleno/crítico, cobertura, empujón y choque, heridas, energía y esperas, victoria y derrota, misma semilla con mismo resultado
- [x] Ejecutar `godot --headless --path . -s tests/run_tests.gd` y ver que fallan
- [x] Implementar hasta que pasen
- [x] Commit

### Task 2: IA enemiga

**Files:** Create `src/core/enemy_ai.gd`; Test `tests/test_enemy_ai.gd`

**Interfaces:** `EnemyAI.next_command(battle: Battle) -> Dictionary`; devuelve `end_turn` cuando no queda nada útil.

- [x] Pruebas: se acerca y ataca si llega; el arquero guarda distancia; sin camino termina el turno; 200 peleas automáticas acaban en menos de 100 rondas y sin órdenes ilegales
- [x] Implementar, comprobar que pasan y commit

### Task 3: Pantalla jugable

**Files:** Create `scenes/battle.tscn`, `src/ui/battle_view.gd`; Test `tests/test_battle_view.gd`

- [x] Elegir raza, ver casillas alcanzables y objetivos, barra de 6 habilidades (teclas 1-6), fin de turno (espacio), registro de lo ocurrido, vida y energía, y repetir al terminar
- [x] Prueba: la escena carga, un clic mueve al personaje y los clics durante animaciones se ignoran
- [x] Capturar la pantalla real y revisarla
- [x] Usar la simulación para ajustar la dificultad y commit
