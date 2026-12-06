import json
import socket
import threading

from game_logic import Game, other

HOST = "0.0.0.0"
PORT = 12000

game = None
players = {}
game_lock = threading.Lock()
send_lock = threading.Lock()
peers = {}
peers_access = threading.Lock()

def send_line(conn, message):
    with send_lock:
        conn.sendall((json.dumps(message) + "\n").encode("utf-8"))

def send_to_both(message):
    for player in players.values():
        try:
            send_line(player["conn"], message)
        except OSError:
            pass

def send_boards():
    names = {side: player["name"] for side, player in players.items()}

    for side, player in players.items():
        board = game.view_for(side)
        board["names"] = names

        try:
            send_line(player["conn"], board)
        except OSError:
            pass

def join_game(conn, name):
    global game

    with game_lock:
        if game is not None or len(players) >= 2:
            return None

        side = "left" if "left" not in players else "right"
        players[side] = {"name": name, "conn": conn}

        if len(players) == 2:
            game = Game()
            game.start()

        return side

def leave_game(side):
    global game

    with game_lock:
        players.pop(side, None)

        if game is not None and game.winner is None:
            game.winner = other(side)
            send_to_both({"type": "game_over", "winner": other(side), "reason": "opponent_left"})

        if not players:
            game = None

def handle_client(conn, addr):
    print(f"Client Connected From {addr}")
    player_name = None
    player_side = None

    reader = conn.makefile("r", encoding = "utf-8")

    try:
        while True:
            line = reader.readline()

            if not line:
                print(f"Client {addr} Disconnected")
                break

            push_boards = False

            try:
                message = json.loads(line)

                if message.get("type") == "register":
                    name = message["name"]
                    port = int(message["port"])

                    with peers_access:
                        if name in peers:
                            reply = {"type": "error", "reason": "name_taken"}
                        else:
                            side = join_game(conn, name)

                            if side is None:
                                reply = {"type": "error", "reason": "game_full"}
                            else:
                                peers[name] = (addr[0], port)
                                player_name = name
                                player_side = side
                                reply = {"type": "registered", "name": name, "side": side}
                                push_boards = game is not None

                elif message.get("type") == "peers":
                    with peers_access:
                        others = []
                        for peer_name, (peer_ip, peer_port) in peers.items():
                            if peer_name != player_name:
                                others.append({"name": peer_name, "ip": peer_ip, "port": peer_port})

                    reply = {"type": "peers", "list": others}

                elif message.get("type") == "play_card":
                    with game_lock:
                        if game is None:
                            reply = {"type": "error", "reason": "waiting_for_opponent"}
                        else:
                            reason = game.play_card(player_side, int(message["card_id"]), int(message["lane"]), str(message["slot"]).upper())

                            if reason:
                                reply = {"type": "error", "reason": reason}
                            else:
                                reply = None
                                send_boards()

                elif message.get("type") == "done":
                    with game_lock:
                        if game is None:
                            reply = {"type": "error", "reason": "waiting_for_opponent"}
                        else:
                            reason, events = game.done(player_side)

                            if reason:
                                reply = {"type": "error", "reason": reason}
                            else:
                                reply = None

                                if events is None:
                                    send_boards()
                                else:
                                    send_to_both({"type": "resolution", "events": events})
                                    send_boards()

                                    if game.winner:
                                        send_to_both({"type": "game_over", "winner": game.winner, "name": players[game.winner]["name"]})

                else:
                    reply = {"type": "error", "reason": "bad_request"}

            except (ValueError, KeyError, TypeError, AttributeError):
                reply = {"type": "error", "reason": "bad_request"}

            print(f"{addr} ({player_side}) sent {line!r} -> {reply or 'boards sent'}")

            if reply is not None:
                send_line(conn, reply)

            if push_boards:
                with game_lock:
                    send_boards()

    except (ConnectionResetError, BrokenPipeError):
        print(f"Lost Connection To {addr} Abruptly")

    finally:
        if player_name is not None:
            with peers_access:
                peers.pop(player_name, None)

        if player_side is not None:
            leave_game(player_side)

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