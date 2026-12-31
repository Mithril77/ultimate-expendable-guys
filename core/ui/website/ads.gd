extends RefCounted
## The ads beside the main page of the laptop's website. A random one pops up each time the page is opened.
## `effect` is what a click does: ui.gd has a case for each.

const LIST: Array[Dictionary] = [
	{
		top = "CLICK HERE", bottom = "FOR FREE SKINS", small = "100% REAL!!", color = "orange", effect = &"blow_up",
		picture = preload("res://content/items/loot_chest/icon.png"),
	},
]
