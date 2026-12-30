package dockerfile

import rego.v1

df(instructions) := [instructions]

test_remote_add_needs_checksum if {
	deny["ADD https://example.org/a.jar has no --checksum"] with input as df([{"Cmd": "add", "Flags": [], "Value": ["https://example.org/a.jar", "/opt/"]}])
	count(deny) == 0 with input as df([{"Cmd": "add", "Flags": ["--checksum=sha256:00"], "Value": ["https://example.org/a.jar", "/opt/"]}])
}
