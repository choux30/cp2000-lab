"""FastAPI server. Start with python -m uvicorn main:app --no-access-log."""
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from planner import ModelError
from service import HEADERS, LIVE, LOCK, STATIC, WEB, benchmarks, catalog, live_answer, validate
from engine import explain

app = FastAPI(title="CP2000 Lab", version="1.0", docs_url=None, redoc_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])


@app.middleware("http")
async def headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.update(HEADERS)
    return response


@app.get("/health")
def health():
    return {"ok": True, "live_enabled": LIVE}


@app.get("/api/catalog")
def cases():
    return catalog(LIVE)


@app.get("/api/evaluation/{split}")
def evaluation(split: str):
    try:
        return benchmarks(split)
    except KeyError:
        raise HTTPException(404, "Unknown split.") from None


@app.get("/api/explain/{case}")
@app.get("/api/explain/{case}/{question}")
def read(case: str, question: str = ""):
    try:
        validate(case, question)
        return explain(case, followup=question or None)
    except KeyError:
        raise HTTPException(404, "Unknown example or question.") from None


@app.post("/api/live/{case}")
@app.post("/api/live/{case}/{question}")
def live(request: Request, case: str, question: str = ""):
    # Require a same-origin user action. Do not expose a paid GET endpoint.
    if (not LIVE or request.headers.get("Origin") != str(request.base_url).rstrip("/")
            or request.headers.get("X-Lab-Action") != "run"):
        raise HTTPException(403, "Live mode is disabled or the request is not local.")
    try:
        validate(case, question)
        with LOCK:
            cached = live_answer.cache_info().hits
            result = live_answer(case, question or None)
            return {**result, "cached": live_answer.cache_info().hits > cached}
    except KeyError:
        raise HTTPException(404, "Unknown example or question.") from None
    except ModelError as exc:
        raise HTTPException(502, str(exc)) from None


@app.get("/", include_in_schema=False)
@app.get("/{asset}", include_in_schema=False)
def static(asset: str = ""):
    path = "/" + asset
    if path not in STATIC:
        raise HTTPException(404)
    return FileResponse(WEB / STATIC[path])
