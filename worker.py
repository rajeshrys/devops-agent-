import os
import time
import json
from pipeline.pipeline import run_pipeline

QUEUE_DIR = "queue"
STATUS_DIR = "status"
LOG_DIR = "logs"
REPOS_DIR = "repos"

os.makedirs(QUEUE_DIR, exist_ok=True)
os.makedirs(STATUS_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(REPOS_DIR, exist_ok=True)

print("Worker started. Watching queue directory...")

while True:
    try:
        jobs = sorted(os.listdir(QUEUE_DIR))

        for job in jobs:
            if not job.endswith(".json"):
                continue

            job_path = os.path.join(QUEUE_DIR, job)

            try:
                with open(job_path) as f:
                    job_data = json.load(f)

                repo_url = job_data["repo_url"]
                pipeline_id = job_data["pipeline_id"]
                repo_name = job_data.get("repo_name")

                print(f"Processing pipeline: {pipeline_id}")

                status_file = os.path.join(STATUS_DIR, f"{pipeline_id}.status")
                with open(status_file, "w") as s:
                    s.write("RUNNING")

                result = run_pipeline(repo_url, pipeline_id, repo_name)

                os.remove(job_path)
                print(
                    f"Pipeline completed: {pipeline_id} - {result.get('status', 'unknown')}"
                )

            except Exception as e:
                print(f"Error processing job {job}: {e}")

                try:
                    pipeline_id = job_data["pipeline_id"]
                    status_file = os.path.join(STATUS_DIR, f"{pipeline_id}.status")
                    with open(status_file, "w") as s:
                        s.write("FAILED")
                except Exception:
                    pass

                if os.path.exists(job_path):
                    os.remove(job_path)

        time.sleep(5)

    except Exception as e:
        print(f"Worker error: {e}")
        time.sleep(5)
