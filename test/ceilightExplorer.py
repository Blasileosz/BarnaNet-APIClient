import explorer
import alarmService	
import deviceAdminService
import ceilightService

if __name__ == "__main__":
	app = explorer.APIExplorer(BNservices=[alarmService.AlarmService, deviceAdminService.DeviceAdminService, ceilightService.CeilightService], ip="192.168.0.82", port=2005)
	app.run()
