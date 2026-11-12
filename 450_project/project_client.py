import json
import socket
import sys

SERVER_HOST = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
SERVER_PORT = 12000


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(5)

    try:
        sock.connect((SERVER_HOST, SERVER_PORT))
    except (ConnectionRefusedError, socket.timeout):
        print("Couldn't Connect Bro, Yo Check If That Server is Runnin")
        return
    print(f"Connected To {SERVER_HOST}:{SERVER_PORT}")

    reader = sock.makefile("r", encoding = "utf-8")

    try:
        while True:
            text = input("Please Enter Three Numbers, How Far To Move Within x, y, z (Example:100).(Enter Blank To Quit): ")
            if not text.strip():
                break

            try:
                dx, dy, dz = (float(n) for n in text.split())
            except ValueError:
                print("Please Enter Three Numbers, Like: 1 0 0")
                continue

            request = {"dx": dx, "dy": dy, "dz": dz}
            sock.sendall((json.dumps(request) + "\n").encode("utf-8"))

            line = reader.readline()

            if not line:
                print("Server Closed Connection")
                break

            reply = json.loads(line)

            if reply.get("type") == "state":
                print(f"Yo Current Position Is Now: x={reply['x']}, y={reply['y']}, z={reply['z']}")
            elif reply.get("type") == "bye":
                print("Server Ended The Convo, Peace Bro")
                break
            else:
                print(f"SERVER ERROR: {reply.get('reason')}")

    except socket.timeout:
        print("No Reply Within 5 Seconds -- Is The Server Running?")

    except (ConnectionResetError, BrokenPipeError):
        print("Lost Connection To Server")

    except (KeyboardInterrupt, EOFError):
        print("\nIs Leaving The Game, Peace Bro")

    finally:
        sock.close()


if __name__ == "__main__":
    main()