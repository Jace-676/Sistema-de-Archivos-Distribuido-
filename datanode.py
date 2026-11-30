# datanode.py  --  PC 2 y PC 3 (idéntico en ambas)
import socket, os, argparse, threading
from dfs_common import (send_msg, recv_msg, connect, get_local_ip,
                        NAMENODE_PORT, DATANODE_PORT)

STORAGE_DIR = "./storage_node"


def register_in_namenode(namenode_ip, my_ip):
    try:
        s = connect(namenode_ip, NAMENODE_PORT)
        send_msg(s, {"action": "register_node", "ip": my_ip})
        res = recv_msg(s)
        s.close()
        print(f"[REGISTRO] NameNode responde: {res.get('msg')}")
    except Exception as e:
        print(f"[ERROR] No se pudo conectar al NameNode ({namenode_ip}): {e}")
        raise SystemExit(1)


def replicate_to_peer(peer_ip, filename, content):
    """Reenvía una copia del archivo al otro DataNode. Devuelve True si salió bien."""
    try:
        s = connect(peer_ip, DATANODE_PORT)
        send_msg(s, {"action": "store", "filename": filename,
                     "data": content, "replicate_to": None})  # None evita replicar en bucle
        res = recv_msg(s)
        s.close()
        ok = res.get("status") == "OK"
        if ok:
            print(f"[REPLICACION] Copia enviada con éxito a {peer_ip}")
        return ok
    except Exception as e:
        print(f"[ERROR REPLICACION] Falló el envío a {peer_ip}: {e}")
        return False


def handle(conn, addr):
    try:
        req = recv_msg(conn)
        action = req.get("action")
        # basename evita que alguien use nombres como "../../algo"
        filename = os.path.basename(req.get("filename", ""))
        filepath = os.path.join(STORAGE_DIR, filename)

        if action == "store":
            content = req["data"]
            with open(filepath, "w", encoding="utf-8", newline="") as f:
                f.write(content)
            print(f"[GUARDADO] '{filename}' almacenado en disco (desde {addr[0]}).")
            replicated = False
            if req.get("replicate_to"):
                replicated = replicate_to_peer(req["replicate_to"], filename, content)
            send_msg(conn, {"status": "OK", "replicated": replicated})

        elif action == "retrieve":
            if os.path.exists(filepath):
                with open(filepath, "r", encoding="utf-8", newline="") as f:
                    content = f.read()
                print(f"[LECTURA] '{filename}' enviado a {addr[0]}.")
                send_msg(conn, {"status": "OK", "data": content})
            else:
                send_msg(conn, {"status": "ERROR", "msg": "Archivo no existe"})
        else:
            send_msg(conn, {"status": "ERROR", "msg": "Accion no soportada"})
    except Exception as e:
        print(f"[ERROR] Con {addr}: {e}")
    finally:
        conn.close()


def start_datanode(namenode_ip, my_ip):
    os.makedirs(STORAGE_DIR, exist_ok=True)
    register_in_namenode(namenode_ip, my_ip)
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("0.0.0.0", DATANODE_PORT))
    server.listen(5)
    print(f"[DATANODE] Escuchando en {my_ip}:{DATANODE_PORT}... (Ctrl+C para apagar)")
    while True:
        conn, addr = server.accept()
        threading.Thread(target=handle, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="DataNode del DFS")
    parser.add_argument("--namenode", required=True, help="IP de la PC 1 (NameNode)")
    parser.add_argument("--ip", help="IP propia (opcional; se detecta sola)")
    args = parser.parse_args()
    my_ip = args.ip or get_local_ip(args.namenode)
    start_datanode(args.namenode, my_ip)
