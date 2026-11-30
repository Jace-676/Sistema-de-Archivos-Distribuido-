# client.py  --  SOLO PC 4
import argparse, os
from dfs_common import (send_msg, recv_msg, connect, get_sha256,
                        NAMENODE_PORT, DATANODE_PORT)


def upload(namenode_ip, filename, content):
    file_hash = get_sha256(content)

    # 1. Registrar el archivo en el NameNode y obtener la lista de DataNodes
    s = connect(namenode_ip, NAMENODE_PORT)
    send_msg(s, {"action": "register_file", "filename": filename, "hash": file_hash})
    res = recv_msg(s)
    s.close()

    if res["status"] != "OK" or not res["nodes"]:
        print("[ERROR] No hay DataNodes activos registrados en el NameNode.")
        return
    nodes = res["nodes"]
    print(f"[INFO] Hash SHA-256: {file_hash}")

    # 2. Enviar al primer DataNode que responda; él replica al siguiente
    for primary in nodes:
        otros = [n for n in nodes if n != primary]
        secondary = otros[0] if otros else None
        try:
            ds = connect(primary, DATANODE_PORT)
            send_msg(ds, {"action": "store", "filename": filename,
                          "data": content, "replicate_to": secondary})
            d_res = recv_msg(ds)
            ds.close()
            if d_res["status"] == "OK":
                if d_res.get("replicated"):
                    print(f"[EXITO] '{filename}' subido a {primary} y replicado a {secondary}.")
                else:
                    print(f"[AVISO] '{filename}' subido a {primary} pero SIN réplica.")
                return
        except Exception as e:
            print(f"[AVISO] {primary} no responde ({e}). Probando el siguiente...")
    print("[ERROR] Ningún DataNode aceptó el archivo.")


def download(namenode_ip, filename):
    # 1. Preguntar al NameNode dónde está el archivo y cuál es su hash
    s = connect(namenode_ip, NAMENODE_PORT)
    send_msg(s, {"action": "lookup", "filename": filename})
    res = recv_msg(s)
    s.close()

    if res["status"] != "OK":
        print(f"[ERROR] {res.get('msg')}")
        return
    nodes = res["info"]["nodes"]
    expected_hash = res["info"]["hash"]

    # 2. Probar cada DataNode hasta obtener el archivo con hash válido
    for node_ip in nodes:
        try:
            print(f"[INFO] Intentando descargar desde {node_ip}...")
            ds = connect(node_ip, DATANODE_PORT)
            send_msg(ds, {"action": "retrieve", "filename": filename})
            d_res = recv_msg(ds)
            ds.close()

            if d_res["status"] == "OK":
                content = d_res["data"]
                if get_sha256(content) == expected_hash:
                    print(f"[CORRECTO] Descargado desde {node_ip} (SHA-256 validado):")
                    print(f"\n--- CONTENIDO ---\n{content}\n-----------------")
                    return
                else:
                    print(f"[ALERTA] Hash incorrecto en {node_ip}. Probando otro nodo...")
            else:
                print(f"[AVISO] {node_ip} respondió: {d_res.get('msg')}")
        except Exception as e:
            print(f"[FALLO] {node_ip} no disponible ({type(e).__name__}). Pasando al siguiente nodo...")

    print("[ERROR] No se pudo recuperar el archivo desde ningún DataNode.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Cliente DFS")
    parser.add_argument("--namenode", default=os.environ.get("DFS_NAMENODE"),
                        help="IP de la PC 1 (NameNode)")
    parser.add_argument("action", choices=["upload", "download"])
    parser.add_argument("filename")
    parser.add_argument("content", nargs="?", help="Texto del archivo (solo upload)")
    args = parser.parse_args()

    if not args.namenode:
        parser.error("Indica la IP del NameNode con --namenode")
    if args.action == "upload":
        if args.content is None:
            parser.error("upload necesita el contenido entre comillas")
        upload(args.namenode, args.filename, args.content)
    else:
        download(args.namenode, args.filename)
