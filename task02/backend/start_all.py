from __future__ import annotations

import sys
import threading
from pathlib import Path


TASK_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK_ROOT / "backend"))
sys.path.insert(0, str(TASK_ROOT / "frontend"))

from app import BACKEND_PORT, FRONTEND_PORT, HOST, LoginHandler, LoginServer  # noqa: E402
from server import FrontendHandler, FrontendServer  # noqa: E402


def main() -> None:
    api_server = LoginServer((HOST, BACKEND_PORT), LoginHandler)
    try:
        frontend_server = FrontendServer((HOST, FRONTEND_PORT), FrontendHandler)
    except OSError:
        api_server.server_close()
        raise

    frontend_thread = threading.Thread(
        target=frontend_server.serve_forever, name="frontend-server", daemon=True
    )
    frontend_thread.start()
    print(f"前端页面：http://{HOST}:{FRONTEND_PORT}", flush=True)
    print(f"后端 API：http://{HOST}:{BACKEND_PORT}", flush=True)

    try:
        api_server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止", flush=True)
    finally:
        frontend_server.shutdown()
        frontend_server.server_close()
        api_server.server_close()
        frontend_thread.join(timeout=2)


if __name__ == "__main__":
    main()
