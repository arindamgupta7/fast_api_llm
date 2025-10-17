import os
import requests
import time
from github import Github
from dotenv import load_dotenv


load_dotenv()

AIPIPE_TOKEN = os.environ.get("AIPIPE_TOKEN")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")
SECRET_KEY = os.environ.get("API_SECRET")

# -------------------
# Secret verification
# -------------------
def verify_secret(secret: str):
    return secret == SECRET_KEY

# -------------------
# Generate Python code via completion model
# -------------------
def generate_code_from_brief(brief: str) -> str:
    url = "https://aipipe.org/openai/v1/completions"
    headers = {
        "Authorization": f"Bearer {AIPIPE_TOKEN}",
        "Content-Type": "application/json"
    }

    prompt = f"""
Generate a minimal runnable Python script for this task.
Do not include secrets.
Task description:
{brief}

The script should be executable and print output.
"""

    data = {
        "model": "gpt-4o-mini",
        "prompt": prompt,
        "max_tokens": 500,
        "temperature": 0.2
    }

    response = requests.post(url, headers=headers, json=data)
    response.raise_for_status()
    result = response.json()
    return result["choices"][0]["text"].strip()

# -------------------
# GitHub repo creation
# -------------------
def create_github_repo(task_name: str, brief: str, app_code: str, readme: str):
    g = Github(GITHUB_TOKEN)
    user = g.get_user()
    repo_name = f"{task_name.replace(':','-').replace(' ','-')}-{int(time.time())}"
    repo = user.create_repo(
        name=repo_name,
        description=brief,
        private=False,
        auto_init=False
    )

    # Add MIT License
    repo.create_file("LICENSE", "Add MIT License", "MIT License text here")
    # Add README
    repo.create_file("README.md", "Add README", readme)
    # Add generated app code
    repo.create_file("app.py", "Initial commit", app_code)

    # GitHub Pages URL
    pages_url = f"https://{user.login}.github.io/{repo_name}/"
    return repo, pages_url

# -------------------
# Notify evaluation URL with retries
# -------------------
def notify_evaluation_url(evaluation_url: str, payload: dict):
    delay = 1
    while True:
        try:
            r = requests.post(evaluation_url, json=payload, headers={"Content-Type":"application/json"})
            if r.status_code == 200:
                break
        except Exception:
            pass
        time.sleep(delay)
        delay *= 2  # exponential backoff
