import pandas as pd


class DigitalTwin:

    def __init__(self):
        pass

    def normalize(self, value, min_val, max_val):
        score = (value - min_val) / (max_val - min_val)
        score = max(0, min(1, score))
        return score

    def engine_health(self, row):

        coolant_score = 1 - abs(row["coolant_temp"] - 85) / 20
        oil_score = self.normalize(row["oil_pressure"], 2.5, 4.5)
        vibration_score = 1 - self.normalize(row["vibration"], 0.1, 1.0)
        exhaust_score = 1 - abs(row["exhaust_temp"] - 420) / 100

        engine_soh = (coolant_score + oil_score + vibration_score + exhaust_score) / 4

        return engine_soh

    def alternator_health(self, row):

        winding_score = 1 - abs(row["winding_temp"] - 70) / 40
        voltage_score = 1 - abs(row["voltage"] - 400) / 50
        current_score = 1 - abs(row["current"] - 50) / 30
        insulation_score = self.normalize(row["insulation_resistance"], 50, 150)
        bearing_score = 1 - self.normalize(row["bearing_vibration"], 0.05, 1.0)

        alt_soh = (winding_score + voltage_score + current_score + insulation_score + bearing_score) / 5

        return alt_soh

    def compute_health(self, df):

        engine_scores = []
        alternator_scores = []

        for _, row in df.iterrows():

            engine = self.engine_health(row)
            alternator = self.alternator_health(row)

            engine_scores.append(engine)
            alternator_scores.append(alternator)

        df["engine_soh"] = engine_scores
        df["alternator_soh"] = alternator_scores
        df["generator_soh"] = (df["engine_soh"] + df["alternator_soh"]) / 2

        return df


if __name__ == "__main__":

    df = pd.read_csv("sensor_data.csv")

    twin = DigitalTwin()

    result = twin.compute_health(df)

    print(result.head())

    result.to_csv("health_data.csv", index=False)