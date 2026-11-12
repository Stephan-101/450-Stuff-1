import socket

SERVER_HOST = "127.0.0.1"
SERVER_PORT = 9999

def main():
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.settimeout(5)

server_addr = (SERVER_HOST, SERVER_PORT)

print(f"Sending to {SERVER_HOST}:{SERVER_PORT}")

while True:
message = input("Type a message (blank to quit): ")

if not message:
break

sock.sendto(message.encode("utf-8"), server_addr)

try:
data, _ = sock.recvfrom(1024)
print(f"Echoed back: {data.decode('utf-8')}")
except socket.timeout:
print("No reply within 5 seconds.")

sock.close()

if __name__ == "__main__":
main()