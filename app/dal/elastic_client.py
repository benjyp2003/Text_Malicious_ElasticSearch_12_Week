from elasticsearch import Elasticsearch
import os


class ElasticClient:

    def __init__(self):
        self.host = os.getenv("ES_HOSTS", "http://localhost:9200")

        self.client = Elasticsearch(
            hosts=self.host,
            request_timeout=30
        )

    def ping(self) -> bool:
        """Check if cluster is reachable."""
        return self.client.ping()

    def get_client(self) -> Elasticsearch:
        """Return the raw Elasticsearch client if direct access is needed."""
        return self.client
