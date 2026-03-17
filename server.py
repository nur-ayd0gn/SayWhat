import socket
import threading
import json

class ChatServer:
    def __init__(self, host='127.0.0.1', port=12345):
        self.host = host
        self.port = port
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        self.clients = {}  # {client_socket: username}
        print(f"Server started on {self.host}:{self.port}")

    def broadcast(self, message, sender_socket=None):
        for client in self.clients:
            try:
                if client != sender_socket:  # Mesajı gönderen hariç diğerlerine gönder
                    client.send(message.encode('utf-8'))
            except Exception as e:
                print(f"Error broadcasting message: {e}")
                self.remove_client(client)

    def broadcast_user_list(self):
        user_list = list(self.clients.values())
        message = json.dumps({"type": "user_list", "users": user_list})
        for client in self.clients:
            try:
                client.send(message.encode('utf-8'))
            except Exception as e:
                print(f"Error broadcasting user list: {e}")
                self.remove_client(client)

    def remove_client(self, client_socket):
        if client_socket in self.clients:
            username = self.clients[client_socket]
            del self.clients[client_socket]
            print(f"User {username} disconnected")
            self.broadcast_user_list()

    def handle_client(self, client_socket, address):
        try:
            # İlk mesaj olarak kullanıcı adını al
            username = client_socket.recv(1024).decode('utf-8')
            self.clients[client_socket] = username
            print(f"New connection from {address} - Username: {username}")
            
            # Yeni kullanıcıyı diğerlerine bildir
            welcome_message = f"{username} sohbete katıldı!"
            self.broadcast(welcome_message, client_socket)
            
            # Güncel kullanıcı listesini tüm istemcilere gönder
            self.broadcast_user_list()

            while True:
                try:
                    message = client_socket.recv(1024).decode('utf-8')
                    if message:
                        print(f"Received message from {username}: {message}")
                        self.broadcast(f"{username}: {message}", client_socket)
                except Exception as e:
                    print(f"Error handling client {username}: {e}")
                    break
        except Exception as e:
            print(f"Error in handle_client: {e}")
        finally:
            self.remove_client(client_socket)
            client_socket.close()

    def start(self):
        while True:
            try:
                client_socket, address = self.server_socket.accept()
                client_thread = threading.Thread(target=self.handle_client, args=(client_socket, address))
                client_thread.daemon = True
                client_thread.start()
            except Exception as e:
                print(f"Error accepting connection: {e}")

if __name__ == "__main__":
    server = ChatServer()
    server.start() 