#!/usr/bin/env python3
import asyncio, json, time
from pathlib import Path
import aiohttp
from p097_cascade_propagation import create_epidemic_engine, NODE_PROFILES

async def main():
    state=Path('cascade_state.json')
    if state.exists(): state.unlink()
    engine=create_epidemic_engine(hmac_secret='zor-genome-default-secret-change-in-prod', max_global_ttl=3)
    print('NODES', sorted(NODE_PROFILES.keys()))
    async with aiohttp.ClientSession() as session:
        for i,node in enumerate(['default','zor-backup','zor-relay-1','zor-relay-2','zor-relay-3','zor-relay-4','zor-relay-5'],1):
            st=await engine.diffuse_epidemic(node, 9000+i, session=session, max_ttl=3)
            print(node, 'pulse', st.pulse_id, 'total', st.total_propagations, 'ok', st.successful, 'depth', st.max_depth_reached, 'visited', sorted(st.visited_nodes))
    print('FINAL_STATE', json.loads(Path('cascade_state.json').read_text()) if Path('cascade_state.json').exists() else {})

if __name__=='__main__': asyncio.run(main())
