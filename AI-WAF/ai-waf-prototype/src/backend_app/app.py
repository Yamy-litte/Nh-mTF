from pathlib import Path

from fastapi import FastAPI, Form, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse


app = FastAPI(title="Protected Backend Lab App (Demo Target)", version="1.0.0")


@app.get("/")
async def index():
    html_path = Path(__file__).parent / "templates" / "victim_shop.html"
    return HTMLResponse(content=html_path.read_text(encoding="utf-8"))


@app.post("/login")
async def login(request: Request):
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        data = await request.json()
        username = data.get("username", "unknown")
    else:
        form = await request.form()
        username = form.get("username", "unknown")

    return JSONResponse(
        status_code=200,
        content={
            "endpoint": "/login",
            "status": "processed_by_backend",
            "message": f"Authentication request received for user '{username}'",
        },
    )


@app.get("/search")
async def search(q: str = Query(default="")):
    return JSONResponse(
        status_code=200,
        content={
            "endpoint": "/search",
            "status": "processed_by_backend",
            "query_received": q,
            "results_count": 3,
        },
    )


@app.post("/profile")
async def update_profile(request: Request):
    body_bytes = await request.body()
    return JSONResponse(
        status_code=200,
        content={
            "endpoint": "/profile",
            "status": "profile_updated",
            "payload_length": len(body_bytes),
        },
    )


@app.get("/view")
async def view_file(file: str = Query(default="readme.txt")):
    return JSONResponse(
        status_code=200,
        content={
            "endpoint": "/view",
            "status": "file_rendered",
            "requested_file": file,
        },
    )
