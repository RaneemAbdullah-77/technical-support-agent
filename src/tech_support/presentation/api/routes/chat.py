
import time
import traceback

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from starlette.concurrency import iterate_in_threadpool

router = APIRouter(tags=["Chat"])


@router.websocket("/ws/chat")
async def chat_websocket(websocket: WebSocket):
    await websocket.accept()

    chat_service = websocket.app.state.chat_service

    try:
        while True:
            data = await websocket.receive_json()
            message = data.get("message", "")

            if not isinstance(message, str) or not message.strip():
                await websocket.send_json({
                    "type": "error",
                    "content": "Message cannot be empty."
                })
                continue

            try:
                start_time = time.perf_counter()
                first_event_time = None

                stream = chat_service.stream_agent_answer(message.strip())

                async for event in iterate_in_threadpool(stream):
                    if first_event_time is None:
                        first_event_time = time.perf_counter()

                    await websocket.send_json(event)

                end_time = time.perf_counter()

                total_time = end_time - start_time

                print("\n========== PERFORMANCE ==========", flush=True)
                print(
                    f"Total Response Time: {total_time:.2f} seconds",
                    flush=True
                )

                if first_event_time is not None:
                    ttft = first_event_time - start_time
                    print(
                        f"Time To First Event: {ttft:.2f} seconds",
                        flush=True
                    )

                print("=================================\n", flush=True)

                await websocket.send_json({"type": "done"})

            except Exception as exc:
                print("Error while processing WebSocket message:", exc, flush=True)
                traceback.print_exc()

                await websocket.send_json({
                    "type": "error",
                    "content": "Sorry, something went wrong while processing your question."
                })

    except WebSocketDisconnect:
        print("WebSocket client disconnected.", flush=True)
