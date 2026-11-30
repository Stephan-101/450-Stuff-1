import json
import socket
import threading

HOST = "0.0.0.0"
PORT = 12000

total_moves = 0
total_moves_lock = threading.Lock()
peers = {}
peers_access = threading.Lock()

def send_line(conn, message):
    conn.sendall((json.dumps(message) + "\n").encode("utf-8"))

def handle_client(conn, addr):
    global total_moves

    print(f"Client Connected From {addr}")
    player_name = None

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

                if message.get("type") == "register":
                    name = message["name"]
                    port = int(message["port"])

                    with peers_access:
                        if name in peers:
                            reply = {"type": "error", "reason": "name_taken"}
                        else:
                            peers[name] = (addr[0], port)
                            player_name = name
                            reply = {"type": "registered", "name": name}

                    count = total_moves

                elif message.get("type") == "peers":
                    with peers_access:
                        others = []
                        for peer_name, (peer_ip, peer_port) in peers.items():
                            if peer_name != player_name:
                                others.append({"name": peer_name, "ip": peer_ip, "port": peer_port})

                    reply = {"type": "peers", "list": others}
                    count = total_moves

                else:
                    new_x = position["x"] + message["dx"]
                    new_y = position["y"] + message["dy"]
                    new_z = position["z"] + message["dz"]
                    position["x"], position["y"], position["z"] = new_x, new_y, new_z
                    reply = {"type": "state", "x": new_x, "y": new_y, "z": new_z}

                    with total_moves_lock:
                        total_moves += 1
                        count = total_moves

            except (ValueError, KeyError, TypeError, AttributeError):
                reply = {"type": "error", "reason": "bad_request"}
                count = total_moves

            print(f"{addr} sent {line!r} -> {reply} (Total Moves: {count})")

            send_line(conn, reply)

    except (ConnectionResetError, BrokenPipeError):
        print(f"Lost Connection To {addr} Abruptly")
        
    finally:
        if player_name is not None:
            with peers_access:
                peers.pop(player_name, None)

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