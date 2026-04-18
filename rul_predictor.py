import numpy as np
from sklearn.linear_model import LinearRegression


class RULPredictor:

    def __init__(self, failure_threshold=0.6):
        self.failure_threshold = failure_threshold
        self.model = LinearRegression()

    def train(self, df):
        X = np.arange(len(df)).reshape(-1, 1)
        y = df["generator_soh"].values
        self.model.fit(X, y)

    def predict_rul(self, current_index):

        slope = self.model.coef_[0]
        intercept = self.model.intercept_

        failure_time = (self.failure_threshold - intercept) / slope

        rul = failure_time - current_index

        return max(0, int(rul))