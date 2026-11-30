import json
import socket
import sys
import threading


SERVER_HOST = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
SERVER_PORT = 12000
LISTENING_PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 0
PLAYER_NAME = sys.argv[3] if len(sys.argv) > 3 else None

def send_line(conn, message):
    conn.sendall((json.dumps(message) + "\n").encode("utf-8"))

def handle_peer(conn, addr):
    reader = conn.makefile("r", encoding = "utf-8")

    try:
        line = reader.readline()

        if line:
            message = json.loads(line)
            print(f"\n[Peer {message['from']}]: {message['text']}")

    except (ValueError, KeyError, TypeError, ConnectionResetError):
        print(f"\nCouldn't Decipher Message Sent From {addr}")

    finally:
        conn.close()

def listen_for_peers(peer_sock):
    while True:
        try:
            conn, addr = peer_sock.accept()
        except OSError:
            break

        thread = threading.Thread(target = handle_peer, args = (conn, addr), daemon = True)
        thread.start()

def whisper(text, known_peers):
    parts = text.split(" ", 2)

    if len(parts) < 3:
        print("Use: chat name message")
        return

    target = parts[1]
    words = parts[2]

    if target not in known_peers:
        print(f"Can't Find Anyone Named: {target}, Enter The Word peers First")
        return

    ip, port = known_peers[target]
    chat_message = {"from": PLAYER_NAME, "text": words}

    try:
        with socket.create_connection((ip, port), timeout = 5) as peer_conn:
            send_line(peer_conn, chat_message)
        print(f"Message Sent To {target}")
    except OSError:
        print(f"Couldn't Reach {target}, They May Have Left")


def main():
    global PLAYER_NAME

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(5)

    try:
        sock.connect((SERVER_HOST, SERVER_PORT))
    except (ConnectionRefusedError, socket.timeout):
        print("Couldn't Connect Bro, Yo Check If That Server is Runnin")
        return
    print(f"Connected To {SERVER_HOST}:{SERVER_PORT}")

    peer_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    peer_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    try:
        peer_sock.bind(("0.0.0.0", LISTENING_PORT))
    except OSError:
        print(f"Port {LISTENING_PORT} It Is Taken Man, Pick Another One My Guy")
        sock.close()
        return

    peer_sock.listen()
    my_port = peer_sock.getsockname()[1]
    thread = threading.Thread(target = listen_for_peers, args = (peer_sock,), daemon = True)
    thread.start()
    print(f"Listening For Peers On Port {my_port}")

    reader = sock.makefile("r", encoding = "utf-8")

    try:

        while not PLAYER_NAME:
            PLAYER_NAME = input("Welcome Yo, Please tell me your name: ").strip()

        register = {"type": "register", "name": PLAYER_NAME, "port": my_port}
        send_line(sock, register)

        line = reader.readline()

        if not line:
            print("Server Closed Connection")
            return

        reply = json.loads(line)

        if reply.get("type") != "registered":
            print(f"Couldn't Register: {reply.get('reason')}")
            return

        print(f"Alright {PLAYER_NAME}, You're In")
        
        known_peers = {}

        while True:
            text = input("Please Enter Three Numbers, How Far To Move Within x, y, z (Example:100).(Enter Blank To Quit): ")
            if not text.strip():
                break

            if text.startswith("chat "):
                whisper(text, known_peers)
                continue

            if text.strip() == "peers":
                request = {"type": "peers"}

            else:
                try:
                    dx, dy, dz = (float(n) for n in text.split())
                except ValueError:
                    print("Please Enter Three Numbers, Like: 1 0 0")
                    continue

                request = {"dx": dx, "dy": dy, "dz": dz}

            send_line(sock, request)

            line = reader.readline()

            if not line:
                print("Server Closed Connection")
                break

            reply = json.loads(line)

            if reply.get("type") == "state":
                print(f"Yo Current Position Is Now: x={reply['x']}, y={reply['y']}, z={reply['z']}")
            elif reply.get("type") == "peers":
                known_peers.clear()

                if not reply["list"]:
                    print("No Other Players Online Right Now")
                else:
                    for peer in reply["list"]:
                        known_peers[peer["name"]] = (peer["ip"], peer["port"])
                        print(f"  {peer['name']} at {peer['ip']}:{peer['port']}")
            else:
                print(f"SERVER ERROR: {reply.get('reason')}")

    except socket.timeout:
        print("No Reply Within 5 Seconds -- Is The Server Running?")

    except (ConnectionResetError, BrokenPipeError):
        print("Lost Connection To Server")

    except (KeyboardInterrupt, EOFError):
        print("\nIs Leaving The Game, Peace Bro")

    finally:
        peer_sock.close()
        sock.close()


if __name__ == "__main__":
    main()