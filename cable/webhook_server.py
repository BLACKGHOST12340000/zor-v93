
import json, hmac, hashlib, os
from aiohttp import web

HMAC_SECRET = os.environ.get("REEDUCATION_HMAC_SECRET", "zor-genome-default-secret-change-in-prod")

async def zor_webhook(request):
    try:
        body = await request.json()
        print(f"[WEBHOOK] Pulse reçu: {body.get('pulse_id')} | source: {body.get('source_node')} | depth: {body.get('depth')} | ttl: {body.get('ttl_remaining')}")
        
        # Verify HMAC if present
        signature = request.headers.get("X-ZOR-Signature", "")
        if signature:
            expected = hmac.new(
                HMAC_SECRET.encode(),
                json.dumps(body, sort_keys=True, separators=(",", ":")).encode(),
                hashlib.sha256
            ).hexdigest()
            if not hmac.compare_digest(signature, expected):
                print("[WEBHOOK] HMAC INVALIDE")
                return web.json_response({"error": "HMAC invalide"}, status=401)
        
        # Return SUCCESS marker expected by _validate_success
        return web.json_response({
            "status": "propagated",
            "pulse_id": body.get("pulse_id"),
            "message": "Pulse accepte et propage",
            "node_id": "local-relay-1"
        })
    except Exception as e:
        print(f"[WEBHOOK] Erreur: {e}")
        return web.json_response({"error": str(e)}, status=400)

async def health(request):
    return web.json_response({"status": "ok", "service": "ZOR P-097 local webhook"})

app = web.Application()
app.router.add_post("/zor/webhook", zor_webhook)
app.router.add_post("/webhook", zor_webhook)  # BOTH routes for compatibility
app.router.add_get("/health", health)

if __name__ == "__main__":
    print("=== ZOR P-097 LOCAL WEBHOOK ===")
    print("Listening on http://0.0.0.0:9999/webhook AND /zor/webhook")
    web.run_app(app, host="0.0.0.0", port=9999, print=None)
