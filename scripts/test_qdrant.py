
from maintidoc.indexing.qdrant_manager import MaintiDocQdrant
from maintidoc.indexing.text_index import TextIndexer
from maintidoc.indexing.image_index import ImageIndexer


db = MaintiDocQdrant()

text_indexer = TextIndexer()
image_indexer = ImageIndexer()

print("Text collection:")
print(db.client.get_collection("maintidoc_text"))

print("Image collection:")
print(db.client.get_collection("maintidoc_images"))

text_indexer.close()
image_indexer.close()
