import os
import subprocess
import sys
import time

folder = os.path.dirname(os.path.abspath(__file__))

def start(script, *args):
    return subprocess.Popen([sys.executable, script, *args], cwd = folder)

def main():
    names = sys.argv[1:3] if len(sys.argv) >= 3 else ["alice", "bob"]

    server = start("project_server.py")
    time.sleep(1)

    players = [start("project_client.py", "127.0.0.1", "0", name) for name in names]

    try:
        for player in players:
            player.wait()

    except KeyboardInterrupt:
        print("\nShutting It All Down")

    finally:
        for player in players:
            player.terminate()
        server.terminate()

if __name__ == "__main__":
    main()