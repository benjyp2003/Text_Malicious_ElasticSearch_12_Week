import pandas as pd
from elasticsearch import helpers
from app.dal.elastic_client import ElasticClient


class Dal:
    def __init__(self, index_name="tweets"):
        self.client = ElasticClient().get_client()
        self.index_name = index_name


    def ensure_index(self, mapping, recreate: bool = False):
        """Create index with mapping. Use recreate=True to drop and re-create."""
        try:
            if recreate and self.client.indices.exists(index=self.index_name):
                self.client.indices.delete(index=self.index_name)
            if not self.client.indices.exists(index=self.index_name):
                result = self.client.indices.create(index=self.index_name, mappings=mapping)
                print(result.raw.values())
                print(f"Index {self.index_name} created.")
        except Exception as e:
            raise Exception(f"Error creating index {self.index_name}: {e}")


    def index_csv(self, csv_path: str) -> None:
        try:
            df = self.load_data_to_df(csv_path)
            
            # Prepare bulk actions
            actions = []
            print(f"Preparing {len(df)} documents for bulk indexing...")
            for i, row in df.iterrows():
                action = {
                    "_index": self.index_name,
                    "_id": str(i),
                    "_source": row.to_dict()
                }
                actions.append(action)
            print(f"Indexing {len(actions)} documents using bulk operation...")
            try:
                success, failed = helpers.bulk(self.client.options(request_timeout=60), actions, chunk_size=7000, raise_on_error=False)
                print(f"Successfully indexed {success} documents")
                if failed:
                    print(f"Failed to index {len(failed)} documents")
            except Exception as bulk_error:
                print(f"Bulk indexing error: {bulk_error}")
                raise bulk_error

        except ConnectionError as e:
            raise Exception(f"Error connecting to Elasticsearch: {e}")
        except Exception as e:
            raise Exception(f"Error adding docs to es: {e}")


    def load_data_to_df(self, path: str) -> pd.DataFrame:
        try:
            data = pd.read_csv(path)
            # Convert TweetID to string to avoid scientific notation issues
            data['TweetID'] = data['TweetID'].astype(str)
            # Clean text field - remove any problematic characters and truncate if too long
            data['text'] = data['text'].astype(str).str.replace('\n', ' ').str.replace('\r', ' ')
            # Truncate text to reasonable length (Elasticsearch has limits)
            data['text'] = data['text'].str[:32000]  # Elasticsearch text field limit
            
            return data
        except Exception as e:
            raise Exception(f"Error loading data from {path}: {e}")

    def refresh_index(self, index_name):
        self.client.indices.refresh(index=index_name)

    def search(self, index_name, query):
        results = self.client.search(index=index_name, query=query)
        return results


    @staticmethod
    def generate_match_query(field):
        query = {
            "match": {
                "text": field
            }
        }
        return query


    @staticmethod
    def get_tweets_mapping():
        mappings = {
            "properties": {
                "TweetID": {
                    "type": "keyword"
                },
                "CreateDate": {
                    "type": "date",
                    "format": "yyyy-MM-dd HH:mm:ssXXX||EEE MMM dd HH:mm:ss Z yyyy"
                },
                "Antisemitic": {
                    "type": "integer"
                },
                "text": {
                    "type": "text"
                },
                "sentiment": {
                    "type": "keyword"
                },
                "weapons_found": {
                    "type": "text"
                }
            }
        }
        return mappings


if __name__ == "__main__":
    dal = Dal()
    dal.ensure_index(Dal.get_tweets_mapping(), recreate=True)
    dal.index_csv(r"C:\Users\benjy\PycharmProjects\elasticsearch-tweet-analyzer\raw_data\tweets_injected.csv")
    dal.refresh_index(dal.index_name)
    query = dal.generate_match_query(field="iran")
    results = dal.search(dal.index_name, query)
    print(f"Found {results.body['hits']['total']['value']} results")
    for doc in results.body["hits"]["hits"]:
        print({"score": doc['_score'],
                       "source": doc["_source"]['text'],
                       "date": doc["_source"]['CreateDate'],
                       "tag": doc["_source"]['Antisemitic']})
        print()