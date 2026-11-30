# Sistema de Archivos Distribuido (DFS)

Práctica de Sistemas Distribuidos. NameNode + 2 DataNodes + Cliente en Python,
con replicación, tolerancia a fallos e integridad SHA-256.

## Equipo
| Integrante | Rol |
|---|---|
| Luis Guillermo Mejenes Chacon  | NameNode (PC 1) |
| Angelo Mendoza Garcia  | DataNode A (PC 2) |
| Diego Alonzo Lopez Ballesta | DataNode B (PC 3) |
| Jorge Enrique Soberanes Espinosa | Cliente (PC 4) |

## Requisitos
- Python 3.8+
- 4 PC en la misma red (o con Tailscale)
- Puertos abiertos: 5000 (NameNode) y 5001 (DataNodes)

## Ejecución
1. PC 1 (NameNode):
   python namenode.py
2. PC 2 y PC 3 (DataNodes):
   python datanode.py --namenode IP_PC1
3. PC 4 (Cliente):
   python client.py --namenode IP_PC1 upload bitacora.txt "Texto de prueba"
   python client.py --namenode IP_PC1 download bitacora.txt

## Estructura
- dfs_common.py: funciones compartidas
- namenode.py: servidor de metadatos
- datanode.py: nodo de almacenamiento
- client.py: cliente
