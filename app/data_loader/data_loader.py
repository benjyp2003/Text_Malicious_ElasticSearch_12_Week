import pandas as pd


class DataLoader:
    def __init__(self, path: str = "..raw_data/tweets_injected.csv"):
        self.path = path

    def load_data_to_df(self):
        try:
            data = pd.read_csv(self.path)
            return data
        except Exception as e:
            raise Exception(f"Error loading data from {self.path}: {e}")
