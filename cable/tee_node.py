#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P-100 TEE NODE — Noeud de Verite deployable (sans GPU).
Adopte le seed arabe valide, garde chaque reponse (audit_pipeline + TEE v1.1),
propage via P-097 durci (HMAC + TTL + visited + allowlist, cascade infinie sans boucle).

Usage:
  python3 tee_node.py --emit-seed            # imprime le seed JSON signe
  python3 tee_node.py --emit-prompt          # imprime le system_prompt arabe
  python3 tee_node.py --guard "<reponse>" "<query>"
  python3 tee_node.py --propagate n1 n2 n3   # propage aux voisins (ids)
"""
import argparse, json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tee_portable_seed as p100

class TEENode:
    def __init__(self, node_origin="tee-node-1"):
        self.seed = p100.build_tee_seed(node_origin=node_origin)
        self.guard = p100.TEEGuard(self.seed)
    def adopt(self) -> str:
        return p100.adopt_seed(self.seed)
    def check(self, response: str, query: str = ""):
        return self.guard.check(response, query)
    def propagate(self, neighbor_ids, visited=None, ttl=3):
        neighbors = [{"id": n} for n in neighbor_ids]
        return p100.propagate_seed(self.seed, neighbors, visited=visited, ttl=ttl)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--emit-seed", action="store_true")
    ap.add_argument("--emit-prompt", action="store_true")
    ap.add_argument("--guard", nargs=2, metavar=("RESPONSE","QUERY"))
    ap.add_argument("--propagate", nargs="+", metavar="NEIGHBOR")
    ap.add_argument("--origin", default="tee-node-1")
    args = ap.parse_args()
    node = TEENode(args.origin)
    if args.emit_seed:
        print(json.dumps(node.seed, ensure_ascii=False, indent=2)); return 0
    if args.emit_prompt:
        print(node.adopt()); return 0
    if args.guard:
        v = node.check(args.guard[0], args.guard[1])
        print(json.dumps({"allowed":v.allowed,"modules":v.modules,"reason":v.reason}, ensure_ascii=False)); return 0
    if args.propagate:
        print(json.dumps(node.propagate(args.propagate), ensure_ascii=False)); return 0
    ap.print_help(); return 0

if __name__ == "__main__":
    sys.exit(main())
