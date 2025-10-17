from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from threading import Thread
import base64
from utils import verify_secret, generate_code_from_brief, create_github_repo, notify_evaluation_url
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

app = FastAPI(title="Auto-Coder API")

# -------------------
# Pydantic models
# -------------------
class Attachment(BaseModel):
    name: str
    url: str

class TaskRequest(BaseModel):
    email: str
    secret: str
    task: str
    round: int
    nonce: str
    brief: str
    checks: List[str]
    evaluation_url: str
    attachments: Optional[List[Attachment]] = []

# -------------------
# POST endpoint
# -------------------
@app.post("/api-endpoint")
async def handle_task(request: TaskRequest):
    # Secret check
    if not verify_secret(request.secret):
        raise HTTPException(status_code=403, detail="Invalid secret")
    
    # Immediate response
    response = {"status": "received"}
    
    # Process in background
    Thread(target=process_task, args=(request,)).start()
    return response

# -------------------
# Background task processing
# -------------------
def process_task(request: TaskRequest):
    try:
        # Parse attachments (decode base64)
        attachments_data = []
        for att in request.attachments:
            if att.url.startswith("data:"):
                b64_data = att.url.split(",")[1]
                attachments_data.append((att.name, base64.b64decode(b64_data)))

        # Generate runnable Python code from brief
        app_code = generate_code_from_brief(request.brief)

        # README content
        readme_content = f"# {request.task}\n\n{request.brief}\n\nMIT License"

        # Create GitHub repo
        repo, pages_url = create_github_repo(request.task, request.brief, app_code, readme_content)

        #  Notify evaluation URL
        payload = {
            "email": request.email,
            "task": request.task,
            "round": request.round,
            "nonce": request.nonce,
            "repo_url": repo.html_url,
            "commit_sha": repo.get_commits()[0].sha,
            "pages_url": pages_url
        }
        notify_evaluation_url(request.evaluation_url, payload)
    
    except Exception as e:
        print("Error processing task:", e)
