# Rules for every Dockerfile under infra/ (POL-0095). Hadolint refuses an untagged
# or `latest` base (DL3006, DL3007), so no rule here repeats that.
package dockerfile

import rego.v1

deny contains msg if {
	some instruction in input[_]
	instruction.Cmd == "add"
	some source in array.slice(instruction.Value, 0, count(instruction.Value) - 1)
	regex.match(`^https?://`, source)
	not checksum_flag(instruction)
	msg := sprintf("ADD %s has no --checksum", [source])
}

checksum_flag(instruction) if {
	some flag in instruction.Flags
	startswith(flag, "--checksum=")
}
