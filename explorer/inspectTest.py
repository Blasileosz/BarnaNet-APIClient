import inspect
from typing import TypeVar, Type
import commonBarnaNet as bn
import alarmService

def testClassInspect():
	members = inspect.getmembers(alarmService.AlarmService, predicate=inspect.isfunction)
	getFunctions = filter(lambda member: member[0].startswith("Get"), members)

	for (functionName, definition) in getFunctions:
		# instatiate method (if only the name was available)
		function = getattr(alarmService.AlarmService, functionName)
		print(function == definition)

		description = inspect.getdoc(definition)
		arguments = inspect.signature(definition)

		print(f"Function: {functionName}\n--description: {description}")
		for argName, argParam in arguments.parameters.items():
			print(f"--arg name: {argName}, param: {argParam.annotation}")

def testFunctionCall(test: Type[bn.Service]):
	#classInstance = getattr(alarms, "AlarmTask")
	function = getattr(test, "GetTimepart")
	args = { "hours": 12, "minutes": 12, "seconds": 12 }
	result = function(**args)
	print(result)


def EnumerateServices(services: list[TypeVar('Service')]) -> list[type]:
	service_list = []

	for service in services:
		if not issubclass(service, bn.Service):
			continue

		service_list.append(service)
	return service_list

def EnumerateServiceFunctions(service: Type[bn.Service]):
	members = inspect.getmembers(service, predicate=inspect.isfunction)
	buildFunctions = filter(lambda member: member[0].startswith("Build_"), members)

	return list(buildFunctions)

def EnumerateFunctionArgs(service: Type[bn.Service], functionName: str):
	members = inspect.getmembers(service, predicate=inspect.isfunction)
	function = dict(members).get(functionName, None)

	if function is None:
		print("Function not found")
		return
	
	functionSignature = {}

	description = inspect.getdoc(function)
	functionSignature["description"] = description

	arguments = inspect.signature(function)

	for argName, argParam in arguments.parameters.items():
		functionSignature[argName] = argParam.annotation

	return functionSignature

print(EnumerateServiceFunctions(alarmService.AlarmService)[0][1](5).to_bytes())
