from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, TabbedContent, TabPane, Collapsible, Rule, Input, TextArea, Static, Label, Button, Switch
from textual.containers import Horizontal
from typing import Any
import asyncio
import pyperclip
import commonBarnaNet as bn
import endpointInfo as ei

import socket

# Textual docs: https://textual.textualize.io/

# TODO: Try Textual workers (https://textual.textualize.io/guide/workers/)
#	- https://textual.textualize.io/guide/workers/
#	- Either need to make Connect() and SendAndReceive() async, that would make these functions a hassle to use elsewhere
#	- Or create a thread worker, that cannot update the UI directly
# TODO: Create a template class for services and instantiate them in the main compose

class APIExplorer(App[None]):

	BINDINGS = [
		("q", "quit_app", "Quit App"),
		("c", "connect_to_device", "Connect to Device"),
	]

	endpoints: dict[int, ei.EndpointInfo] = {}
	connection: bn.Connection | None = None

	@staticmethod
	def ElementID(endpointID: int, *idParts: str) -> str:
		# IDs cannot have colons
		# IDs must not start with a number
		return f"I{endpointID}_{'_'.join(idParts)}"

	# The query_one function expects ids in js format
	@staticmethod
	def QElementID(endpointID: int, *idParts: str) -> str:
		return f"#{APIExplorer.ElementID(endpointID, *idParts)}"

	# Build a dictionary from the endpoints of the provided services
	# Use the unique id created by the explorable decorator as the key
	def BuildEndpointsDict(self, services: list[type[bn.Service]]) -> dict[int, ei.EndpointInfo]:
		outDict: dict[int, ei.EndpointInfo] = {}

		for service in services:
			endpointInfos = ei.GetServiceEndpoints(service)

			for e in endpointInfos:
				outDict[e.uniqueID] = e

		return outDict

	# Handle the result of self.connection.Connect
	def ConnectionCallback(self, future: asyncio.Future[socket.socket]):
		try:
			_ = future.result()
			self.notify("Connected", title="Connection")
		except Exception as e:
			self.notify(f"Failed to connect: {e}", severity="error", title="Connection")

	# Run the tcp connection in a background thread to avoid blocking the event loop
	def ConnectToDevice(self):
		if self.connection is None:
			raise ConnectionAbortedError()

		connectionTask = asyncio.create_task(asyncio.to_thread(self.connection.Connect))
		connectionTask.add_done_callback(self.ConnectionCallback)

		self.notify(f"Connecting to {self.connection.ip}:{self.connection.port}...", title="Connection")

	def __init__(self, BNservices: list[type], ip: str, port: int, **kwargs: Any):
		# Defer connection until the app is mounted (so it runs in the app's event loop)
		self.connection = bn.Connection(ip, port)
		self.endpoints = self.BuildEndpointsDict(BNservices)
		
		super().__init__(**kwargs)  # Pass every other arg to parent

	def __del__(self):
		pass

	# Textual starting point
	def on_mount(self):
		self.ConnectToDevice()

	# The Textual function that defines the layout of the TUI
	def compose(self) -> ComposeResult:
		yield Header()
		yield Footer()

		with TabbedContent():
	
			# Create a tab for each endpoint
			for e in self.endpoints.values():

				# Make it shorter
				eID = e.uniqueID

				# Use double colons to separate the action and the endpoint ID (used in the press handler)
				uniqueSendName = f"SEND::{eID}"
				uniqueCopyName = f"COPY::{eID}"
				uniqueShowName = f"SHOW::{eID}"

				with TabPane(f"{e.serviceName}:{bn.GetCommandOPName(e.op)} {e.title}", id=self.ElementID(eID, "tab")):

					yield Static(f"{bn.GetCommandOPName(e.op)} {e.title}", id=self.ElementID(eID, "endpointName"))
					yield Static(f"{e.docstring}\n", id=self.ElementID(eID, "docstring"))

					# Create inputs for each parameter
					for p in e.parameters:

						uniqueInputID = self.ElementID(eID, "param", p.name)

						if p.typ == int:
							yield Input(placeholder=f"Integer: {p.name}", type="integer", id=uniqueInputID)
						elif p.typ == str:
							yield Input(placeholder=f"String: {p.name}", type="text", id=uniqueInputID)
						elif p.typ == bool:
							yield Label(f"Boolean: {p.name}")
							yield Switch(id=uniqueInputID)
						elif p.typ == bn.Command:
							yield TextArea(placeholder=f"Command hex string: {p.name}", id=uniqueInputID)
						else:
							yield Static(f"Unsupported parameter type: {p.name} for {p.name}", id=uniqueInputID)

					with Horizontal():
						yield Button("Send", name=uniqueSendName, flat=True, variant="primary")
						yield Button("Copy Command", name=uniqueCopyName, flat=True)
						yield Button("Show Command", name=uniqueShowName, flat=True)

					with Collapsible(title="Raw command", id=self.ElementID(eID, "commandCollapsible")):
						yield Static("Command will be shown here", id=self.ElementID(eID, "commandBytes"))

					with Collapsible(title="Response", id=self.ElementID(eID, "responseCollapsible")):
						yield Static("Response will be shown here", id=self.ElementID(eID, "responseBytes"))
						yield Rule()
						yield Static("", id=self.ElementID(eID, "responseText"))

	# Call the appropriate command builder function with the gathered parameters
	# Returns the built Command object or fails on error
	def CallCommandBuilder(self, endpointID: int) -> bn.Command:

		# Raises error if the key is not present, that is what we want
		endpointInfo = self.endpoints[endpointID]
		callParameters = {}

		# Gather parameters from inputs
		for paramInfo in endpointInfo.parameters:
			qinputID = self.QElementID(endpointInfo.uniqueID, "param", paramInfo.name)
			argValue = None
			
			if paramInfo.typ == int:
				inputElement = self.query_one(qinputID, Input)
				argValue = int(inputElement.value if inputElement.value != "" else 0)
			elif paramInfo.typ == str:
				inputElement = self.query_one(qinputID, Input)
				argValue = str(inputElement.value)
			elif paramInfo.typ == bool:
				inputElement = self.query_one(qinputID, Switch)
				argValue = bool(inputElement.value)
			elif paramInfo.typ == bn.Command:
				try:
					textAreaElement = self.query_one(qinputID, TextArea)
					commandBytes = bytearray.fromhex(textAreaElement.text)
					argValue = bn.Command(commandBytes)
				except Exception as e:
					raise SyntaxError(f"Failed to parse Command {paramInfo.name}: {e}")
			else:
				raise TypeError(f"Unsupported parameter type: {paramInfo.typ} for {paramInfo.name}")

			callParameters[paramInfo.name] = argValue

		# Call the builder function with the gathered parameters
		try:
			command = endpointInfo.builder(**callParameters)
		except Exception as e:
			raise TypeError(f"Command builder failed with error: {e}")
		
		return command
	
	# Handle the result of the command transaction
	def TransactionCallback(self, future: asyncio.Future[tuple[bytearray, int]]):
		try:
			(responseBytes, endpointID) = future.result()
		except Exception as e:
			self.notify(f"Transaction failed: {e}", severity="error", title="Transaction")
			return

		responseCommand = bn.Command(responseBytes)

		collapsibleElement = self.query_one(self.QElementID(endpointID, "responseCollapsible"), Collapsible) 
		responseBytesStatic = self.query_one(self.QElementID(endpointID, "responseBytes"), Static)
		responseTextStatic = self.query_one(self.QElementID(endpointID, "responseText"), Static)

		collapsibleElement.collapsed = False
		responseBytesStatic.update(repr(responseCommand))

		# Validate response OP
		if responseCommand.GetHeaderOP() != bn.CommandOP.B_COMMAND_OP_RES and responseCommand.GetHeaderOP() != bn.CommandOP.B_COMMAND_OP_ERR:
			self.notify("Invalid response received", severity="error", title="Transaction")
			return
		
		# Call the appropriate parsing function
		endpointInfo = self.endpoints[endpointID]
		if responseCommand.GetHeaderOP() == bn.CommandOP.B_COMMAND_OP_RES:
			parsedResponse = endpointInfo.parser_res(responseCommand)
			responseTextStatic.update(f"Response:\n{str(parsedResponse)}")
		
		elif responseCommand.GetHeaderOP() == bn.CommandOP.B_COMMAND_OP_ERR:
			parsedError = endpointInfo.parser_err(responseCommand)
			responseTextStatic.update(f"Error:\n{str(parsedError)}")

	# Separate thread function, because the callback needs the endpointID for updating the UI
	def CommandTransactionThread(self, command: bn.Command, endpointID: int):
		if self.connection is None:
			raise ConnectionAbortedError()

		responseBytes = self.connection.SendAndReceive(command)
		return responseBytes, endpointID

	# Textual button press handler, called when any button is pressed
	# Only handles the three action buttons and nothing else, if we create more buttons, we need to rethink this
	def on_button_pressed(self, event: Button.Pressed):

		if event.button.name is None:
			return

		# Format: buttonAction::ID
		buttonNameParts = event.button.name.split("::")
		action = buttonNameParts[0]
		endpointID = int(buttonNameParts[1])

		command: bn.Command
		try:
			command = self.CallCommandBuilder(endpointID)
		except Exception as e:
			self.notify(str(e), severity="error", title="Parameter parsing")
			return

		if action == "SEND":
			# Send the command in a background thread to avoid blocking the event loop
			transactionTask = asyncio.create_task(asyncio.to_thread(self.CommandTransactionThread, command, endpointID))
			transactionTask.add_done_callback(self.TransactionCallback)

		elif action == "COPY":
			# https://pyperclip.readthedocs.io/en/latest/index.html#not-implemented-error
			try:
				pyperclip.copy(repr(command))
			except Exception as e:
				self.notify(str(e), severity="error", title="Copy")

		elif action == "SHOW":
			self.query_one(self.QElementID(endpointID, "commandCollapsible"), Collapsible).collapsed = False
			self.query_one(self.QElementID(endpointID, "commandBytes"), Static).update(repr(command))

	# Exit when q is pressed (see BINDINGS)
	def action_quit_app(self):
		self.exit()

	# Connect to device when c is pressed (see BINDINGS)
	def action_connect_to_device(self):
		self.ConnectToDevice()
