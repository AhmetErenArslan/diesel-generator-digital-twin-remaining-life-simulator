import pandas as pd
import time


class DigitalTwin:

    def normalize(self, value, min_val, max_val):
        score = (value - min_val) / (max_val - min_val)
        return max(0, min(1, score))

    def engine_health(self, row):

        coolant_score = 1 - abs(row["coolant_temp"] - 85) / 20
        oil_score = self.normalize(row["oil_pressure"], 2.5, 4.5)
        vibration_score = 1 - self.normalize(row["vibration"], 0.1, 1.0)
        exhaust_score = 1 - abs(row["exhaust_temp"] - 420) / 100

        return (coolant_score + oil_score + vibration_score + exhaust_score) / 4

    def alternator_health(self, row):

        winding_score = 1 - abs(row["winding_temp"] - 70) / 40
        voltage_score = 1 - abs(row["voltage"] - 400) / 50
        current_score = 1 - abs(row["current"] - 50) / 30
        insulation_score = self.normalize(row["insulation_resistance"], 50, 150)
        bearing_score = 1 - self.normalize(row["bearing_vibration"], 0.05, 1.0)

        return (winding_score + voltage_score + current_score + insulation_score + bearing_score) / 5

    def compute_health(self, df):

        df["engine_soh"] = df.apply(self.engine_health, axis=1)
        df["alternator_soh"] = df.apply(self.alternator_health, axis=1)
        df["generator_soh"] = (df["engine_soh"] + df["alternator_soh"]) / 2

        return df


if __name__ == "__main__":

    twin = DigitalTwin()

    while True:
        try:
            df = pd.read_csv("sensor_data.csv")

            df = twin.compute_health(df)

            df.to_csv("health_data.csv", index=False)

            print("Health updated...")

        except Exception as e:
            print("Waiting for data...", e)

        time.sleep(2)