from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import os

from agent import run_command

app = FastAPI(title="ROCKET PC")


class Command(BaseModel):
    text: str


@app.post("/api/command")
def command(cmd: Command):
    return run_command(cmd.text)


@app.get("/", response_class=HTMLResponse)
def index():
    path = os.path.join(os.path.dirname(__file__), "static", "index.html")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
