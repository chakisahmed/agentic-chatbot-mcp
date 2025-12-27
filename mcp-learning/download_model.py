from chromadb.utils import embedding_functions

print("⏳ Downloading embedding model... this may take a minute.")
# This triggers the download
ef = embedding_functions.DefaultEmbeddingFunction()
# Run a dummy embedding to ensure it's loaded
ef(["test"])
print("✅ Model downloaded and cached!")