class_name Unit
extends RefCounted
## Estado de un combatiente. No contiene reglas de turno ni gráficos.

const LEG_PENALTY := 2
const ARM_FACTOR := 0.75

var id: String
var kind: String
var name: String
var team: int
var cell: Vector2i
var hp: int
var max_hp: int
var energy: int
var max_energy: int
var base_move: int
var power: int
var rage: float
var energy_regen := 2
var abilities: Array[String] = []
var cooldowns: Dictionary = {}
var wounds: Dictionary = {}
var moved := false
var move_origin := Vector2i(-1, -1)  # adónde volver si se deshace el movimiento
var acted := false

static func create(unit_id: String, unit_kind: String, unit_team: int, at: Vector2i) -> Unit:
	var data: Dictionary = GameData.table("units")[unit_kind]
	var u := Unit.new()
	u.id = unit_id
	u.kind = unit_kind
	u.name = data.name
	u.team = unit_team
	u.cell = at
	u.max_hp = int(data.hp)
	u.hp = u.max_hp
	u.max_energy = int(data.energy)
	u.energy = u.max_energy
	u.base_move = int(data.move)
	u.power = int(data.power)
	u.rage = float(data.get("rage", 1.0))
	u.abilities.assign(data.abilities)
	return u

func is_alive() -> bool:
	return hp > 0

func move_range() -> int:
	return maxi(1, base_move - (LEG_PENALTY if wounds.has("pierna") else 0))

func damage_factor() -> float:
	var factor := ARM_FACTOR if wounds.has("brazo") else 1.0
	return factor * (rage if hp * 2 < max_hp else 1.0)
