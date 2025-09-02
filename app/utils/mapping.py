import os

INDEX = os.getenv("ES_INDEX", "tweets")

MAPPING = {
    "mappings": {
        "properties": {
            "tweet_id": {"type": "keyword"},
            "create_date": {
                "type": "date",
                "format": "yyyy-MM-dd HH:mm:ssXXX||EEE MMM dd HH:mm:ss Z yyyy"
            },
            "antisemitic": {"type": "integer"},
            "text": {"type": "text"},
            "sentiment":  {"type": "keyword"},
            "weapons_found": {"type": "keyword"}
        },
    }
}

