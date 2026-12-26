import enum
from dataclasses import dataclass
from commonBarnaNet import Service, Command, CommandOP, DeserializeDWORD
from endpointInfo import explorable

class AlarmService(Service):

	B_COMMAND_DEST_ALARM = 2

	B_ALARM_COMMAND_INSERT = 1 # Only set
	B_ALARM_COMMAND_REMOVE = 2 # Only set
	B_ALARM_COMMAND_LIST = 3 # Only get
	B_ALARM_COMMAND_INSPECT = 4 # Only get

	class Weekdays(enum.IntFlag):
		B_MONDAY = 0b00000010
		B_TUESDAY = 0b00000100
		B_WEDNESDAY = 0b00001000
		B_THURSDAY = 0b00010000
		B_FRIDAY = 0b00100000
		B_SATURDAY = 0b01000000
		B_SUNDAY = 0b00000001
		B_WEEKDAYS = 0b00111110
		B_WEEKENDS = 0b01000001
		B_EVERYDAY = 0b01111111

	B_ALARM_TRIGGER_SUNRISE = 0xFFFFFFFF
	B_ALARM_TRIGGER_SUNSET = 0xFFFFFFFF - 1

	@staticmethod
	@explorable("Insert", CommandOP.B_COMMAND_OP_SET, B_ALARM_COMMAND_INSERT)
	def Build_SET_Insert(hour: int, minute: int, second: int, days: int, insertCommand: Command) -> Command:
		"""
		Insert a new alarm.
		The days argument is a bitmask of the days the alarm should trigger on.
			- Where sunday is 00000001, monday is 00000010 and saturday is 01000000.
		Trigger at sunrise or sunset.
			- To trigger at sunrise, set hours: 1193046, minutes: 28, seconds: 15
			- To trigger at sunset, set hours: 1193046, minutes: 28, seconds: 14
		For the trigger command paste the hex format from another tab
		"""
		# if not (0 <= hour <= 23) or not (0 <= minute <= 59) or not (0 <= second <= 59):
		# 	raise ValueError("Invalid time specified")
		
		if not 0 <= days <= 0b01111111:
			raise ValueError("Days bitmask must be between 0 and 127")

		command = Command()

		timepart = AlarmService.GetTimepart(hour, minute, second)
		
		command.SetDest(AlarmService.B_COMMAND_DEST_ALARM)
		command.SetHeader(CommandOP.B_COMMAND_OP_SET, AlarmService.B_ALARM_COMMAND_INSERT)
		command.SetBodyDword(0, timepart)
		command.SetBodyByte(4, days)
		command.CopyBodyCommand(5, insertCommand)

		return command
	
	@staticmethod
	@explorable("Remove", CommandOP.B_COMMAND_OP_SET, B_ALARM_COMMAND_REMOVE)
	def Build_SET_Remove(index: int) -> Command:
		"""
		Remove an existing alarm by index.
		"""
		if not (0 <= index <= 255):
			raise ValueError("Index must be between 0 and 255")

		cmd = Command()
		cmd.SetDest(AlarmService.B_COMMAND_DEST_ALARM)
		cmd.SetHeader(CommandOP.B_COMMAND_OP_SET, AlarmService.B_ALARM_COMMAND_REMOVE)
		cmd.SetBodyByte(0, index)
		return cmd

	@dataclass(frozen=True)
	class AlarmTriggerDTO:
		timepart: int
		days: int

		def __str__(self) -> str:
			parsedTimepart = ""
			if self.timepart == AlarmService.B_ALARM_TRIGGER_SUNRISE:
				parsedTimepart = "Sunrise"
			elif self.timepart == AlarmService.B_ALARM_TRIGGER_SUNSET:
				parsedTimepart = "Sunset"
			else:
				parsedTimepart = AlarmService.FormatTimepart(self.timepart)

			return f"Alarm triggers at: {parsedTimepart} on {AlarmService.ParseDays(self.days)}"

	@dataclass(frozen=True)
	class AlarmTriggerListDTO:
		alarmList: list["AlarmService.AlarmTriggerDTO"]

		def __str__(self) -> str:
			if len(self.alarmList) == 0:
				return "No alarms set."

			out = ""
			for i, alarm in enumerate(self.alarmList):
				out += f"#{i} {str(alarm)}\n"
			return out

	@staticmethod
	def Parse_RES_GET_List(command: Command) -> AlarmTriggerListDTO:
		body = command.GetBodyBytes()
		count = body[0]

		alarmList: list[AlarmService.AlarmTriggerDTO] = []
		for i in range(count):
			offset = 1 + i * 5
			timepart = DeserializeDWORD(body[offset : offset + 4])
			days = body[offset + 4]

			alarmList.append(AlarmService.AlarmTriggerDTO(timepart, days))

		return AlarmService.AlarmTriggerListDTO(alarmList)

	@staticmethod
	@explorable("List", CommandOP.B_COMMAND_OP_GET, B_ALARM_COMMAND_LIST, Parse_RES_GET_List)
	def Build_GET_List() -> Command:
		"""
		Returns a list of alarms with their index, timepart, and days.
		Doesn't include the alarm's trigger command. For that please use the Inspect command.
		"""
		cmd = Command()
		cmd.SetDest(AlarmService.B_COMMAND_DEST_ALARM)
		cmd.SetHeader(CommandOP.B_COMMAND_OP_GET, AlarmService.B_ALARM_COMMAND_LIST)
		return cmd

	@dataclass(frozen=True)
	class AlarmTriggerCommandDTO:
		triggerCommand: Command

		def __str__(self) -> str:
			return f"Trigger Command:\nDEST: {self.triggerCommand.GetDest()}\nOP: {self.triggerCommand.GetHeaderOP()}\nID: {self.triggerCommand.GetHeaderID()}\nBody: {self.triggerCommand.GetBodyBytes().hex().upper()}"

	@staticmethod
	def Parse_RES_GET_Inspect(command: Command) -> AlarmTriggerCommandDTO:
		body = command.GetBodyBytes() # The entire body is the trigger command
		triggerCommand = Command(body)
		return AlarmService.AlarmTriggerCommandDTO(triggerCommand)
	
	@staticmethod
	@explorable("Inspect", CommandOP.B_COMMAND_OP_GET, B_ALARM_COMMAND_INSPECT, Parse_RES_GET_Inspect)
	def Build_GET_Inspect(index: int) -> Command:
		"""
		Get the trigger command of an alarm by index.
		"""
		if not (0 <= index <= 255):
			raise ValueError("Index must be between 0 and 255")

		cmd = Command()
		cmd.SetDest(AlarmService.B_COMMAND_DEST_ALARM)
		cmd.SetHeader(CommandOP.B_COMMAND_OP_GET, AlarmService.B_ALARM_COMMAND_INSPECT)
		cmd.SetBodyByte(0, index)
		return cmd
	
	# Helpers

	@staticmethod
	def GetLocalTimepart():
		from datetime import datetime
		#from zoneinfo import ZoneInfo
		#tz = ZoneInfo("Europe/Budapest")

		# Should work inside docker as well, I set the timezone in the Dockerfile
		now = datetime.now()
		return now.hour * 3600 + now.minute * 60 + now.second

	@staticmethod
	def GetTimepart(hours: int, minutes: int, seconds: int):
		return hours * 3600 + minutes * 60 + seconds

	@staticmethod
	def ParseTimepart(timepart: int) -> tuple[int, int, int]:
		hours = timepart // 3600
		minutes = (timepart % 3600) // 60
		seconds = timepart % 60
		return hours, minutes, seconds
	
	@staticmethod
	def FormatTimepart(timepart: int) -> str:
		hours, minutes, seconds = AlarmService.ParseTimepart(timepart)
		return f"{hours:02}:{minutes:02}:{seconds:02}"

	@staticmethod
	def ParseDays(days: int) -> str:
		dayNames = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
		activeDays: list[str] = []
		for i in range(7):
			if days & (1 << i):
				activeDays.append(dayNames[i])
		return ", ".join(activeDays)
