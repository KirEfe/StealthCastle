"""Клиент к расширению Blender Lab «MCP» (localhost:9876) без коннектора Claude: выполнить код в открытом Blender.

Расширение принимает JSON {"type": "execute", "code": ..., "strict_json": bool} + нулевой байт
и отвечает JSON {"status": "ok"|"error", "result": {...}, "stdout"?, "stderr"?} + нулевой байт.
Код возвращает данные, присваивая словарь переменной `result`.

    python -I Tools/Blender/bl.py -c "import bpy; result = {'objects': [o.name for o in bpy.data.objects]}"
    python -I Tools/Blender/bl.py -f path/to/script.py

Только стандартная библиотека. Внимание: код выполняется в открытом Blender без защиты — работать в отдельном файле.
"""
import argparse
import json
import socket
import sys


def run(code: str, host: str = "localhost", port: int = 9876, timeout: float = 300.0) -> dict:
    request = (json.dumps({"type": "execute", "code": code, "strict_json": False}) + "\0").encode("utf-8")
    with socket.create_connection((host, port), timeout=timeout) as sock:
        sock.sendall(request)
        chunks = []
        while True:
            data = sock.recv(65536)
            if not data:
                break
            chunks.append(data)
            if data.endswith(b"\0"):
                break
    raw = b"".join(chunks).rstrip(b"\0").decode("utf-8")
    return json.loads(raw) if raw else {"status": "error", "message": "empty response"}


def main() -> int:
    parser = argparse.ArgumentParser(description="Execute Python in a running Blender via the Blender Lab MCP add-on")
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("-c", "--code")
    src.add_argument("-f", "--file")
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=9876)
    parser.add_argument("--timeout", type=float, default=300.0)
    args = parser.parse_args()
    code = args.code if args.code is not None else open(args.file, encoding="utf-8").read()
    response = run(code, args.host, args.port, args.timeout)
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(response, ensure_ascii=False, indent=1))
    return 0 if response.get("status") == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
