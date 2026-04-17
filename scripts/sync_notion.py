"""
sync_notion.py — GitHub → Notion Kanban Sync

Triggered by GitHub Actions on every push to main.
Walks the /projects/ directory, reads each STATUS.md,
and updates the matching Notion card. Creates a new card
if none exists for that project.

Required environment variables (set as GitHub Secrets):
  NOTION_TOKEN       — Notion integration token (starts with secret_)
  NOTION_DATABASE_ID — ID of the Notion database to sync into
"""

import os
import sys
import json
import requests
from datetime import datetime, timezone
from pathlib import Path

# ── Config ────────────────────────────────────────────────────────────────────

NOTION_TOKEN = os.environ["NOTION_TOKEN"]
NOTION_DATABASE_ID = os.environ["NOTION_DATABASE_ID"]

NOTION_VERSION = "2022-06-28"
NOTION_BASE = "https://api.notion.com/v1"

HEADERS = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Notion-Version": NOTION_VERSION,
    "Content-Type": "application/json",
}

# Maps STATUS.md content → Notion select option name
VALID_STATUSES = {
    "backlog": "Backlog",
    "planning": "Planning",
    "in-progress": "In Progress",
    "review": "Review",
    "testing": "Testing",
    "done": "Done",
}

PROJECTS_DIR = Path(__file__).parent.parent / "projects"


# ── Notion API helpers ────────────────────────────────────────────────────────

def query_database(project_name: str) -> dict | None:
    """Find an existing Notion page by project name."""
    url = f"{NOTION_BASE}/databases/{NOTION_DATABASE_ID}/query"
    payload = {
        "filter": {
            "property": "Project Name",
            "title": {"equals": project_name},
        }
    }
    resp = requests.post(url, headers=HEADERS, json=payload)
    resp.raise_for_status()
    results = resp.json().get("results", [])
    return results[0] if results else None


def update_page(page_id: str, stage: str, github_folder_url: str) -> None:
    """Update an existing Notion page's Stage and Last Synced fields."""
    url = f"{NOTION_BASE}/pages/{page_id}"
    payload = {
        "properties": {
            "Stage": {"select": {"name": stage}},
            "Last Synced": {"date": {"start": datetime.now(timezone.utc).isoformat()}},
            "GitHub Folder": {"url": github_folder_url},
        }
    }
    resp = requests.patch(url, headers=HEADERS, json=payload)
    resp.raise_for_status()


def create_page(project_name: str, stage: str, github_folder_url: str) -> None:
    """Create a new Notion page for a project that doesn't exist yet."""
    url = f"{NOTION_BASE}/pages"
    payload = {
        "parent": {"database_id": NOTION_DATABASE_ID},
        "properties": {
            "Project Name": {"title": [{"text": {"content": project_name}}]},
            "Stage": {"select": {"name": stage}},
            "Last Synced": {"date": {"start": datetime.now(timezone.utc).isoformat()}},
            "GitHub Folder": {"url": github_folder_url},
        },
    }
    resp = requests.post(url, headers=HEADERS, json=payload)
    resp.raise_for_status()


# ── Core sync logic ───────────────────────────────────────────────────────────

def github_folder_url(project_name: str) -> str:
    """Build the GitHub URL to the project folder."""
    repo = os.environ.get("GITHUB_REPOSITORY", "your-org/your-repo")
    return f"https://github.com/{repo}/tree/main/projects/{project_name}"


def read_status(project_dir: Path) -> str | None:
    """Read and validate STATUS.md in a project folder."""
    status_file = project_dir / "STATUS.md"
    if not status_file.exists():
        print(f"  [skip] No STATUS.md found in {project_dir.name}")
        return None

    raw = status_file.read_text().strip().lower()
    if raw not in VALID_STATUSES:
        print(
            f"  [warn] '{raw}' is not a valid status in {project_dir.name}. "
            f"Valid options: {', '.join(VALID_STATUSES.keys())}"
        )
        return None

    return VALID_STATUSES[raw]


def sync_project(project_dir: Path) -> None:
    project_name = project_dir.name
    print(f"\nSyncing: {project_name}")

    stage = read_status(project_dir)
    if stage is None:
        return

    url = github_folder_url(project_name)
    existing_page = query_database(project_name)

    if existing_page:
        current_stage = (
            existing_page.get("properties", {})
            .get("Stage", {})
            .get("select", {})
            .get("name")
        )
        if current_stage == stage:
            print(f"  [ok] Stage unchanged: {stage}")
        else:
            print(f"  [update] {current_stage} → {stage}")
            update_page(existing_page["id"], stage, url)
    else:
        print(f"  [create] New card at stage: {stage}")
        create_page(project_name, stage, url)


def main() -> None:
    if not PROJECTS_DIR.is_dir():
        print(f"ERROR: projects/ directory not found at {PROJECTS_DIR}")
        sys.exit(1)

    project_dirs = [d for d in PROJECTS_DIR.iterdir() if d.is_dir()]

    if not project_dirs:
        print("No project folders found. Nothing to sync.")
        return

    print(f"Found {len(project_dirs)} project(s). Syncing to Notion...")

    errors = []
    for project_dir in sorted(project_dirs):
        try:
            sync_project(project_dir)
        except requests.HTTPError as e:
            print(f"  [error] Notion API error for {project_dir.name}: {e}")
            errors.append(project_dir.name)
        except Exception as e:
            print(f"  [error] Unexpected error for {project_dir.name}: {e}")
            errors.append(project_dir.name)

    print(f"\nDone. {len(project_dirs) - len(errors)} synced, {len(errors)} failed.")
    if errors:
        print(f"Failed projects: {', '.join(errors)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
