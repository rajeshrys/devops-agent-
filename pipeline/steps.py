import subprocess
import os

TIMEOUT = 300


def detect_project_type(project_path):
    if os.path.exists(os.path.join(project_path, "package.json")):
        return "node"
    elif os.path.exists(os.path.join(project_path, "requirements.txt")):
        return "python"
    elif os.path.exists(os.path.join(project_path, "pyproject.toml")):
        return "python"
    elif os.path.exists(os.path.join(project_path, "Pipfile")):
        return "python"
    return "unknown"


def run_command(command, cwd=None, timeout=TIMEOUT):
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )

        if result.returncode != 0:
            stderr = result.stderr.lower()
            if "cannot find" in stderr or "not found" in stderr:
                error_type = "missing_dependency"
            elif "peer" in stderr or "conflict" in stderr:
                error_type = "peer_dependency"
            elif "permission" in stderr or "eacces" in stderr:
                error_type = "permission"
            else:
                error_type = "unknown"
            return {"status": "failed", "error": result.stderr, "type": error_type}

        return {"status": "success", "output": result.stdout}

    except subprocess.TimeoutExpired:
        return {"status": "failed", "error": "Command timed out", "type": "timeout"}
    except Exception as e:
        return {"status": "failed", "error": str(e), "type": "exception"}


def clone_repo(repo_url, target_path):
    return run_command(f"git clone {repo_url} {target_path}")


def install_dependencies(project_path):
    project_type = detect_project_type(project_path)

    if project_type == "node":
        return run_command("npm install", cwd=project_path)
    elif project_type == "python":
        return run_command("pip install -r requirements.txt", cwd=project_path)
    else:
        return {
            "status": "failed",
            "error": "Unknown project type",
            "type": "unknown_project",
        }


def build_project(project_path):
    project_type = detect_project_type(project_path)

    if project_type == "node":
        if os.path.exists(os.path.join(project_path, "package.json")):
            with open(os.path.join(project_path, "package.json")) as f:
                import json

                pkg = json.load(f)
                if "scripts" in pkg and "build" in pkg["scripts"]:
                    return run_command("npm run build", cwd=project_path)
        return {"status": "skipped", "message": "No build script"}
    elif project_type == "python":
        return {"status": "skipped", "message": "No build step for Python"}
    else:
        return {"status": "skipped", "message": "Unknown project type"}
