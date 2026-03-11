"""
Preload Redis with a test submission for plagiarism testing.
"""
import redis
import numpy as np
from sentence_transformers import SentenceTransformer
from redis.commands.search.field import TextField, VectorField
from redis.commands.search.index_definition import IndexDefinition, IndexType

# Configuration
REDIS_HOST = 'localhost'
REDIS_PORT = 6380  # Redis Stack is running on port 6380 (see docker ps output)
INDEX_NAME = 'grading_assistant_idx'
DIM = 384

# Test data
TEST_SUBMISSION_ID = 999
TEST_STUDENT_NAME = "Test Student"
TEST_EXAM_ID = 1
TEST_ANSWER = "Operating System is the main software"
TEST_QUESTION = "What is OS?"

print("Connecting to Redis...")
r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=False)
r.ping()
print("✓ Connected to Redis")

print("\nLoading AI Model...")
model = SentenceTransformer('all-MiniLM-L6-v2')
print("✓ Model loaded")

print("\nSetting up index...")
# Check if RediSearch is available
try:
    r.execute_command("FT.INFO", INDEX_NAME)
    print("  Index already exists, dropping...")
    r.ft(INDEX_NAME).dropindex(delete_documents=False)
except:
    print("  No existing index")

# Check if RediSearch module is available
try:
    modules = r.execute_command("MODULE", "LIST")
    has_search = any(b"search" in str(m).lower() for m in modules)
    if not has_search:
        print("\n❌ ERROR: RediSearch module not found!")
        print("   You need Redis Stack (not plain Redis) for vector search.")
        print("   Install Redis Stack: https://redis.io/docs/getting-started/installation/")
        print("   Or use Docker: docker run -d -p 6379:6379 redis/redis-stack-server")
        exit(1)
except Exception as e:
    print(f"\n⚠️  Warning: Could not check modules: {e}")
    print("   Attempting to create index anyway...")

try:
    r.ft(INDEX_NAME).create_index(
        fields=[
        TextField("student"),
        TextField("submission_id"),
        TextField("exam_id"),
        TextField("text"),
        VectorField(
            "embedding",
            "FLAT",
            {
                "TYPE": "FLOAT32",
                "DIM": DIM,
                "DISTANCE_METRIC": "COSINE"
            }
        )
    ],
    definition=IndexDefinition(prefix=["sub:"], index_type=IndexType.HASH)
    )
    print("✓ Index created")
except redis.exceptions.ResponseError as e:
    if "unknown command" in str(e).lower() or "FT.CREATE" in str(e):
        print("\n❌ ERROR: RediSearch module not available!")
        print("   Redis needs the RediSearch module for vector similarity search.")
        print("\n   Solutions:")
        print("   1. Install Redis Stack (includes RediSearch):")
        print("      - macOS: brew install redis-stack")
        print("      - Docker: docker run -d -p 6379:6379 redis/redis-stack-server")
        print("   2. Or use Redis Cloud (free tier available)")
        print("\n   Current Redis doesn't support FT.CREATE command.")
        exit(1)
    else:
        raise

print(f"\nIndexing test submission...")
print(f"  Submission ID: {TEST_SUBMISSION_ID}")
print(f"  Student: {TEST_STUDENT_NAME}")
print(f"  Exam ID: {TEST_EXAM_ID}")
print(f"  Question: {TEST_QUESTION}")
print(f"  Answer: {TEST_ANSWER}")

# Generate embedding
embedding = model.encode(TEST_ANSWER).astype(np.float32).tobytes()

# Store in Redis
key = f"sub:{TEST_SUBMISSION_ID}"
r.hset(
    key,
    mapping={
        b"student": TEST_STUDENT_NAME.encode('utf-8'),
        b"submission_id": str(TEST_SUBMISSION_ID).encode('utf-8'),
        b"exam_id": str(TEST_EXAM_ID).encode('utf-8'),
        b"text": TEST_ANSWER.encode('utf-8'),
        b"embedding": embedding
    }
)

# Verify
stored = r.hgetall(key)
if stored:
    print("✓ Successfully indexed!")
    print(f"  Stored keys: {[k.decode('utf-8') if isinstance(k, bytes) else k for k in stored.keys()]}")
else:
    print("✗ Failed to store!")

print("\nTest data preloaded. You can now test plagiarism detection.")
print(f"Expected: Submissions with answer '{TEST_ANSWER}' should match this submission.")

