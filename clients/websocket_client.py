import os
import json
import websocket

token = os.environ["ACCESS_TOKEN"]

ws = websocket.create_connection(
    "ws://127.0.0.1:8000/ws?token=" + token
)

ws.send(json.dumps({
    "action": "subscribe",
    "resource_id": "4315-R1"
}))

print("Server response:", ws.recv())
print("Waiting for transaction event...")

while True:
    message = ws.recv()
    print("Received event:", message)
