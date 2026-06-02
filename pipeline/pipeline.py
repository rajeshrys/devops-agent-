import os
import datetime
import time
import json
import yaml
import shutil
from pipeline.steps import run_command, detect_project_type
from pipeline.recovery import clean_install, force_install, rollback_project

# IST Timezone (UTC+5:30)
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

def get_ist_now():
    return datetime.datetime.now(IST)

REPOS_DIR = "repos"
LOG_DIR = "logs"
STATUS_DIR = "status"

os.makedirs(REPOS_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(STATUS_DIR, exist_ok=True)


def load_pipeline_config(project_path):
    config_path = os.path.join(project_path, "pipeline.yml")
    if os.path.exists(config_path):
        with open(config_path) as f:
            return yaml.safe_load(f)
    return None


def run_pipeline(repo_url, pipeline_id, repo_name=None):
    if repo_name is None:
        repo_name = repo_url.split("/")[-1].replace(".git", "")

    repo_path = os.path.join(REPOS_DIR, pipeline_id)
    log_file_path = os.path.join(LOG_DIR, f"{pipeline_id}.log")
    status_file_path = os.path.join(STATUS_DIR, f"{pipeline_id}.status")
    start_time = get_ist_now().strftime("%d-%b-%Y %I:%M:%S %p IST")
    start_timer = time.time()

    def write_status(status):
        with open(status_file_path, "w") as f:
            f.write(status)

    with open(log_file_path, "w") as log:

        def write_log(msg):
            print(msg)
            log.write(msg + "\n")
            log.flush()

        write_status("RUNNING")
        write_log(f"Pipeline ID: {pipeline_id}")
        write_log(f"Repository: {repo_url}")
        write_log(f"Start Time: {start_time}")
        write_log("")

        try:
            write_log("========== STEP 1: Clone Repository ==========")
            result = clone_repo(repo_url, repo_path, write_log)
            if result["status"] != "success":
                raise Exception(f"Clone failed: {result.get('error', 'unknown')}")
            write_log("Clone successful")

            config = load_pipeline_config(repo_path)
            if config:
                write_log("Found pipeline.yml - executing custom steps")
                result = execute_custom_steps(config, repo_path, write_log)
                if result["status"] != "success":
                    raise Exception("Pipeline config step failed")
            else:
                write_log("========== STEP 2: Install Dependencies ==========")
                result = install_dependencies(repo_path, write_log)
                if result["status"] == "failed":
                    write_log("Install failed, attempting recovery...")
                    result = clean_install(repo_path)
                    if result["status"] == "failed":
                        result = force_install(repo_path)
                if result["status"] == "failed":
                    raise Exception(
                        f"Dependency install failed: {result.get('error', '')}"
                    )
                write_log("Dependencies installed")

                write_log("========== STEP 3: Run Tests ==========")
                result = run_tests(repo_path, write_log)

                write_log("========== STEP 4: Build Project ==========")
                result = build_project(repo_path, write_log)

            write_log("========== STEP 5: Build Docker Image ==========")
            image_name = f"{repo_name}-image"
            result = run_command(f"docker build -t {image_name} .", cwd=repo_path)
            if result["status"] != "success":
                raise Exception(f"Docker build failed: {result.get('error', '')}")
            write_log("Docker image built successfully")

            write_log("========== STEP 6: Remove Old Container ==========")
            container_name = repo_name
            result = run_command(f"docker rm -f {container_name}")
            if result["status"] == "success":
                write_log("Old container removed")
            else:
                write_log("No old container to remove")

            write_log("========== STEP 7: Run New Container ==========")
            result = run_command(
                f"docker run -d --name {container_name} -p 5000:5000 {image_name}",
                cwd=repo_path,
            )
            if result["status"] != "success":
                raise Exception(f"Docker run failed: {result.get('error', '')}")
            write_log("Container deployed successfully")

            end_time = get_ist_now().strftime("%d-%b-%Y %I:%M:%S %p IST")
            duration = round(time.time() - start_timer, 2)

            write_log("")
            write_log("========== PIPELINE SUCCESS ==========")
            write_log(f"End Time: {end_time}")
            write_log(f"Duration: {duration} seconds")

            write_status("SUCCESS")

            return {"status": "success", "pipeline_id": pipeline_id}

        except Exception as e:
            end_time = get_ist_now().strftime("%d-%b-%Y %I:%M:%S %p IST")
            duration = round(time.time() - start_timer, 2)

            write_log("")
            write_log("========== PIPELINE FAILED ==========")
            write_log(f"Error: {str(e)}")
            write_log(f"End Time: {end_time}")
            write_log(f"Duration: {duration} seconds")

            write_status("FAILED")

            rollback_project(repo_path)

            return {"status": "failed", "error": str(e)}


def clone_repo(repo_url, repo_path, write_log):
    if os.path.exists(repo_path):
        write_log("Repository exists, pulling latest...")
        return run_command("git pull", cwd=repo_path)
    write_log("Cloning repository...")
    result = run_command(f"git clone {repo_url} {repo_path}")
    if result["status"] != "success":
        write_log("Clone failed, retrying...")
        if os.path.exists(repo_path):
            shutil.rmtree(repo_path, ignore_errors=True)
        result = run_command(f"git clone {repo_url} {repo_path}")
    return result


def install_dependencies(repo_path, write_log):
    project_type = detect_project_type(repo_path)
    if project_type == "python":
        req_file = os.path.join(repo_path, "requirements.txt")
        if not os.path.exists(req_file):
            write_log("No requirements.txt found, skipping install")
            return {"status": "skipped", "message": "No requirements.txt"}
        return run_command("pip install -r requirements.txt", cwd=repo_path)
    elif project_type == "node":
        return run_command("npm install", cwd=repo_path)
    write_log("Unknown project type")
    return {"status": "skipped", "message": "Unknown project type"}


def run_tests(repo_path, write_log):
    project_type = detect_project_type(repo_path)
    if project_type == "python":
        tests_dir = os.path.join(repo_path, "tests")
        if os.path.exists(tests_dir):
            write_log("Running tests...")
            result = run_command("pytest", cwd=repo_path)
            if result["status"] == "success":
                write_log("Tests passed")
            else:
                write_log(f"Tests failed: {result.get('error', '')}")
            return result
        write_log("No tests directory found")
        return {"status": "skipped", "message": "No tests directory"}
    write_log("No test step configured for project type")
    return {"status": "skipped", "message": "Not applicable"}


def build_project(repo_path, write_log):
    project_type = detect_project_type(repo_path)
    if project_type == "node":
        pkg_path = os.path.join(repo_path, "package.json")
        if os.path.exists(pkg_path):
            with open(pkg_path) as f:
                pkg = json.load(f)
                if "scripts" in pkg and "build" in pkg["scripts"]:
                    write_log("Running build...")
                    return run_command("npm run build", cwd=repo_path)
        return {"status": "skipped", "message": "No build script"}
    write_log("No build step needed for Python projects")
    return {"status": "skipped", "message": "No build step needed"}


def execute_custom_steps(config, project_path, write_log):
    steps = config.get("steps", [])
    for step in steps:
        name = step.get("name", "unnamed step")
        run_cmd = step.get("run", "")
        allow_failure = step.get("allow_failure", False)
        write_log(f"Executing step: {name}")
        result = run_command(run_cmd, cwd=project_path)
        if result["status"] == "failed" and not allow_failure:
            write_log(f"Step '{name}' failed: {result.get('error', 'unknown')}")
            return {"status": "failed", "step": name}
        write_log(f"Step '{name}' completed")
    return {"status": "success"}
