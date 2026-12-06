import json
import socket
import sys
import threading

SERVER_HOST = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
SERVER_PORT = 12000
LISTENING_PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 0
PLAYER_NAME = sys.argv[3] if len(sys.argv) > 3 else None

finished = threading.Event()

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

def card_text(card):
    if card is None:
        return "(empty)"

    shield = f" +{card['shield']}shield" if card["shield"] else ""
    return f"{card['type']}#{card['id']} {card['hp']}/{card['max_hp']}hp {card['ap']}ap{shield}"

def lane_text(cards, lane):
    return "A: " + card_text(cards.get((lane, "A"))).ljust(38) + "B: " + card_text(cards.get((lane, "B")))

def show_board(state):
    me = state["you"]
    them = "right" if me == "left" else "left"

    mine = {(c["lane"], c["slot"]): c for c in state[me]}
    theirs = {(c["lane"], c["slot"]): c for c in state[them]}

    whose = "YOUR TURN" if state["turn"] == me else "Opponent Is Playing"
    first = "You Go First" if state["first"] == me else "They Go First"

    print(f"\n=== Round {state['round']} | HP: You {state['hp'][me]}  Them {state['hp'][them]} | {first} | {whose} ===")

    for lane in (1, 2, 3, 4):
        print(f"Lane {lane}")
        print("  YOU   " + lane_text(mine, lane))
        print("  THEM  " + lane_text(theirs, lane))

    print("Your Hand: " + (" | ".join(card_text(c) for c in state["hand"]) or "(empty)"))

    if state["turn"] == me:
        print("Commands: play <card id> <lane> <A or B>  |  done  |  peers  |  chat name message")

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
        return f"{owner} {event['attacker_type']} Hit {victim} Directly For {event['damage']} (HP Left: {event['hp']})"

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

def listen_to_server(reader, my_side, known_peers):
    try:
        while True:
            line = reader.readline()

            if not line:
                print("\nServer Closed Connection (Press Enter To Quit)")
                break

            reply = json.loads(line)

            if reply.get("type") == "board":
                show_board(reply)

            elif reply.get("type") == "resolution":
                print("\n--- Battle ---")
                for event in reply["events"]:
                    print("  " + describe(event, my_side))

            elif reply.get("type") == "peers":
                known_peers.clear()

                if not reply["list"]:
                    print("\nNo Other Players Online Right Now")
                else:
                    for peer in reply["list"]:
                        known_peers[peer["name"]] = (peer["ip"], peer["port"])
                        print(f"  {peer['name']} at {peer['ip']}:{peer['port']}")

            elif reply.get("type") == "game_over":
                if reply.get("reason") == "opponent_left":
                    print("\nYour Opponent Left, You Win By Default (Press Enter To Quit)")
                elif reply["winner"] == my_side:
                    print("\n*** YOU WIN *** (Press Enter To Quit)")
                else:
                    print("\n*** YOU LOSE *** (Press Enter To Quit)")
                break

            else:
                print(f"\nSERVER ERROR: {reply.get('reason')}")

    except (ValueError, KeyError, OSError):
        print("\nLost Connection To Server (Press Enter To Quit)")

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

        while not finished.is_set():
            text = input("> ")

            if finished.is_set() or not text.strip():
                break

            if text.startswith("chat "):
                whisper(text, known_peers)
                continue

            if text.strip() == "peers":
                request = {"type": "peers"}

            elif text.strip() == "done":
                request = {"type": "done"}

            elif text.startswith("play "):
                try:
                    _, card_id, lane, slot = text.split()
                    request = {"type": "play_card", "card_id": int(card_id), "lane": int(lane), "slot": slot.upper()}
                except ValueError:
                    print("Use: play <card id> <lane 1-4> <A or B>  (Example: play 12 2 A)")
                    continue

            else:
                print("Commands: play <card id> <lane> <A or B>  |  done  |  peers  |  chat name message")
                continue

            send_line(sock, request)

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