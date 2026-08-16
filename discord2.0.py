import socket
import threading

# Server-Konfiguration
HOST = '0.0.0.0'  # Auf allen Schnittstellen lauschen
TCP_PORT = 9000   # Text-Chat Port
UDP_PORT = 9001   # Voice-Audio Port

# TCP-Server für Text & Verbindungs-Handshake
tcp_server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
tcp_server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
tcp_server.bind((HOST, TCP_PORT))
tcp_server.listen()

# UDP-Server für Sprachdaten
udp_server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
udp_server.bind((HOST, UDP_PORT))

clients = {}       # {tcp_socket: username}
udp_clients = set() # {(ip, port)} der Voice-Teilnehmer

def broadcast_text(message, sender_socket=None):
    """Sendet Nachricht an alle verbundenen User."""
    for client_socket in list(clients.keys()):
        if client_socket != sender_socket:
            try:
                client_socket.send(message.encode('utf-8'))
            except:
                pass

def update_user_list():
    """Aktualisiert die User-Liste bei allen Clients."""
    usernames = list(clients.values())
    msg = f"/USERLIST:{','.join(usernames)}"
    broadcast_text(msg)

def handle_client(client_socket, address):
    """Verwaltet eine TCP-Verbindung."""
    username = "Unbekannt"
    try:
        username = client_socket.recv(1024).decode('utf-8').strip()
        if not username:
            username = f"User_{address[1]}"
        
        clients[client_socket] = username
        print(f"[+] {username} hat sich verbunden ({address[0]})")

        broadcast_text(f"*** {username} hat den Raum betreten ***")
        update_user_list()

        while True:
            msg = client_socket.recv(1024).decode('utf-8')
            if not msg:
                break
            broadcast_text(f"{username}: {msg}", client_socket)

    except ConnectionResetError:
        pass
    except Exception as e:
        print(f"[Fehler] {username}: {e}")
    finally:
        if client_socket in clients:
            del clients[client_socket]
        client_socket.close()
        print(f"[-] {username} getrennt.")
        broadcast_text(f"*** {username} hat den Raum verlassen ***")
        update_user_list()

def udp_voice_relay():
    """Nimmt Sprachdaten entgegen und verteilt sie."""
    print(f"[*] Voice Relay aktiv auf UDP Port {UDP_PORT}")
    while True:
        try:
            data, addr = udp_server.recvfrom(2048)
            if addr not in udp_clients:
                udp_clients.add(addr)
            
            for client_addr in list(udp_clients):
                if client_addr != addr:
                    try:
                        udp_server.sendto(data, client_addr)
                    except Exception:
                        udp_clients.remove(client_addr)
        except Exception as e:
            print(f"[UDP Fehler] {e}")
            break

print("==========================================")
print("   PYTHON VOICE & CHAT SERVER GESTARTET   ")
print("==========================================")
print(f"[*] TCP Text-Port : {TCP_PORT}")
print(f"[*] UDP Voice-Port: {UDP_PORT}")
print("[*] Warte auf Verbindungen...\n")

threading.Thread(target=udp_voice_relay, daemon=True).start()

while True:
    try:
        client_sock, addr = tcp_server.accept()
        threading.Thread(target=handle_client, args=(client_sock, addr), daemon=True).start()
    except KeyboardInterrupt:
        print("\n[!] Server wird beendet...")
        break

tcp_server.close()
udp_server.close()