# RPG del trono vacío: pautas de trabajo

Responde siempre en español. El autor decide qué juego se hace y tiene la última palabra. Claude lleva la programación y el diseño, y le presenta las decisiones importantes con una recomendación.

- Diseño general: `GDD.md`
- Historia: `docs/historia/`
- Roles de las mesas: `docs/mesas.md`

## Validación (norma del autor)

### Historia
Cada vez que se escriba o cambie historia, la **mesa de historia** debate lo que se ha añadido, cambiado y quitado, y comprueba que tiene sentido.
1. Claude escribe.
2. La mesa opina por separado y después debate los desacuerdos.
3. Claude corrige los fallos claros.
4. **El autor la valida al final**, con un resumen de los cambios y de lo que quede por decidir.

### Desarrollo por fases
Todo se construye en fases que se puedan probar. Una fase no está terminada hasta pasar estos pasos, en este orden:
1. Claude la construye y pasa las pruebas automáticas.
2. **La revisan las mesas** que correspondan: desarrollo, arte y jugabilidad. Si trae textos o historia, también la de historia.
3. Claude corrige y vuelve a pasar las pruebas.
4. **La valida el autor**, probándola. Siempre es el último paso y quien da la fase por terminada.

Si el autor pide cambios importantes, vuelven a pasar por las mesas antes de enseñárselos otra vez.

No se empieza la fase siguiente sin esa validación.

### Cómo se usan las mesas
- Esta norma es la petición expresa del autor para lanzar subagentes en estos casos.
- Cada agente tiene una mirada distinta y opina primero sin ver a los demás.
- Claude elige cuántos: normalmente tres o cuatro por mesa, y solo las mesas afectadas.
- Los agentes revisan y no modifican archivos.
- Las mesas aconsejan. No sustituyen al autor ni a jugadores reales.
- Las erratas y los arreglos menores que no cambian historia, aspecto ni forma de jugar no necesitan mesa.

## Técnica
- Godot 4 con GDScript tipado. Las reglas van en `src/core`, sin nodos; lo visual, en `src/ui`; el contenido, en `data/*.json`.
- Pruebas: `godot --headless --path . -s tests/run_tests.gd -- <filtro>`.
- Tras cambios visuales, genera capturas con `tests/screenshot.gd` y míralas.

## Modelo de Claude
Petición del autor: antes de empezar un trabajo grande, Claude comprueba si el modelo en uso es el que conviene. Si no lo es, para, dice cuál usar y por qué, y espera a que el autor lo cambie con `/model`.
- **Opus**: aspecto nuevo, diseño, historia, reglas del juego, errores difíciles y todo lo que fije el modelo para el resto.
- **Sonnet**: trabajo repetitivo con el modelo ya cerrado, como variantes de objetos, contenido con un formato fijo o cambios mecánicos.
- El aviso se da al empezar un bloque de trabajo, no por cada tarea suelta.

## Arte y sonido
- Todo se hace con programas propios o con herramientas de IA gratuitas que permitan vender el juego. No se compra ni se copia material de terceros.
- De cada herramienta de IA que se use se anota la licencia, para la declaración de Steam.
