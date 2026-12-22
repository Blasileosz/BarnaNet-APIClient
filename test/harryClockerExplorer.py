import explorer
import alarmService	
import deviceAdminService
import harryClockerService

if __name__ == "__main__":
	app = explorer.APIExplorer(BNservices=[alarmService.AlarmService, deviceAdminService.DeviceAdminService, harryClockerService.HarryClockerService], ip="192.168.0.81", port=2005)
	app.run()
