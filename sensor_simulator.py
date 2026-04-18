import numpy as np
import pandas as pd
import random
from datetime import datetime, timedelta
import time
import os


class SensorSimulator:

    def __init__(self):
        self.time = datetime.now()

        self.coolant_temp = 85
        self.oil_pressure = 3.8
        self.vibration = 0.2
        self.exhaust_temp = 420
        self.rpm = 1500

        self.winding_temp = 70
        self.voltage = 400
        self.current = 50
        self.insulation_resistance = 150
        self.bearing_vibration = 0.1

    def add_noise(self, value, sigma):
        return value + np.random.normal(0, sigma)

    def simulate_degradation(self):
        self.oil_pressure -= 0.0005
        self.insulation_resistance -= 0.01
        self.vibration += 0.0002
        self.bearing_vibration += 0.0001
        self.winding_temp += 0.001

    def random_fault(self):
        if random.random() < 0.02:
            self.vibration += random.uniform(0.2, 0.5)

    def generate_step(self):

        self.simulate_degradation()
        self.random_fault()

        sensor_data = {
            "timestamp": self.time,

            "coolant_temp": self.add_noise(self.coolant_temp, 0.5),
            "oil_pressure": self.add_noise(self.oil_pressure, 0.05),
            "vibration": self.add_noise(self.vibration, 0.02),
            "exhaust_temp": self.add_noise(self.exhaust_temp, 2),
            "rpm": self.add_noise(self.rpm, 5),

            "winding_temp": self.add_noise(self.winding_temp, 0.5),
            "voltage": self.add_noise(self.voltage, 2),
            "current": self.add_noise(self.current, 1),
            "insulation_resistance": self.add_noise(self.insulation_resistance, 1),
            "bearing_vibration": self.add_noise(self.bearing_vibration, 0.01),
        }

        self.time += timedelta(seconds=1)

        return sensor_data


if __name__ == "__main__":

    simulator = SensorSimulator()

    file_exists = os.path.exists("sensor_data.csv")

    while True:
        step = simulator.generate_step()
        df = pd.DataFrame([step])

        df.to_csv(
            "sensor_data.csv",
            mode="a",
            header=not file_exists,
            index=False
        )

        file_exists = True

        print("New data appended...")

        time.sleep(1)