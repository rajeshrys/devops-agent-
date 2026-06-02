from pipeline.steps import run_command, detect_project_type
import shutil
import os

MAX_RETRIES = 2


def retry_clone(repo_url):
    return run_command(f"git clone {repo_url}")


def clean_install(project_path):
    project_type = detect_project_type(project_path)

    if project_type == "node":
        run_command(
            "rm -rf node_modules package-lock.json",
            cwd=project_path
        )

        return run_command(
            "npm install",
            cwd=project_path
        )

    elif project_type == "python":
        run_command(
            "rm -rf venv",
            cwd=project_path
        )

        return run_command(
            "python -m venv venv && venv/bin/pip install -r requirements.txt",
            cwd=project_path,
        )

    else:
        return run_command(
            "pip install -r requirements.txt",
            cwd=project_path
        )


def force_install(project_path):
    project_type = detect_project_type(project_path)

    if project_type == "node":
        return run_command(
            "npm install --legacy-peer-deps",
            cwd=project_path
        )

    elif project_type == "python":
        return run_command(
            "pip install -r requirements.txt --no-deps",
            cwd=project_path
        )

    else:
        return run_command(
            "pip install -r requirements.txt",
            cwd=project_path
        )


def rollback_project(project_path):
    """
    Removes generated dependency/cache folders
    to restore the project to a cleaner state.
    """

    folders_to_remove = [
        "node_modules",
        "venv",
        "__pycache__",
        ".pytest_cache",
    ]

    for folder in folders_to_remove:
        full_path = os.path.join(project_path, folder)

        if os.path.exists(full_path):
            shutil.rmtree(full_path, ignore_errors=True)

    return {
        "status": "rollback completed"
    }