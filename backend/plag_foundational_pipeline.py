import redis
import numpy as np
from sentence_transformers import SentenceTransformer
from redis.commands.search.field import VectorField
from redis.commands.search.index_definition import IndexDefinition, IndexType

# ------------------ CONFIG ------------------
REDIS_HOST = 'localhost'
REDIS_PORT = 6380
INDEX_NAME = 'doc_index'
DIM = 384  # embedding dimension for all-MiniLM-L6-v2
TOP_K = 3

# ------------------ CONNECT ------------------
r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
model = SentenceTransformer('all-MiniLM-L6-v2')

# ------------------ CREATE INDEX ------------------
try:
    r.ft(INDEX_NAME).create_index(
        fields=[VectorField("embedding", "FLAT", {"TYPE": "FLOAT32", "DIM": DIM, "DISTANCE_METRIC": "COSINE"})],
        definition=IndexDefinition(prefix=["doc:"], index_type=IndexType.HASH)
    )
    print("Index created!")
except Exception as e:
    print("Index already exists or error:", e)

# ------------------ ADD DOCUMENTS ------------------
documents = [
    "Redis is an in-memory database.",
    "Plagiarism detection can be done using embeddings.",
    "Vector search allows similarity search in high-dimensional spaces.",
]

for i, doc in enumerate(documents):
    emb = model.encode(doc).astype(np.float32)
    r.hset(f"doc:{i}", mapping={"text": doc, "embedding": emb.tobytes()})

print("Documents indexed!")

# ------------------ PLAGIARISM CHECK ------------------
def check_plagiarism(query, top_k=TOP_K):
    q_emb = model.encode(query).astype(np.float32)
    base_query = f"*=>[KNN {top_k} @embedding $vec AS vector_score]"
    params = {"vec": q_emb.tobytes()}

    results = r.ft(INDEX_NAME).search(base_query, query_params=params)
    print(f"\nTop {top_k} similar documents:")
    for doc in results.docs:
        print(f"- {doc.text} (Score: {doc.vector_score})")

# ------------------ RUN ------------------
if __name__ == "__main__":
    query = input("Enter text to check for plagiarism: ")
    check_plagiarism(query)
