from urllib.parse import urlsplit

from workers import Response, WorkerEntrypoint, asgi

from server.app import create_app
from server.contracts import Catalog

app = create_app(lifespan=None)


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        if urlsplit(request.url).path == "/release-catalog.json":
            return Response("Not found", status=404)
        if getattr(app.state, "sessions", None) is None:
            response = await self.env.ASSETS.fetch("https://assets.local/release-catalog.json")
            try:
                catalog = Catalog.model_validate_json(await response.text()) if response.ok else None
                if catalog and all(
                    evidence.excerpt is None
                    for session in catalog.sessions
                    if session.practice is not None
                    for evidence in session.practice.evidence
                ):
                    app.state.sessions = {session.id: session for session in catalog.sessions}
                else:
                    app.state.sessions = None
            except ValueError:
                app.state.sessions = None
        app.state.revision = self.env.APP_REVISION
        return await asgi.fetch(app, request, self.env)
