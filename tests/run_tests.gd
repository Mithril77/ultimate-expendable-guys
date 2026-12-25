extends Node
## Minimal test runner. Runs every test_* method in every tests/test_*.gd.
## godot --headless --path . res://tests/run_tests.tscn


func _ready() -> void:
	var failures := 0
	var count := 0
	for file in ResourceLoader.list_directory("res://tests/"):
		if not (file.begins_with("test_") and file.ends_with(".gd")):
			continue
		var suite: TestSuite = load("res://tests/" + file).new()
		for method in suite.get_method_list():
			if not method.name.begins_with("test_"):
				continue
			count += 1
			suite.failures.clear()
			suite.call(method.name)
			failures += 1 if suite.failures else 0
			print("%s %s: %s %s" % ["FAIL" if suite.failures else "ok  ", file, method.name, "; ".join(suite.failures)])
	print("%d tests, %d failed" % [count, failures])
	get_tree().quit(1 if failures or count == 0 else 0)
