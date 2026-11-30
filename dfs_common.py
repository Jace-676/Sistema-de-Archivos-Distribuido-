# dfs_common.py  --  COPIAR EN LAS 4 PCs
import socket, json, struct, hashlib

NAMENODE_PORT = 5000
DATANODE_PORT = 5001


def send_msg(sock, obj):
    """Envía un diccionario como JSON, precedido por 4 bytes con su longitud."""
    data = json.dumps(obj).encode("utf-8")
    sock.sendall(struct.pack(">I", len(data)) + data)


def recv_exact(sock, n):
    """Lee exactamente n bytes (recv normal puede devolver menos)."""
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("Conexión cerrada antes de tiempo")
        buf += chunk
    return buf


def recv_msg(sock):
    """Recibe un mensaje completo enviado con send_msg."""
    header = recv_exact(sock, 4)
    (length,) = struct.unpack(">I", header)
    return json.loads(recv_exact(sock, length).decode("utf-8"))


def connect(ip, port, timeout=3):
    """Abre una conexión TCP con tiempo límite (para detectar nodos caídos)."""
    return socket.create_connection((ip, port), timeout=timeout)


def get_sha256(text):
    """Huella digital SHA-256 de un texto."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def get_local_ip(target="10.255.255.255"):
    """Detecta la IP propia usada para llegar a 'target' (no envía datos)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((target, 1))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()
