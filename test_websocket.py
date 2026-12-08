import asyncio
import websockets

async def test():
    uri = "ws://127.0.0.1:8000/ws/chat"

    try:
        async with websockets.connect(uri) as ws:
            print("SUCCESS: WebSocket connected!")

            await ws.send('{"message": "Hello"}')

            print("Message sent successfully.")

            response = await asyncio.wait_for(ws.recv(), timeout=120)
            print("Response:", response)

    except Exception as e:
        print("FAILED:", repr(e))

asyncio.run(test())
