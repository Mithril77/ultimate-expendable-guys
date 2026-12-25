class_name WeaponDef
extends Resource
## One weapon. Lives at content/weapons/<id>/def.tres

@export var display_name := ""
@export var damage := 34
@export var cooldown := 0.35
@export var projectile_speed := 30.0
@export var projectile_lifetime := 3.0
@export var projectile_scene: PackedScene

var id := &""
