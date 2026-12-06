import json
import socket
import sys
import threading

import pygame

from game_window import WIDTH, HEIGHT, load_fonts, load_background, draw_frame, click_request

SERVER_HOST = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
SERVER_PORT = 12000
LISTENING_PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 0
PLAYER_NAME = sys.argv[3] if len(sys.argv) > 3 else None

finished = threading.Event()
state = None
result = None
log = []

def send_line(conn, message):
    conn.sendall((json.dumps(message) + "\n").encode("utf-8"))

def add_log(text):
    log.append(text)

def handle_peer(conn, addr):
    reader = conn.makefile("r", encoding = "utf-8")

    try:
        line = reader.readline()

        if line:
            message = json.loads(line)
            add_log(f"[Peer {message['from']}]: {message['text']}")

    except (ValueError, KeyError, TypeError, ConnectionResetError):
        add_log(f"Couldn't Decipher Message Sent From {addr}")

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
        add_log("Use: chat name message")
        return

    target = parts[1]
    words = parts[2]

    if target not in known_peers:
        add_log(f"Can't Find Anyone Named: {target}, Enter The Word peers First")
        return

    ip, port = known_peers[target]
    chat_message = {"from": PLAYER_NAME, "text": words}

    try:
        with socket.create_connection((ip, port), timeout = 5) as peer_conn:
            send_line(peer_conn, chat_message)
        add_log(f"Message Sent To {target}")
    except OSError:
        add_log(f"Couldn't Reach {target}, They May Have Left")

def describe(event, me):
    mine = event["side"] == me
    owner = "Your" if mine else "Their"
    foe = "Their" if mine else "Your"
    kind = event["event"]

    if kind == "attack":
        extra = f" ({event['absorbed']} Absorbed By Shield)" if event["absorbed"] else ""
        return f"{owner} {event['attacker_type']} Hit {foe} {event['target_type']} For {event['damage']}{extra}"

    if kind == "direct_hit":
        victim = "You" if event["player"] == me else "Them"
        return f"{owner} {event['attacker_type']} Hit {victim} Directly For {event['damage']} (HP Left: {max(0, event['hp'])})"

    if kind == "card_died":
        word = "Used Up And Went Back To The Deck" if event["reason"] == "spent" else "Was Defeated"
        return f"{owner} {event['type']} {word}"

    if kind == "shield":
        return f"{owner} {event['by_type']} Shielded {event['target_type']}"

    if kind == "buff":
        return f"{owner} {event['by_type']} Boosted {event['target_type']}'s Attack By {event['amount']}"

    if kind == "heal":
        return f"{owner} {event['by_type']} Healed {event['target_type']} For {event['amount']}"

    if kind == "idle":
        return f"{owner} {event['type']} Did Nothing"

    return str(event)

def run_command(text, sock, known_peers):
    text = text.strip()

    if text == "peers":
        send_line(sock, {"type": "peers"})
    elif text == "done":
        send_line(sock, {"type": "done"})
    elif text.startswith("chat "):
        whisper(text, known_peers)
    else:
        add_log("Commands: peers | chat name message")

def listen_to_server(reader, my_side, known_peers):
    global state, result

    try:
        while True:
            line = reader.readline()

            if not line:
                add_log("Server Closed Connection")
                break

            reply = json.loads(line)

            if reply.get("type") == "board":
                state = reply

            elif reply.get("type") == "resolution":
                add_log("--- Battle ---")
                for event in reply["events"]:
                    add_log(describe(event, my_side))

            elif reply.get("type") == "peers":
                known_peers.clear()

                if not reply["list"]:
                    add_log("No Other Players Online Right Now")
                else:
                    for peer in reply["list"]:
                        known_peers[peer["name"]] = (peer["ip"], peer["port"])
                        add_log(f"{peer['name']} at {peer['ip']}:{peer['port']}")

            elif reply.get("type") == "game_over":
                if reply.get("reason") == "opponent_left":
                    result = "OPPONENT LEFT, YOU WIN"
                elif reply["winner"] == my_side:
                    result = "YOU WIN"
                else:
                    result = "YOU LOSE"
                break

            else:
                add_log(f"Server Error: {reply.get('reason')}")

    except (ValueError, KeyError, OSError):
        add_log("Lost Connection To Server")

    finally:
        finished.set()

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
        sock.settimeout(None)

        thread = threading.Thread(target = listen_to_server, args = (reader, reply["side"], known_peers), daemon = True)
        thread.start()

        pygame.init()
        screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(f"Card Game - {PLAYER_NAME}")
        fonts = load_fonts()
        background = load_background()

        selected = None
        typed = ""
        clock = pygame.time.Clock()
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    request, selected = click_request(event.pos, state, selected, result is not None)

                    if request:
                        send_line(sock, request)

                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        run_command(typed, sock, known_peers)
                        typed = ""
                    elif event.key == pygame.K_BACKSPACE:
                        typed = typed[:-1]
                    elif event.key == pygame.K_ESCAPE:
                        typed = ""
                    elif event.unicode and event.unicode.isprintable():
                        typed += event.unicode

            current = state

            if selected is not None and (current is None or selected not in [c["id"] for c in current["hand"]]):
                selected = None

            draw_frame(screen, fonts, background, current, selected, typed, log, result, finished.is_set())
            pygame.display.flip()
            clock.tick(30)

    except socket.timeout:
        print("No Reply Within 5 Seconds -- Is The Server Running?")

    except (ConnectionResetError, BrokenPipeError):
        print("Lost Connection To Server")

    except (KeyboardInterrupt, EOFError):
        print("\nIs Leaving The Game, Peace Bro")

    finally:
        pygame.quit()
        peer_sock.close()
        sock.close()

if __name__ == "__main__":
    main()