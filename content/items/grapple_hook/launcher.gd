extends Node3D
## Models get replaced when swapping slots. Keep one stable RPC path for the match.

const GRAPPLE := preload("res://content/items/grapple_hook/grapple.gd")


func _ready() -> void:
	var game := get_tree().get_first_node_in_group(&"match") as Match
	if game and game.is_ancestor_of(self) and not game.has_node("Grapple"):
		_install.call_deferred(game)


func _install(game: Match) -> void:
	if is_instance_valid(game) and not game.has_node("Grapple"):
		var grapple := GRAPPLE.new()
		grapple.name = "Grapple"
		game.add_child(grapple)
