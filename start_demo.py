import argparse
import os
import socket
import subprocess
import sys
import time

from pyngrok import ngrok


def is_port_open(host, port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(1)
        return sock.connect_ex((host, port)) == 0


def main():
    parser = argparse.ArgumentParser(description="Start local demo server with Ngrok.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument(
        "--authtoken",
        default=os.environ.get("NGROK_AUTHTOKEN"),
        help="Ngrok authtoken. Prefer setting NGROK_AUTHTOKEN instead of typing it.",
    )
    args = parser.parse_args()

    if args.authtoken:
        ngrok.set_auth_token(args.authtoken)

    server_process = None
    if is_port_open(args.host, args.port):
        print(f"Backend already running at http://{args.host}:{args.port}")
    else:
        server_process = subprocess.Popen(
            [
                sys.executable,
                "backend/app.py",
                "--host",
                args.host,
                "--port",
                str(args.port),
            ]
        )
        time.sleep(2)
        if not is_port_open(args.host, args.port):
            raise RuntimeError("Backend did not start successfully.")
        print(f"Backend running at http://{args.host}:{args.port}")

    tunnel = ngrok.connect(args.port, "http")
    public_url = tunnel.public_url
    print(f"Ngrok public URL: {public_url}")
    print("Press Ctrl+C to stop the tunnel and backend started by this script.")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopping demo tunnel...")
    finally:
        ngrok.disconnect(public_url)
        ngrok.kill()
        if server_process and server_process.poll() is None:
            server_process.terminate()
            server_process.wait(timeout=5)


if __name__ == "__main__":
    main()
