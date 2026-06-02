from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
import uuid
import os
import json
import datetime

app = FastAPI()

templates = Jinja2Templates(directory="templates")

QUEUE_DIR = "queue"

os.makedirs(QUEUE_DIR, exist_ok=True)


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    return templates.TemplateResponse("webhook.html", {"request": request})


@app.post("/run-pipeline")
def run(repo_url: str = Query(...)):
    try:
        pipeline_id = str(uuid.uuid4())[:8]
        repo_name = repo_url.split("/")[-1].replace(".git", "")
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

        job_data = {
            "pipeline_id": pipeline_id,
            "repo_url": repo_url,
            "repo_name": repo_name,
            "timestamp": timestamp,
        }

        job_file = os.path.join(QUEUE_DIR, f"{pipeline_id}.json")
        with open(job_file, "w") as f:
            json.dump(job_data, f)

        return {
            "success": True,
            "pipeline_id": pipeline_id,
            "repo_name": repo_name,
            "message": "Pipeline queued successfully",
        }

    except Exception as e:
        return {"success": False, "error": str(e)}
