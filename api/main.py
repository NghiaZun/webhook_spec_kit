from fastapi import FastAPI, Request
import httpx
import os

app = FastAPI()

# Config GitLab
GITLAB_TOKEN = os.getenv("GITLAB_TRIGGER_TOKEN")
PROJECT_ID = os.getenv("GITLAB_PROJECT_ID")
GITLAB_API = "https://gitlab.com/api/v4"

STEPS = ["SPECIFY", "PLAN", "TASKS", "IMPLEMENT"]
state_db = {}

@app.post("/workflow/next")
async def next_step(request: Request):
    """
    User gọi API để chuyển sang step tiếp theo của Spec-Kit
    """
    data = await request.json()
    issue_title = data.get("issue_title")

    # lấy step hiện tại, default = SPECIFY
    current = state_db.get(issue_title, "SPECIFY")

    if current == "DONE":
        return {"issue": issue_title, "next_step": "DONE", "message": "Workflow already finished"}

    # xác định step tiếp theo
    try:
        next_idx = STEPS.index(current) + 1
        next_step = STEPS[next_idx] if next_idx < len(STEPS) else "DONE"
    except ValueError:
        next_step = "SPECIFY"

    state_db[issue_title] = next_step

    # Trigger pipeline GitLab
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{GITLAB_API}/projects/{PROJECT_ID}/trigger/pipeline",
            data={
                "token": GITLAB_TOKEN,
                "ref": "main",
                "variables[STEP]": next_step,
                "variables[ISSUE_TITLE]": issue_title
            }
        )

    return {
        "issue": issue_title,
        "next_step": next_step,
        "pipeline_response": resp.json()
    }
