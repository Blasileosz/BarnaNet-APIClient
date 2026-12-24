import commonBarnaNet as bn
import random

def empty_command() -> bn.Command:
	"""Return a fresh empty command (all zeros)."""
	return bn.Command()

def random_command() -> bn.Command:
	randomBytes = bytearray(random.getrandbits(8) for _ in range(bn.B_COMMAND_STRUCT_SIZE))
	command = bn.Command(randomBytes)
	return command

print(random_command())
