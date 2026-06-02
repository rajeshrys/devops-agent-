from fastapi import FastAPI, Request, Query
from fastapi.responses import HTMLResponse, PlainTextResponse, FileResponse
from fastapi import WebSocket
import os
import datetime
import json
import subprocess
import asyncio
import uuid

# IST Timezone (UTC+5:30)
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

def get_ist_now():
    """Get current time in IST timezone."""
    return datetime.datetime.now(IST)

def get_timestamp_id():
    """File-safe timestamp for pipeline IDs."""
    return get_ist_now().strftime("%Y%m%d_%H%M%S")

def get_timestamp_display():
    """Human-readable timestamp for logs/display."""
    return get_ist_now().strftime("%d-%b-%Y %I:%M:%S %p IST")

app = FastAPI()

LOG_DIR = "logs"
STATUS_DIR = "status"
QUEUE_DIR = "queue"

os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(STATUS_DIR, exist_ok=True)
os.makedirs(QUEUE_DIR, exist_ok=True)


@app.get("/")
def home():
    return {"message": "DevOps Agent Running"}


@app.get("/dashboard")
async def dashboard():
    return FileResponse("templates/dashboard.html")


@app.get("/webhook")
def webhook_ui():
    return FileResponse("templates/webhook.html")


@app.post("/run-pipeline")
def run_pipeline_endpoint(repo_url: str = Query(...)):
    try:
        pipeline_id = str(uuid.uuid4())[:8]
        repo_name = repo_url.split("/")[-1].replace(".git", "")
        timestamp = get_timestamp_id()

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


@app.get("/api/pipelines")
def api_pipelines():
    """JSON API for the dashboard to fetch pipeline data."""
    import sqlite3

    pipelines = []

    # First, get completed pipelines from database
    try:
        conn = sqlite3.connect("pipelines.db")
        c = conn.cursor()
        c.execute("""
        SELECT pipeline_id, repo_name, status, start_time, end_time
        FROM pipelines
        ORDER BY id DESC
        LIMIT 50
        """)
        for row in c.fetchall():
            pipelines.append({
                "pipeline_id": row[0],
                "repo_name": row[1],
                "status": row[2],
                "start_time": row[3],
                "end_time": row[4],
            })
        conn.close()
    except Exception:
        pass

    # Also check status files for currently running pipelines
    try:
        for f in os.listdir(STATUS_DIR):
            if f.endswith(".status"):
                pid = f.replace(".status", "")
                # Skip if already in DB results
                if any(p["pipeline_id"] == pid for p in pipelines):
                    continue
                with open(os.path.join(STATUS_DIR, f)) as sf:
                    status = sf.read().strip()
                repo_name = pid.split("_")[0] if "_" in pid else pid
                pipelines.append({
                    "pipeline_id": pid,
                    "repo_name": repo_name,
                    "status": status,
                    "start_time": "",
                    "end_time": "",
                })
    except Exception:
        pass

    return pipelines


@app.get("/webhook/payload")
def get_payload():
    try:
        with open("payload.txt") as f:
            return PlainTextResponse(f.read())
    except Exception:
        return PlainTextResponse("No payload yet")


@app.get("/webhook/logs")
def get_logs():
    try:
        with open("webhook.log") as f:
            return PlainTextResponse(f.read())
    except Exception:
        return PlainTextResponse("No logs yet")


@app.post("/webhook")
async def webhook(request: Request):
    payload = await request.json()
    repo_url = payload["repository"]["clone_url"]
    repo_name = payload["repository"]["name"]
    timestamp = get_timestamp_id()
    pipeline_id = f"{repo_name}_{timestamp}"

    job_data = {
        "pipeline_id": pipeline_id,
        "repo_url": repo_url,
        "repo_name": repo_name,
        "timestamp": timestamp,
    }

    job_file = os.path.join(QUEUE_DIR, f"{pipeline_id}.json")
    with open(job_file, "w") as f:
        json.dump(job_data, f)

    return {"status": "pipeline queued", "pipeline_id": pipeline_id}


@app.get("/pipelines", response_class=HTMLResponse)
def list_pipelines():
    files = sorted(os.listdir(LOG_DIR), reverse=True)
    html = """
    <html>
    <head>
        <title>DevOps Pipeline Dashboard</title>
        <meta http-equiv="refresh" content="10">
        <style>
            body { font-family: Arial; margin: 40px; }
            table { border-collapse: collapse; width: 80%; }
            th, td { padding: 10px; border: 1px solid black; text-align: center; }
            th { background-color: #f2f2f2; }
            .success { color: green; font-weight: bold; }
            .failed { color: red; font-weight: bold; }
            .unknown { color: gray; }
            .running { color: blue; font-weight: bold; }
        </style>
    </head>
    <body>
    <h1>DevOps Pipeline Dashboard</h1>
    <table>
    <tr>
        <th>Pipeline ID</th>
        <th>Status</th>
        <th>Logs</th>
        <th>Re-run</th>
    </tr>
    """
    for file in files:
        pipeline_name = file.replace(".log", "")
        status_file = pipeline_name + ".status"
        status_path = os.path.join(STATUS_DIR, status_file)
        status = "UNKNOWN"
        status_class = "unknown"
        if os.path.exists(status_path):
            with open(status_path) as s:
                status = s.read()
                if status == "SUCCESS":
                    status_class = "success"
                elif status == "FAILED":
                    status_class = "failed"
                elif status == "RUNNING":
                    status_class = "running"
        html += f"""
        <tr>
            <td>{pipeline_name}</td>
            <td class="{status_class}">{status}</td>
            <td><a href="/logs/{file}">View Log</a></td>
            <td><a href="/rerun/{pipeline_name}">Re-run</a></td>
        </tr>
        """
    html += "</table></body></html>"
    return html


@app.get("/logs/{log_file}", response_class=HTMLResponse)
def view_log(log_file: str):
    path = os.path.join(LOG_DIR, log_file)
    if not os.path.exists(path):
        return "Log not found"
    with open(path) as f:
        content = f.read()
    return f"<h2>{log_file}</h2><pre>{content}</pre>"


@app.get("/containers", response_class=HTMLResponse)
def containers():
    result = subprocess.run(["docker", "ps"], stdout=subprocess.PIPE, text=True)
    return f"<pre>{result.stdout}</pre>"


@app.get("/live/{pipeline_id}", response_class=HTMLResponse)
def live_logs(pipeline_id: str):
    log_file = f"logs/{pipeline_id}.log"
    if not os.path.exists(log_file):
        return "Log not found"
    with open(log_file) as f:
        content = f.read()
    return f"""
    <html>
    <head>
        <meta http-equiv="refresh" content="2">
    </head>
    <body>
        <h2>Live Logs - {pipeline_id}</h2>
        <pre>{content}</pre>
    </body>
    </html>
    """


@app.websocket("/ws/logs")
async def websocket_logs(websocket: WebSocket):
    await websocket.accept()
    while True:
        try:
            with open("logs/latest.log") as f:
                await websocket.send_text(f.read())
        except Exception:
            await websocket.send_text("No logs yet")
        await asyncio.sleep(2)


@app.get("/rerun/{pipeline_id}")
def rerun_pipeline(pipeline_id: str):
    repo_name = pipeline_id.split("_")[0]
    repo_url = f"https://github.com/YOUR_USERNAME/{repo_name}.git"
    timestamp = get_timestamp_id()
    new_pipeline_id = f"{repo_name}_{timestamp}"
    job_data = {
        "pipeline_id": new_pipeline_id,
        "repo_url": repo_url,
        "repo_name": repo_name,
        "timestamp": timestamp,
    }
    job_file = os.path.join(QUEUE_DIR, f"{new_pipeline_id}.json")
    with open(job_file, "w") as f:
        json.dump(job_data, f)
    return {"status": "pipeline re-run queued", "pipeline_id": new_pipeline_id}


@app.get("/history", response_class=HTMLResponse)
def history():
    import sqlite3

    conn = sqlite3.connect("pipelines.db")
    c = conn.cursor()
    c.execute("""
    SELECT pipeline_id, repo_name, status, start_time, end_time
    FROM pipelines
    ORDER BY id DESC
    LIMIT 20
    """)
    rows = c.fetchall()
    conn.close()
    html = """
    <html>
    <head>
        <title>Pipeline History</title>
        <style>
            body { font-family: Arial; margin: 40px; }
            table { border-collapse: collapse; width: 90%; }
            th, td { padding: 10px; border: 1px solid black; text-align: center; }
            th { background-color: #f2f2f2; }
            .success { color: green; font-weight: bold; }
            .failed { color: red; font-weight: bold; }
        </style>
    </head>
    <body>
    <h1>Pipeline History</h1>
    <table>
    <tr>
        <th>Pipeline ID</th>
        <th>Repository</th>
        <th>Status</th>
        <th>Start Time</th>
        <th>End Time</th>
    </tr>
    """
    for r in rows:
        status_class = "success" if r[2] == "SUCCESS" else "failed"
        html += f"""
        <tr>
            <td>{r[0]}</td>
            <td>{r[1]}</td>
            <td class="{status_class}">{r[2]}</td>
            <td>{r[3]}</td>
            <td>{r[4]}</td>
        </tr>
        """
    html += "</table></body></html>"
    return html
