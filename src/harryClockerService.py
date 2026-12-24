import enum
from commonBarnaNet import Service, Command, CommandOP, DeserializeDWORD
from endpointInfo import explorable

class HarryClockerService(Service):

	B_COMMAND_DEST_HARRY_CLOCKER = 12

	B_CLOCKER_COMMAND_STATE = 0 # Only get
	B_CLOCKER_COMMAND_COLOR = 1 # Only set
	B_CLOCKER_COMMAND_BRIGHTNESS = 2 # Only set
	B_CLOCKER_COMMAND_FUNCTION = 3 # Only set

	class Functions(enum.IntEnum):
		B_CLOCKER_FUNCTION_OFF = 0
		B_CLOCKER_FUNCTION_CHASE = 1
		B_CLOCKER_FUNCTION_CLOCK_SHAPE = 2
		B_CLOCKER_FUNCTION_CLOCK_DIGIT = 3

	@staticmethod
	def Parse_RES_GET_State(command: Command) -> str:
		body = command.GetBodyBytes()

		state  = f"Function ID: {body[0]} ({HarryClockerService.Functions(body[0]).name})\n"
		state += f"Function Speed: {DeserializeDWORD(body[1:5])} ms\n"
		state += f"Brightness: {body[5]}\n"
		state += f"Primary Color: ({body[6]}, {body[7]}, {body[8]})\n"
		state += f"Secondary Color: ({body[9]}, {body[10]}, {body[11]})\n"
		state += f"Tetriary Color: ({body[12]}, {body[13]}, {body[14]})\n"
		state += f"Quaternary Color: ({body[15]}, {body[16]}, {body[17]})\n"
		state += f"Quinary Color: ({body[18]}, {body[19]}, {body[20]})"
		return state

	@staticmethod
	@explorable("State", CommandOP.B_COMMAND_OP_GET, B_CLOCKER_COMMAND_STATE, Parse_RES_GET_State)
	def Build_GET_State() -> Command:
		"""
		Get the LED controller state function ID, function speed, brightness, and the color palette
		"""
		cmd = Command()
		cmd.SetDest(HarryClockerService.B_COMMAND_DEST_HARRY_CLOCKER)
		cmd.SetHeader(CommandOP.B_COMMAND_OP_GET, HarryClockerService.B_CLOCKER_COMMAND_STATE)
		return cmd

	@staticmethod
	@explorable("Color", CommandOP.B_COMMAND_OP_SET, B_CLOCKER_COMMAND_COLOR)
	def Build_SET_Color(
		primaryRed: int, primaryGreen: int, primaryBlue: int,
		secondaryRed: int, secondaryGreen: int, secondaryBlue: int,
		tetriaryRed: int, tetriaryGreen: int, tetriaryBlue: int,
		quaternaryRed: int, quaternaryGreen: int, quaternaryBlue: int,
		quinaryRed: int, quinaryGreen: int, quinaryBlue: int
		) -> Command:
		"""
		Set the display's color palette
		"""
		cmd = Command()
		cmd.SetDest(HarryClockerService.B_COMMAND_DEST_HARRY_CLOCKER)
		cmd.SetHeader(CommandOP.B_COMMAND_OP_SET, HarryClockerService.B_CLOCKER_COMMAND_COLOR)
		cmd.SetBodyByte(0, primaryRed)
		cmd.SetBodyByte(1, primaryGreen)
		cmd.SetBodyByte(2, primaryBlue)
		cmd.SetBodyByte(3, secondaryRed)
		cmd.SetBodyByte(4, secondaryGreen)
		cmd.SetBodyByte(5, secondaryBlue)
		cmd.SetBodyByte(6, tetriaryRed)
		cmd.SetBodyByte(7, tetriaryGreen)
		cmd.SetBodyByte(8, tetriaryBlue)
		cmd.SetBodyByte(9, quaternaryRed)
		cmd.SetBodyByte(10, quaternaryGreen)
		cmd.SetBodyByte(11, quaternaryBlue)
		cmd.SetBodyByte(12, quinaryRed)
		cmd.SetBodyByte(13, quinaryGreen)
		cmd.SetBodyByte(14, quinaryBlue)
		return cmd
	
	@staticmethod
	@explorable("Brightness", CommandOP.B_COMMAND_OP_SET, B_CLOCKER_COMMAND_BRIGHTNESS)
	def Build_SET_Brightness(brightness: int) -> Command:
		"""
		Set the display's brightness
		"""
		cmd = Command()
		cmd.SetDest(HarryClockerService.B_COMMAND_DEST_HARRY_CLOCKER)
		cmd.SetHeader(CommandOP.B_COMMAND_OP_SET, HarryClockerService.B_CLOCKER_COMMAND_BRIGHTNESS)
		cmd.SetBodyByte(0, brightness)
		return cmd

	@staticmethod
	@explorable("Function", CommandOP.B_COMMAND_OP_SET, B_CLOCKER_COMMAND_FUNCTION)
	def Build_SET_Function(functionID: int, speed: int) -> Command:
		"""
		Set the function and it's speed
			- functionID:
				- Off: 0 (turns off the display)
				- Chase: 1
				- Clock Shape: 2
				- Clock Digit: 3
			- speed: 32bit value in milliseconds
		"""
		if functionID not in [func.value for func in HarryClockerService.Functions]:
			raise ValueError("Invalid function ID")

		cmd = Command()
		cmd.SetDest(HarryClockerService.B_COMMAND_DEST_HARRY_CLOCKER)
		cmd.SetHeader(CommandOP.B_COMMAND_OP_SET, HarryClockerService.B_CLOCKER_COMMAND_FUNCTION)
		cmd.SetBodyByte(0, functionID)
		cmd.SetBodyDword(1, speed)
		return cmd
