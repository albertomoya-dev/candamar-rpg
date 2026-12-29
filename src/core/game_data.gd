class_name GameData
extends RefCounted
## Carga el contenido del juego desde data/*.json.

static var _cache: Dictionary = {}

static func table(file: String) -> Dictionary:
	if not _cache.has(file):
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://data/%s.json" % file))
		assert(parsed is Dictionary, "JSON no válido: %s" % file)
		_cache[file] = parsed
	return _cache[file]

static func ability(id: String) -> Dictionary:
	return table("abilities")[id]
