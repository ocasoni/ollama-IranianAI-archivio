import httpx
import json
import asyncio
import traceback

async def test():
    try:
        print("Connecting to Ollama...")
        async with httpx.AsyncClient(timeout=30) as client:
            print("Sending request to Ollama...")
            response = await client.post(
                'http://localhost:11434/api/generate',
                json={
                    'model': 'qwen2.5:3b',
                    'prompt': 'Hello',
                    'system': 'You are helpful',
                    'stream': False
                }
            )
            print(f"Status: {response.status_code}")
            print(f"Response: {response.text[:500]}")
    except Exception as e:
        print(f"Error: {type(e).__name__}: {e}")
        traceback.print_exc()

print("Starting test...")
try:
    asyncio.run(test())
except KeyboardInterrupt:
    print("Interrupted")
except Exception as e:
    print(f"Fatal error: {e}")
    traceback.print_exc()
print("Test complete")
