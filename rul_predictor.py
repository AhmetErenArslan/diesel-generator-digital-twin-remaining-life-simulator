import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression


class RULPredictor:

    def __init__(self, failure_threshold=0.6):
        self.failure_threshold = failure_threshold
        self.model = LinearRegression()

    def train(self, df):

        # time index
        X = np.arange(len(df)).reshape(-1, 1)

        # target: generator health
        y = df["generator_soh"].values

        self.model.fit(X, y)

    def predict_rul(self, current_index):

        # model parameters
        slope = self.model.coef_[0]
        intercept = self.model.intercept_

        # solve when SoH = threshold
        failure_time = (self.failure_threshold - intercept) / slope

        rul = failure_time - current_index

        return max(0, int(rul))


if __name__ == "__main__":

    df = pd.read_csv("health_data.csv")

    predictor = RULPredictor()

    predictor.train(df)

    current_time_index = len(df)

    rul = predictor.predict_rul(current_time_index)

    print("Predicted Remaining Useful Life:", rul, "cycles")