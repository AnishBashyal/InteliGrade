import redis

def test_redis_connection():
    """
    Connects to a local Redis server and performs basic operations.
    """
    print("--- Testing Redis Connection ---")
    
    try:
        # This connects to the default Redis server running on your machine.
        r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

        # 1. Test setting a key-value pair.
        print("1. Setting a key...")
        r.set('test_key', 'Hello Redis!')
        print("--> Success: Key 'test_key' was set.")

        # 2. Test getting the value back.
        print("\n2. Getting the key...")
        value = r.get('test_key')
        print(f"--> Success: Retrieved value '{value}'")

        if value == "Hello Redis!":
            print("\nRedis connection test PASSED.")
        else:
            raise ValueError("Retrieved value did not match the set value.")

    except redis.exceptions.ConnectionError:
        print("\n--> ERROR: Could not connect to Redis.")
        print("    Please ensure the 'redis-server' is running in a separate terminal window.")
    except Exception as e:
        print(f"\nAn unexpected error occurred: {e}")


if __name__ == "__main__":
    test_redis_connection()

