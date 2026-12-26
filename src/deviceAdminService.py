from dataclasses import dataclass
from commonBarnaNet import Service, Command, CommandOP, DeserializeDWORD
from endpointInfo import explorable

class DeviceAdminService(Service):

	B_COMMAND_DEST_DEVICE_ADMIN = 4

	B_DEVICEADMIN_NAME_MAX_LENGTH = 16

	B_DEVICEADMIN_COMMAND_DEVICEINFO = 0 # Only get
	B_DEVICEADMIN_COMMAND_PROJECTINFO = 1 # Only get
	B_DEVICEADMIN_COMMAND_SETNAME = 2 # Only set

	@dataclass(frozen=True)
	class DeviceInfoDTO:
		deviceName: str
		currentTime: str
		freeHeap: int

		def __str__(self) -> str:
			return f"Device Name: {self.deviceName}\nCurrent Time: {self.currentTime}\nFree Heap: {self.freeHeap} bytes"

	@staticmethod
	def Parse_RES_GET_DeviceInfo(command: Command) -> DeviceInfoDTO:
		body = command.GetBodyBytes()
		offset = 0

		deviceName = body[offset : offset + 16].decode('utf-8')
		offset += 16

		currentTime = body[offset : offset + 32].decode('utf-8')
		offset += 32

		freeHeap = DeserializeDWORD(body[offset : offset + 4])
		offset += 4

		return DeviceAdminService.DeviceInfoDTO(deviceName, currentTime, freeHeap)

	@staticmethod
	@explorable("Device info", CommandOP.B_COMMAND_OP_GET, B_DEVICEADMIN_COMMAND_DEVICEINFO, Parse_RES_GET_DeviceInfo)
	def Build_GET_DeviceInfo() -> Command:
		"""
		Get device information.
		Includes device name, current time and free heap size.
		"""
		command = Command()

		command.SetDest(DeviceAdminService.B_COMMAND_DEST_DEVICE_ADMIN)
		command.SetHeader(CommandOP.B_COMMAND_OP_GET, DeviceAdminService.B_DEVICEADMIN_COMMAND_DEVICEINFO)
		return command

	@dataclass(frozen=True)
	class ProjectInfoDTO:
		idfVersion: str
		projectName: str
		version: str

		def __str__(self) -> str:
			return f"IDF Version: {self.idfVersion}\nProject Name: {self.projectName}\nVersion: {self.version}"

	@staticmethod
	def Parse_RES_GET_ProjectInfo(command: Command) -> ProjectInfoDTO:
		body = command.GetBodyBytes()
		offset = 0

		idfVersion = body[offset : offset + 32].decode('utf-8')
		offset += 32

		projectName = body[offset : offset + 32].decode('utf-8')
		offset += 32

		version = body[offset : offset + 32].decode('utf-8')
		offset += 32

		return DeviceAdminService.ProjectInfoDTO(idfVersion, projectName, version)
	
	@staticmethod
	@explorable("Project info", CommandOP.B_COMMAND_OP_GET, B_DEVICEADMIN_COMMAND_PROJECTINFO, Parse_RES_GET_ProjectInfo)
	def Build_GET_ProjectInfo() -> Command:
		"""
		Get project information.
		Includes IDF version, project name and version.
		"""
		command = Command()

		command.SetDest(DeviceAdminService.B_COMMAND_DEST_DEVICE_ADMIN)
		command.SetHeader(CommandOP.B_COMMAND_OP_GET, DeviceAdminService.B_DEVICEADMIN_COMMAND_PROJECTINFO)
		return command
	
	@staticmethod
	@explorable("Device name", CommandOP.B_COMMAND_OP_SET, B_DEVICEADMIN_COMMAND_SETNAME)
	def Build_SET_DeviceName(deviceName: str) -> Command:
		"""
		Set the device name.
		"""
		# Validate name length, ensure null-termination
		if len(deviceName) >= DeviceAdminService.B_DEVICEADMIN_NAME_MAX_LENGTH:
			raise ValueError(f"Device name cannot exceed {DeviceAdminService.B_DEVICEADMIN_NAME_MAX_LENGTH} bytes")

		command = Command()

		command.SetDest(DeviceAdminService.B_COMMAND_DEST_DEVICE_ADMIN)
		command.SetHeader(CommandOP.B_COMMAND_OP_SET, DeviceAdminService.B_DEVICEADMIN_COMMAND_SETNAME)
		nameBytes = deviceName.encode('utf-8')
		command.SetBodyBytes(0, bytearray(nameBytes))
		return command
