class_name TestSuite
extends RefCounted

var failures: PackedStringArray = []


func check(condition: bool, message: String) -> void:
	if not condition:
		failures.append(message)


func check_equal(actual: Variant, expected: Variant) -> void:
	check(actual == expected, "expected %s, got %s" % [expected, actual])
