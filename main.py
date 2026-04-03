import os
import sys
from backend import run


if __name__ == "__main__":
    host = os.environ.get("STOCK_HOST", "127.0.0.1")
    port = int(os.environ.get("STOCK_PORT", "8000"))

    if len(sys.argv) > 1:
        port = int(sys.argv[1])

    run(host=host, port=port)
