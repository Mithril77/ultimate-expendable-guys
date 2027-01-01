class_name MatchRules
extends Resource
## Settings for a game mode. Edit content/modes/<id>/rules.tres, not this file.
## Every value here is a PLACEHOLDER until the design is settled.

@export var min_players := 2
@export var max_players := 8
## What a host can change on the laptop, if the mode lists it in its `settings`: what it is called there, and what there is to choose from.
const SETTINGS: Dictionary[StringName, Dictionary] = {
	first_to_score = {name = "Match is over after", choices = [0, 1], labels = ["Rounds", "Points"]},
	win_score = {name = "Points to win", choices = [5, 10, 15, 20, 25, 30, 40, 50]},
	rounds = {name = "Number of rounds", choices = [1, 2, 3, 5, 10, 15, 20]},
	builders = {name = "Builders", choices = [1, 2, 3, 4]},
	placement_rounds = {name = "Props each per round", choices = [1, 2, 3, 4]},
	fight_seconds = {name = "Seconds per round", choices = [60, 120, 180, 300, 600]},
	deal_seconds = {name = "Seconds between items", choices = [5, 10, 15, 20, 30]},
}

## The match ends after a round in which someone has this many points, or after `rounds`, unless that is 0.
@export var win_score := 25
@export var rounds := 0
## How many times everyone picks and places a prop before each fight.
@export var placement_rounds := 1
## Props on offer beyond one per player.
@export var spare_offers := 2
## For testing: everyone picks from a list of every prop, instead of a few dealt at random.
@export var pick_any := false
## Relative chance of each PropDef.Rarity, common first, when a match starts, halfway up the ramp and at its end.
@export var rarity_chances: Array[float] = [80.0, 17.8, 2.0, 0.2]
@export var mid_rarity_chances: Array[float] = [35.0, 44.0, 19.5, 1.5]
@export var late_rarity_chances: Array[float] = [15.0, 29.0, 51.0, 5.0]
## Rounds into a match until the late chances apply.
@export var rarity_ramp := 7
## Where there is a `deal_seconds`, this much fighting counts as a round for the ramp.
@export var rarity_step_seconds := 30.0
## How long the props tumble into the tray before anyone may pick.
@export var roll_seconds := 2.0
@export var pick_seconds := 15.0
@export var place_seconds := 45.0
@export var fight_seconds := 60.0 ## 0 is no limit.
## Seconds everyone is held on their starting spot when a fight begins, before they can move or act.
@export var countdown_seconds := 0.0
## If set, there is no picking and placing: every fight starts at once on an empty map, and this often everyone still
## alive gets a random item or a prop to place.
@export var deal_seconds := 0.0
## How many players build in Builder vs Runners. There is always at least one runner, however high this is.
@export var builders := 1
## `builders` players are chosen at random to build and defend the finish; everyone else runs as a team, picking a weapon or
## potion each round while the builder places as many props as there are runners. `win_score` is points needed per runner.
@export var builder_vs_runners := false
## Two teams try to throw a pig through the opposing basketball hoop. No props or weapons; first team to `win_score` wins.
@export var pig_basketball := false
## Two teams, on maps of their own. Everyone places props, then picks a weapon, then the teams fight until one is wiped out.
## Kills give a team `kill_points`, and being the last one standing `win_points`.
@export var team_deathmatch := false
## For Team Deathmatch: play until a team has `win_score`. Otherwise the most points after `rounds` wins.
@export var first_to_score := false
## A race on boards, on maps of its own: only building pieces and traps are dealt, everyone starts in a row on the board that the
## map gives them, and only the order in which they finish counts. The most points after `rounds` wins.
@export var race := false
## In a race, for coming first, second and so on. The last one is for everybody after that.
@export var place_points: Array[int] = [5, 3, 2, 1]
## And for whoever finishes with the most trick points. See TrickCombo.
@export var trick_points := 2
## From this round onward (0 = never), spawn a random weapon or potion at each map GearSpawn.
@export var gear_from_round := 0
## How many items a player can carry.
@export var slots := 2
@export var score_seconds := 8.0
## From the end of the fight until the scores come up, while the screen goes dark.
@export var fade_seconds := 2.0
## How long the final scores show before everyone is back in the lobby.
@export var over_seconds := 12.0
@export var max_health := 100
## Added to max_health for every round after the first.
@export var health_per_round := 0
## What builders have instead of max_health, in Builder vs Runners. 0 is the same as everyone.
@export var builder_max_health := 0
@export var win_points := 1
## A chest for everyone who wins a round, as often as they do, instead of one for winning the match.
@export var round_chests := false
## For modes with a finish: reaching it, being the first there, and each player you or your traps kill.
@export var finish_points := 5
@export var first_points := 1
## For a dead body that gets to the finish, instead of finish_points.
@export var post_mortem_points := 2
@export var kill_points := 1
## For finishing with a living pig in your arms, even if everyone makes it.
@export var pig_points := 2
@export var princess_points := 5 ## The same for the Princess, who can only be saved once.
@export var knockout_seconds := 2.5
## Fall tiers, lowest first: landing after a fall of this many metres or more may knock the player out, and hurts.
@export var fall_heights: Array[float] = [8.0, 16.0, 24.0]
@export var fall_knockout_chances: Array[float] = [0.25, 0.5, 1.0]
@export var fall_damages: Array[int] = [0, 10, 20]


func has_teams() -> bool:
	return pig_basketball or team_deathmatch


## The rarity chances `steps` rounds into a match.
func rarity_chances_at(steps: int) -> Array[float]:
	var along := clampf(float(steps) / maxi(rarity_ramp, 1), 0.0, 1.0) * 2.0
	var from := rarity_chances if along < 1.0 else mid_rarity_chances
	var to := mid_rarity_chances if along < 1.0 else late_rarity_chances
	var weight := along if along < 1.0 else along - 1.0
	var chances: Array[float] = []
	for i in from.size():
		chances.append(lerpf(from[i], to[i], weight))
	return chances


## The highest fall tier a fall of `distance` metres reaches, or -1 for a harmless one.
func fall_tier(distance: float) -> int:
	var tier := -1
	for i in fall_heights.size():
		if distance >= fall_heights[i] - 0.1:
			tier = i
	return tier
