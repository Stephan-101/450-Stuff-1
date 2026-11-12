import json
import socket
import threading

HOST = "0.0.0.0"
PORT = 12000

total_moves = 0
total_moves_lock = threading.Lock()

def handle_client(conn, addr):
    global total_moves

    print(f"Client Connected From {addr}")

    position = {"x": 0, "y": 0, "z": 0}
    
    reader = conn.makefile("r", encoding = "utf-8")

    try:
        while True:
            line = reader.readline()

            if not line:
                print(f"Client {addr} Disconnected")
                break

            try:
                message = json.loads(line)

                new_x = position["x"] + message["dx"]
                new_y = position["y"] + message["dy"]
                new_z = position["z"] + message["dz"]
                position["x"], position["y"], position["z"] = new_x, new_y, new_z
                reply = {"type": "state", "x": new_x, "y": new_y, "z": new_z}

                with total_moves_lock:
                    total_moves += 1
                    count = total_moves

            except (ValueError, KeyError, TypeError):
                reply = {"type": "error", "reason": "bad_request"}
                count = total_moves

            print(f"{addr} sent {line!r} -> {reply} (Total Moves: {count})")

            conn.sendall((json.dumps(reply) + "\n").encode("utf-8"))

    except (ConnectionResetError, BrokenPipeError):
        print(f"Lost Connection To {addr} Abruptly")
        
    finally:
        conn.close()

def main():

    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_sock.bind((HOST, PORT))
    server_sock.listen()
    print(f"Game Server Is Listening On {HOST}:{PORT}")

    try:
        while True:
            conn , addr = server_sock.accept()
            thread = threading.Thread(target = handle_client, args = (conn, addr), daemon = True)
            thread.start()

    except KeyboardInterrupt:
        print("\nServer Shutting it Down Bruh")

    finally:
        server_sock.close()


if __name__ == "__main__":
    main()