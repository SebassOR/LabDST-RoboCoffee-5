from oak9 import Robot

robot = Robot("192.168.100.9")

print(robot.wifi.get())                                   # SSID/config wifi guardada
print(robot.wifi.set(ssid="YOUR_WIFI_SSID", password="YOUR_WIFI_PASSWORD"))  # nueva red (requiere reboot manual para aplicarse)

robot.close()
