from dataclasses import dataclass
from typing import Callable, Any
import inspect
import commonBarnaNet as bn

# @dataclass(frozen=True) generates __init__ and __repr__ automatically and makes it immutable
@dataclass(frozen=True)
class ParameterInfo:
	name: str
	typ: type

# This type will be attached to the decorated function
@dataclass(frozen=True)
class EndpointInfo:
	uniqueID: int
	serviceName: str
	title: str
	docstring: str
	op: bn.CommandOP
	commandID: int
	parameters: list[ParameterInfo]
	builder: Callable[..., bn.Command]
	parser_res: Callable[[bn.Command], Any]
	parser_err: Callable[[bn.Command], Any]

# EXPERIMENTAL, not used in the system
# https://docs.python.org/3/library/typing.html#typing.Annotated
# from typing import Annotated
# Usage: Annotated[int, ParamInfo("help", 1, 2)]
@dataclass(frozen=True)
class ParamInfo:
	help: str = ""
	min: int | None = None
	max: int | None = None

# Custom decorator
# In python decorators just run the function with the decorated function as the parameter: wrapper(Build_SET_DeviceName)
# To get parametered decorators, we need a function that returns the wrapper function: endpoint(1, 0x10, parse_res=parse_status)(Build_SET_DeviceName)
# 	The inner function gets the parameters of the outer function
# Using the fact that functions are just objects, we can attach more data to it, like an EndpointInfo object
def explorable(
		title: str,
		op: bn.CommandOP,
		commandID: int,
		parser_res: Callable[[bn.Command], Any] = bn.Service.Parse_RES,
		parser_err: Callable[[bn.Command], Any] = bn.Service.Parse_ERR
	):
	
	def wrapper(fn: Callable[..., bn.Command]) -> Callable[..., bn.Command]:
		#functionName = fn.__name__
		#functionModule = fn.__module__
		functionQualname = fn.__qualname__ # Name with parent classes: parent.parent.func
		functionParameters = inspect.signature(fn).parameters.items()

		endpointInfo = EndpointInfo(
			uniqueID		= id(fn),
			serviceName	= ":".join(functionQualname.split(".")[0:-1]), # Select the parent classes
			title		= title,
			docstring		= inspect.getdoc(fn) or "", # Empty string if no doc
			op			= op,
			commandID		= commandID,
			parameters	= [ParameterInfo(name, param.annotation) for name, param in functionParameters],
			builder		= fn,
			parser_res	= parser_res,
			parser_err	= parser_err
			)

		# Make sure there are no name collisions
		setattr(fn, "BN_endpointInfo", endpointInfo)
		return fn

	return wrapper

# Just to keep the endpoint logic logic together
# type[bn.Service] to allow subclasses
def GetServiceEndpoints(service: type[bn.Service]) -> list[EndpointInfo]:
	# if not issubclass(service, bn.Service)
	# 	raise TypeError("Service parameter does not implement Service")

	endpoints: list[EndpointInfo] = []
	for _, fn in inspect.getmembers(service, inspect.isfunction):
		info = getattr(fn, "BN_endpointInfo", None)
		if info is not None:
			endpoints.append(info)

	return endpoints


# Test
if __name__ == "__main__":
	import alarmService

	endpoints = GetServiceEndpoints(alarmService.AlarmService)
	for e in endpoints:
		print(e.title)
