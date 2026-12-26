# BarnaNet - API Client

## API definitions
- Each task (service) has its own class where it defines the command build and parse functions for its endpoints
- The library contains helper classes and functions to do this
	- The `Command` class represents a BarnaNet command structure
		- It has helper functions to get and set the header fields and to get and set the body bytes
		- It can convert itself to and from bytes

	- The `Connection` class is an async TCP client

	- The `Service` class is a super-class for all services
		- Each service should implement static methods to build and parse commands
		- The function naming convention is `Build_<OP>_<CommandName>` and `Parse_<OP>_<request OP>_<CommandName>` (Both GET and SET can have individual response and error parsers)
		- A `Build_` function should build and return a `Command` object using the provided parameters
		- The `Parse_RES_` and `Parse_ERR_` functions, given a command as parameter, should return a type that represents the response or error data structure as string
			- The explorer calls `str(parsed)` on the returned object to display the response in the TUI

## Explorer
- A simple TUI explorer to test the API endpoints
- It is built using the [Textual](https://textual.textualize.io/) library
- See usage example in the [api/test/libraryExplorer.py](api/test/libraryExplorer.py) file
	- The app takes a list of classes as arguments, that inherit from the `Service` class. It will display the defined build commands in tabs to allow easy testing.
	- It also takes an IP and a port to connect to the device. This way, the generated commands can be sent to the device and the responses will be displayed.
- Endpoint discovery
	- The explorer searches the provided classes for functions decorated with `@explorable`
	- The function's parameters should be annotated with types, so the explorer can generate input fields for them
	- This also captures the function's class hierarchy that will be displayed in the explorer
	- If the build function has python style docstrings, the explorer TUI will display them
	- The builder may throw an error, as the explorer will catch them and display the message
	- The last two optional parameters allow to specify custom parsers for response and error commands. If not provided, the explorer will use the default parsers defined in the service class.

## Tests
- Every test for every project lives here
- Tests include manual tests using the explorer, and semi-automated tests
- Semi-automated tests mean that the test script will build and send commands to the device, but the result should be evaluated by hand using the console of the microcontroller
- [ ] Test vectors to check if the definitions are correct
- [ ] Automated tests to check if the device responds correctly to the commands
