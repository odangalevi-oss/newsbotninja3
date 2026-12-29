"""Cloudflare Workers entrypoint for NewsBot Ninja."""
import os

# Set before the Flask app is imported to disable local SQLite/VAPID startup.
os.environ["NEWSBOT_CLOUDFLARE"] = "1"

from workers import WorkerEntrypoint, Response, asgi
from asgiref.wsgi import WsgiToAsgi
from newsbotninja.app import app, configure_cloudflare, init_db

# Flask is WSGI; adapt it to ASGI so async Flask views can await Web Crypto
# without Flask trying to start a nested event loop through AsyncToSync.
asgi_app = WsgiToAsgi(app)

_database_initialized = False


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        global _database_initialized
        try:
            configure_cloudflare(self.env)
            if not _database_initialized:
                init_db()
                _database_initialized = True
        except Exception as exc:
            print("[NewsBot Ninja startup] " + str(exc))
            return Response(
                "NewsBot Ninja is not configured yet. Check Worker secrets and logs.",
                status=503,
                headers={"content-type": "text/plain; charset=utf-8"},
            )

        return await asgi.fetch(asgi_app, request, self.env)
