from __future__ import annotations
import nltk
import os
from elasticsearch import helpers
from nltk.sentiment import SentimentIntensityAnalyzer

from app.dal.elastic_client import ElasticClient
from app.analyzer.find_sentimente import find_text_emotion
from app.analyzer.weapons_detector import WeaponDetector
from app.utils.mapping import INDEX, MAPPING

nltk.download("vader_lexicon", quiet=True)

class Processor:
    def __init__(self, index_name: str = INDEX, src_field: str = "text"):
        self.es = ElasticClient().get_client()
        self.index = index_name
        self.src_field = src_field
        self.sia = SentimentIntensityAnalyzer()
        print("Initializing WeaponDetector...")
        try:
            self.weapons = WeaponDetector("raw_data/weapon_list.txt")
            print("WeaponDetector initialized successfully!")
        except FileNotFoundError as e:
            print(f"Error loading weapon list: {e}")
            print("Trying alternative path...")
            self.weapons = WeaponDetector(r"C:\Users\benjy\PycharmProjects\elasticsearch-tweet-analyzer\raw_data\weapon_list.txt")
            print("WeaponDetector initialized with alternative path!")

    def ensure_index(self) -> None:
        print(f"Checking if index '{self.index}' exists...")
        if not self.es.indices.exists(index=self.index):
            print(f"Index '{self.index}' does not exist. Creating it...")
            self.es.indices.create(index=self.index, **MAPPING)
            print(f"Index '{self.index}' created successfully!")
        else:
            print(f"Index '{self.index}' already exists.")

    def _enrich(self, text: str) -> dict:
        sentiment = find_text_emotion(text, self.sia)
        weapons = self.weapons.find(text)
        print(f"Enriching text: '{text[:50]}...' -> Sentiment: {sentiment}, Weapons: {weapons}")
        return {
            "sentiment": sentiment,
            "weapons_found": weapons,
        }

    def _update_actions(self, page_size: int = 2000):
        query = {"query": {"exists": {"field": self.src_field}}}
        print(f"Starting to scan documents with field '{self.src_field}' (page size: {page_size})")
        
        # fetch only needed field to cut bandwidth and CPU
        doc_count = 0
        for hit in helpers.scan(
            self.es,
            index=self.index,
            query=query,
            size=page_size,
            _source_includes=[self.src_field],
            preserve_order=False,
            request_timeout=60,
        ):
            _id = hit["_id"]
            src = hit.get("_source") or {}
            text = src.get(self.src_field)
            if isinstance(text, str) and text:
                doc_count += 1
                if doc_count % 100 == 0:  # Print every 100 documents
                    print(f"Processed {doc_count} documents...")
                yield {
                    "_op_type": "update",
                    "_index": self.index,
                    "_id": _id,
                    "doc": self._enrich(text),
                }
        print(f"Finished scanning. Total documents processed: {doc_count}")

    def run_enrichment(self, chunk_size: int = 2000):
        print(f"Starting enrichment process with chunk size: {chunk_size}")
        self.ensure_index()
        
        success_count = 0
        error_count = 0
        
        print("Beginning bulk update operations...")
        for ok, result in helpers.streaming_bulk(
            self.es,
            self._update_actions(page_size=chunk_size),
            chunk_size=chunk_size,
            request_timeout=60,
            raise_on_error=False,
            refresh=False,  # single refresh after
        ):
            if ok:
                success_count += 1
            else:
                error_count += 1
                print(f"Error updating document: {result}")
            
            if (success_count + error_count) % 500 == 0:
                print(f"Bulk operations: {success_count} successful, {error_count} errors")
        
        print(f"Refreshing index '{self.index}'...")
        self.es.indices.refresh(index=self.index)
        print(f"Enrichment complete! Total: {success_count} successful, {error_count} errors")

    def index_raw(self, docs_iterable, chunk_size: int = 2000):
        print(f"Starting raw document indexing with chunk size: {chunk_size}")
        self.ensure_index()
        
        actions = (
            {"_op_type": "index", "_index": self.index, "_source": d}
            for d in docs_iterable
        )
        
        print("Beginning bulk indexing operations...")
        doc_count = 0
        for ok, result in helpers.streaming_bulk(self.es, actions, chunk_size=chunk_size, refresh=False):
            if ok:
                doc_count += 1
                if doc_count % 1000 == 0:
                    print(f"Indexed {doc_count} documents...")
            else:
                print(f"Error indexing document: {result}")
        
        print(f"Refreshing index '{self.index}'...")
        self.es.indices.refresh(index=self.index)
        print(f"Raw indexing complete! Total documents indexed: {doc_count}")


if __name__ == "__main__":
    processor = Processor()
    processor.run_enrichment()