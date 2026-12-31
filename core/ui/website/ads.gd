extends RefCounted
## The ads beside the main page of the laptop's website. A random one pops up each time the page is opened.
## `effect` is what a click does: ui.gd has a case for each. An ad with `newest_mode` instead
## shows the picture and name of the newest mode, and leads to its page.

const LIST: Array[Dictionary] = [
	{
		top = "CLICK HERE", bottom = "FOR FREE SKINS", small = "100% REAL!!", color = "orange", effect = &"blow_up",
		picture = preload("res://content/items/loot_chest/icon.png"),
	},
	{top = "TRY THE NEW GAME MODE!", small = "CLICK HERE!!", color = "purple", newest_mode = true},
]
