import redis
import numpy as np
from sentence_transformers import SentenceTransformer
from redis.commands.search.field import TextField, VectorField
from redis.commands.search.index_definition import IndexDefinition, IndexType
from redis.commands.search.query import Query

# ------------------ CONFIGURATION ------------------
REDIS_HOST = 'localhost'
REDIS_PORT = 6380
INDEX_NAME = 'grading_assistant_idx' 
DIM = 384 

# STRICTER THRESHOLD:
# Since the answer in DB is very unique/story-based, 
# any genuine student would be FAR away (high distance).
# Therefore, if someone is close (< 0.25), they definitely copied the story.
PLAGIARISM_THRESHOLD = 0.25 

# ------------------ CONNECT & LOAD ------------------
r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
print("Loading AI Model...")
model = SentenceTransformer('all-MiniLM-L6-v2')

# ------------------ SCENARIO: "Explain Deadlock" ------------------

# 1. ADITYA (THE SOURCE)
# Aditya writes in a very specific, casual "Story Mode".
# He doesn't use textbook definitions. He uses a specific analogy about "Bob and Alice" and "Pens/Paper".
aditya_data = {
    "student": "Aditya", 
    "ans": "Okay, so imagine two friends, Bob and Alice. Bob is holding a pen but he really needs paper to write. Alice is holding the paper but she refuses to give it up until she gets a pen. Neither of them will budge. They just stare at each other forever waiting. That specific frozen state is what we call a deadlock."
}

# 2. RUPAK (THE COPIER)
# Rupak tries to be smart. He changes "Bob/Alice" to "John/Mary" and "Pen/Paper" to "Marker/Notebook".
# BUT: He copies the exact same "Story Structure" (Two people, holding items, refusing to budge, staring).
# The AI will see right through this because the *semantic vectors* are nearly identical.
rupak_ans = "Think of two people, John and Mary. John has a marker but needs a notebook. Mary has the notebook but won't let go until she gets the marker. Both refuse to share. They end up just looking at each other endlessly. This frozen situation is essentially a deadlock."

# 3. GENUINE STUDENT (For Comparison)
# A student who actually studied would write a technical definition, totally different from Aditya's story.
genuine_ans = "Deadlock is a condition where two or more processes are blocked because they are waiting for resources held by each other in a circular chain."

# ------------------ PIPELINE ------------------

def setup_database():
    try:
        try: r.ft(INDEX_NAME).dropindex(delete_documents=True)
        except: pass

        r.ft(INDEX_NAME).create_index(
            fields=[TextField("student"), TextField("text"), VectorField("embedding", "FLAT", {"TYPE": "FLOAT32", "DIM": DIM, "DISTANCE_METRIC": "COSINE"})],
            definition=IndexDefinition(prefix=["sub:"], index_type=IndexType.HASH)
        )
        
        # Store Aditya's Unique Answer
        emb = model.encode(aditya_data["ans"]).astype(np.float32).tobytes()
        r.hset("sub:1", mapping={"student": aditya_data["student"], "text": aditya_data["ans"], "embedding": emb})
        print(f"\n[DB] Indexed Aditya's Unique Answer:\n\"{aditya_data['ans']}\"")
        
    except Exception as e:
        print(f"Setup Error: {e}")

def check_plagiarism(student_name, answer_text):
    print(f"\n{'='*60}")
    print(f"Checking: {student_name}")
    print(f"Answer:   \"{answer_text}\"")
    
    q_emb = model.encode(answer_text).astype(np.float32).tobytes()
    q = Query("*=>[KNN 1 @embedding $vec AS score]").return_fields("score", "student").dialect(2)
    res = r.ft(INDEX_NAME).search(q, query_params={"vec": q_emb})

    if res.docs:
        match = res.docs[0]
        score = float(match.score)
        
        print(f"Closest Match: {match.student}")
        print(f"Vector Distance: {score:.4f}")
        
        # LOGIC: 
        # If Rupak is close to Aditya, it means he copied the "Story".
        # A normal student (writing technical definitions) would be very far from Aditya.
        
        if score < PLAGIARISM_THRESHOLD:
            print(f">>> 🚨 VERDICT: PLAGIARISM DETECTED")
        else:
            print(f">>> ✅ VERDICT: ORIGINAL")
    else:
        print("No match.")

if __name__ == "__main__":
    setup_database()
    
    # RUPAK: Changes words, but copies the specific "Pen/Paper" story structure.
    check_plagiarism("Rupak", rupak_ans)
    
    # GENUINE: Writes a standard technical answer.
    check_plagiarism("Anish", genuine_ans)