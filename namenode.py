# namenode.py  --  SOLO PC 1
import socket, threading
from dfs_common import send_msg, recv_msg, get_local_ip, NAMENODE_PORT

METADATA_DB = {}        # { "archivo.txt": {"hash": "...", "nodes": ["ip1", "ip2"]} }
ACTIVE_DATANODES = []   # IPs de DataNodes registrados
LOCK = threading.Lock() # evita errores si dos clientes llegan a la vez


def handle_client(conn, addr):
    try:
        req = recv_msg(conn)
        action = req.get("action")

        if action == "register_node":
            # Si el nodo no manda su IP, usamos la que vemos en la conexión
            node_ip = req.get("ip") or addr[0]
            with LOCK:
                if node_ip not in ACTIVE_DATANODES:
                    ACTIVE_DATANODES.append(node_ip)
                activos = list(ACTIVE_DATANODES)
            print(f"[REGISTRO] DataNode {node_ip} registrado. Activos: {activos}")
            res = {"status": "OK", "msg": f"DataNode {node_ip} registrado"}

        elif action == "register_file":
            with LOCK:
                nodos = list(ACTIVE_DATANODES)
                METADATA_DB[req["filename"]] = {"hash": req["hash"], "nodes": nodos}
            print(f"[METADATOS] '{req['filename']}' -> nodos {nodos}")
            res = {"status": "OK", "nodes": nodos}

        elif action == "lookup":
            with LOCK:
                info = METADATA_DB.get(req["filename"])
            if info:
                res = {"status": "OK", "info": info}
            else:
                res = {"status": "ERROR", "msg": "Archivo no encontrado"}

        else:
            res = {"status": "ERROR", "msg": "Accion no soportada"}

        send_msg(conn, res)
    except Exception as e:
        print(f"[ERROR] Con {addr}: {e}")
    finally:
        conn.close()


def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("0.0.0.0", NAMENODE_PORT))  # 0.0.0.0 = escuchar en todas las interfaces
    server.listen(10)
    print(f"[NAMENODE] Activo en puerto {NAMENODE_PORT}.")
    print(f"[NAMENODE] Su IP probable es: {get_local_ip()}  <-- compártanla con el equipo")
    print("[NAMENODE] Esperando nodos y clientes...")
    while True:
        conn, addr = server.accept()
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    start_server()
