from dataclasses import dataclass
import enum
import asyncio

def SerializeDWORD(n: int, signed: bool = False) -> list[int]:
	return [int(i) for i in n.to_bytes(4, byteorder='big', signed=signed)]

def SerializeWORD(n: int, signed: bool = False) -> list[int]:
	return [int(i) for i in n.to_bytes(2, byteorder='big', signed=signed)]

def DeserializeDWORD(b: bytearray, signed: bool = False) -> int:
	return int.from_bytes(b, byteorder='big', signed=signed)

def DeserializeWORD(b: bytearray, signed: bool = False) -> int:
	return int.from_bytes(b, byteorder='big', signed=signed)

B_COMMAND_OP_MASK = 0b11000000
B_COMMAND_ID_MASK = 0b00111111

class CommandOP(enum.IntFlag):
	B_COMMAND_OP_SET = 0b00000000
	B_COMMAND_OP_GET = 0b01000000
	B_COMMAND_OP_RES = 0b10000000
	B_COMMAND_OP_ERR = 0b11000000

def GetCommandOPName(op: CommandOP) -> str:
	if op == CommandOP.B_COMMAND_OP_SET:
		return "SET"
	elif op == CommandOP.B_COMMAND_OP_GET:
		return "GET"
	elif op == CommandOP.B_COMMAND_OP_RES:
		return "RES"
	elif op == CommandOP.B_COMMAND_OP_ERR:
		return "ERR"
	else:
		raise ValueError()

B_PLACEHOLDER_FROM = 0 # No need to send the from field in the tcp message
B_PLACEHOLDER_TID = 0 # No need to send the transmission ID field in the tcp message

B_COMMAND_STRUCT_SIZE = 128

class Command:
	_data: bytearray

	def __init__(self, data: bytearray = bytearray(B_COMMAND_STRUCT_SIZE)):
		if len(data) == B_COMMAND_STRUCT_SIZE:
			self._data = bytearray(data)
		elif 0 < len(data) < B_COMMAND_STRUCT_SIZE:
			self._data = bytearray(B_COMMAND_STRUCT_SIZE)
			self._data[0:len(data)] = data
		else:
			raise ValueError("Data doesn't match the command size")

	def SetFrom(self, from_: int):
		self._data[0] = from_

	def GetFrom(self) -> int:
		return self._data[0]

	def SetDest(self, dest: int):
		self._data[1] = dest

	def GetDest(self) -> int:
		return self._data[1]

	def SetHeader(self, op: CommandOP, id: int):
		if (op & B_COMMAND_OP_MASK) != op and (id & B_COMMAND_ID_MASK) != id:
			raise ValueError("Invalid header values")
		self._data[2] = op | id

	def GetHeaderOP(self) -> int:
		return self._data[2] & B_COMMAND_OP_MASK
	
	def GetHeaderID(self) -> int:
		return self._data[2] & B_COMMAND_ID_MASK
	
	def SetTID(self, tid: int):
		self._data[3] = tid

	def GetTID(self) -> int:
		return self._data[3]

	def SetBodyByte(self, offset: int, value: int):
		#if not (0 <= value <= 255):
			#raise ValueError("Byte value must be between 0 and 255")
		
		self._data[4 + offset] = value

	def SetBodyWord(self, offset: int, value: int):
		#if not (0 <= value <= 65535):
			#raise ValueError("Word value must be between 0 and 65535")
		
		self._data[4 + offset : 4 + offset + 2] = SerializeWORD(value)

	def SetBodyDword(self, offset: int, value: int):
		#if not (-2147483648 <= value <= 2147483647):
			#raise ValueError("Dword value must be between -2147483648 and 2147483647")

		self._data[4 + offset : 4 + offset + 4] = SerializeDWORD(value)

	# Cannot use Command as type inference because it does not exist yet
	def CopyBodyCommand(self, offset: int, command: "Command"):
		start = 4 + offset
		length = B_COMMAND_STRUCT_SIZE - start
		self._data[start:B_COMMAND_STRUCT_SIZE] = command.to_bytes()[:length] # May silently resize _data

	def SetBodyBytes(self, offset: int, data: bytearray):
		if len(data) + offset > B_COMMAND_STRUCT_SIZE - 4:
			raise ValueError("Data exceeds command body size")
		
		self._data[4 + offset : 4 + offset + len(data)] = data

	def GetBodyBytes(self) -> bytearray:
		return self._data[4:]

	def to_bytes(self) -> bytes:
		return bytes(self._data)
	
	# Represent as hex string
	def __repr__(self) -> str:
		return str(self._data.hex().upper())


class Connection:
	ip: str
	port: int
	timeout: float

	# asyncio handles TCP connections as byte streams, thus it gives these to interact with it
	_reader: asyncio.StreamReader | None = None
	_writer: asyncio.StreamWriter | None = None
	_lock: asyncio.Lock

	def __init__(self, ip: str, port: int, timeout: float = 10):
		self.ip = ip
		self.port = port
		self.timeout = timeout
		self._reader: asyncio.StreamReader | None = None
		self._writer: asyncio.StreamWriter | None = None
		self._lock = asyncio.Lock()

	async def Connect(self) -> None:
		await self.Disconnect()

		# Use asyncio.wait_for to set a timeout
		self._reader, self._writer = await asyncio.wait_for(
			asyncio.open_connection(self.ip, self.port), self.timeout
			)

	async def Disconnect(self) -> None:
		if self._writer is not None:
			self._writer.close()
			await self._writer.wait_closed()
		self._writer = None
		self._reader = None

	def IsAlive(self) -> bool:
		return (
			self._writer is not None
			and self._reader is not None
			and not self._writer.is_closing()
			and not self._reader.at_eof()
			)

	async def SendCommand(self, command: Command) -> None:
		if not self.IsAlive():
			raise ConnectionError("Not connected")
		
		assert self._writer is not None # Shuts up Pylance
		self._writer.write(command.to_bytes()) # write(n) submits the data to the transport layer and returns immediately
		await asyncio.wait_for(self._writer.drain(), self.timeout) # dain() is needed to make sure the data is sent

	async def ReceiveResponse(self) -> bytearray:
		if not self.IsAlive():
			raise ConnectionError("Not connected")

		assert self._reader is not None # Shuts up Pylance
		# Regular recv(n) doesn't stich together frames
		response = await asyncio.wait_for(self._reader.readexactly(B_COMMAND_STRUCT_SIZE), self.timeout)
		return bytearray(response)

	async def SendAndReceive(self, command: Command) -> bytearray:
		if not self.IsAlive():
			raise ConnectionError("Not connected")

		# Only allow one transaction at a time, otherwise the responses may get mixed up
		await self._lock.acquire()
		
		try:
			await self.SendCommand(command)
			response = await self.ReceiveResponse()
		except (TimeoutError, asyncio.IncompleteReadError) as e:
			raise ConnectionError(f"Transaction failed: {str(e)}")
		finally:
			self._lock.release()

		return bytearray(response)


# Abstract class
class Service:

	# Fallback parsers
	@staticmethod
	def Parse_RES(command: Command) -> str:
		body = command.GetBodyBytes()
		statusText = body.decode('utf-8', errors='ignore').strip('\x00')
		return statusText

	@staticmethod
	def Parse_ERR(command: Command) -> str:
		body = command.GetBodyBytes()
		statusText = body.decode('utf-8', errors='ignore').strip('\x00')
		return statusText

@dataclass()
class Color:
	red: int
	green: int
	blue: int

	def __str__(self) -> str:
		return f"({self.red}, {self.green}, {self.blue})"
