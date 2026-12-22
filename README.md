# BarnaNet - API Client

## API definitions
- Each task (service) has its own class where it defines the command build and parse functions for its endpoints
- The library contains helper classes and functions to build and parse commands
	- The `Command` class represents a BarnaNet command structure
		- It has helper functions to get and set the header fields and to get and set the body bytes
		- It can convert itself to and from bytes

	- The `Connection` class is a TCP client

	- The `Service` class is a super-class for all services (tasks)
		- Each service should implement static methods to build and parse commands
		- The function naming convention is `Build_<OP>_<CommandName>` and `Parse_<OP>_<request OP>_<CommandName>` (Both GET and SET can have individual response and error parsers)
		- The `Build_` functions should return a `Command` object
			- These can throw error, as the explorer will catch them and display the error message
		- The `Parse_RES_` function should return a string representation of the response
		- The `Parse_ERR_` function should return a string representation of the error

## Explorer
- Additionally, it includes a simple TUI explorer to test the API endpoints
	- The explorer is built using the [Textual](https://textual.textualize.io/) library
	- See usage example in the [api/test/libraryExplorer.py](api/test/libraryExplorer.py) file
		- The app takes a list of classes as arguments, that inherit from the `Service` class. It will display the defined build commands in tabs to allow easy testing.
		- If the the build functions have python style docstrings, the explorer GUI will display them
		- It also takes an IP and a port to connect to the device. This way, the generated commands can be sent to the device and the responses are displayed in the GUI as well.

## Tests
- Every test for every project lives here
- Tests include manual tests using the explorer, and semi-automated tests
- Semi-automated tests mean that the test script will build and send commands to the device, but the result should be evaluated by hand using the console of the microcontroller
- [ ] Test vectors to check if the definitions are correct
- [ ] Automated tests to check if the device responds correctly to the commands
