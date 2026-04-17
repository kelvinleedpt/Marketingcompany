# Project Tracker Setup Guide

This repo auto-syncs project statuses to a shared Notion Kanban board.
When anyone updates a `STATUS.md` file and pushes to GitHub, the Notion board updates automatically.

---

## One-Time Setup (do this once)

### Step 1 — Create the Notion Database

1. Open Notion and create a new page
2. Add a **Database (full page)**
3. Add these properties:

   | Property | Type |
   |---|---|
   | Project Name | Title (already exists) |
   | Stage | Select |
   | Owner | Text |
   | Description | Text |
   | GitHub Folder | URL |
   | Last Synced | Date |

4. For the **Stage** select property, add these options in order:
   - Backlog
   - Planning
   - In Progress
   - Review
   - Testing
   - Done

5. Switch the view to **Board** and group by **Stage**

6. Share the page with your partners via **Share → Invite**

### Step 2 — Create a Notion Integration

1. Go to [notion.so/my-integrations](https://www.notion.so/my-integrations)
2. Click **+ New integration**
3. Name it something like "Project Tracker Sync"
4. Copy the **Internal Integration Token** (starts with `secret_`)
5. Go back to your Notion database → **...** menu → **Add connections** → select your integration

### Step 3 — Get Your Database ID

Your database ID is in the URL when you open the database full-page:
```
https://notion.so/your-workspace/XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX?v=...
                                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
                                 This 32-char string is your database ID
```

### Step 4 — Set GitHub Secrets

In your GitHub repo:
1. Go to **Settings → Secrets and variables → Actions**
2. Add two secrets:
   - `NOTION_TOKEN` — paste your integration token from Step 2
   - `NOTION_DATABASE_ID` — paste your database ID from Step 3

---

## How Partners Use It

### Adding a new project

1. In the GitHub repo, go to `projects/`
2. Click **Add file → Create new file**
3. Name it: `projects/your-project-name/STATUS.md`
4. Type one word as the content: `backlog`
5. Click **Commit changes**

A new card will appear in Notion automatically.

### Moving a project to the next stage

1. Find the project folder in `projects/`
2. Open `STATUS.md`
3. Click the pencil ✏️ icon to edit
4. Change the word to the new stage (see valid values below)
5. Click **Commit changes**

The Notion card moves to the new column automatically.

### Valid stage values (exact spelling required)

```
backlog
planning
in-progress
review
testing
done
```

### Adding files to a project

1. Go to `projects/your-project-name/files/`
2. Drag and drop files, or click **Add file → Upload files**
3. Commit — the Notion card's GitHub Folder link will point here

---

## Troubleshooting

**Notion card didn't update?**
- Check the **Actions** tab in GitHub — look for a failed workflow run
- Most common cause: STATUS.md typo (must be one of the 6 valid values above)

**New project folder didn't create a card?**
- Make sure the folder contains a `STATUS.md` file
- The workflow only triggers when `STATUS.md` files change

**Want to rename a project?**
- Rename the GitHub folder AND manually rename the Notion card to match
- The sync matches by exact name

---

## Repo Structure

```
projects/
  your-project-name/
    STATUS.md       ← one word: current stage
    files/          ← upload deliverables and docs here
scripts/
  sync_notion.py   ← sync logic (don't edit unless you know what you're doing)
.github/
  workflows/
    sync-notion.yml ← triggers the sync on every push
```
