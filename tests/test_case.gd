class_name TestCase
extends RefCounted

var tree: SceneTree
var checks := 0
var failures: Array[String] = []

func check(condition: bool, message: String) -> void:
	checks += 1
	if not condition:
		failures.append(message)

func equal(actual: Variant, expected: Variant, message: String) -> void:
	check(actual == expected, "%s: esperado %s, obtenido %s" % [message, expected, actual])
