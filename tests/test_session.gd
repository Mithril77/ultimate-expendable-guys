extends TestSuite

const SessionScript := preload("res://core/session.gd")


## Codes and addresses share one text box.
func test_codes_are_told_apart_from_addresses() -> void:
	for i in 50:
		check(SessionScript.is_code(SessionScript.make_code()), "made a code it doesn't accept")
	for address: String in ["", "127.0.0.1", "localhost", "1.1.1.1:5", "HOST1"]:
		check(not SessionScript.is_code(address), "%s is not a code" % address)
