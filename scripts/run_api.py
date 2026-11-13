import os
import socket
import sys
from pathlib import Path

import uvicorn

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import get_settings  # noqa: E402


def listener(host: str, port: int) -> socket.socket:
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((host, port))
    server_socket.listen(2048)
    server_socket.setblocking(False)
    return server_socket


def main() -> None:
    api_key = get_settings().local_ai_api_key
    if api_key is None or not api_key.get_secret_value():
        raise SystemExit("Set LOCAL_AI_API_KEY before starting the API")

    port = int(os.environ.get("LOCAL_AI_API_PORT", "8000"))
    docker_gateway = os.environ.get("LOCAL_AI_DOCKER_GATEWAY", "172.17.0.1")
    sockets: list[socket.socket] = []
    try:
        sockets.append(listener("127.0.0.1", port))
        sockets.append(listener(docker_gateway, port))
        uvicorn.Server(
            uvicorn.Config(
                "app.main:app",
                host="127.0.0.1",
                port=port,
                log_level="info",
            )
        ).run(sockets=sockets)
    finally:
        for server_socket in sockets:
            server_socket.close()


if __name__ == "__main__":
    main()
