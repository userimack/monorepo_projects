# Contributing to this Monorepo

## Repository Structure

```
monorepo_projects/
├── README.md
├── CONTRIBUTING.md
├── .gitignore
├── research-paper-arxiv/   ← Project 1
└── virtual/                ← Project 2
```

Each project is **fully self-contained** in its own subdirectory. All changes for a project must stay within that project's folder.

---

## Working on a Subproject

### Rule: Never modify files outside your project's folder

If you are working on `research-paper-arxiv`, all your changes must be scoped to:
```
research-paper-arxiv/
```

If you are working on `virtual`, all your changes must be scoped to:
```
virtual/
```

**Never create, edit, or delete files at the monorepo root** (except `README.md`, `CONTRIBUTING.md`, and `.gitignore`).

---

## Before You Commit

Always verify your staged changes are scoped to one project only:

```bash
git diff --cached --name-only
```

All listed files should be prefixed with your project folder, e.g.:
```
research-paper-arxiv/backend/api/main.py
research-paper-arxiv/frontend/src/App.tsx
```

If you see files from another project or the root, unstage them:
```bash
git restore --staged <file>
```

---

## Commit Message Convention

Use the project name as a scope prefix:

```
<project>: <short description>

# Examples:
research-paper-arxiv: fix hypothesis generation endpoint
virtual: add auth middleware to trading routes
chore: update root .gitignore
```

---

## Adding a New Project

1. Create a new folder at the monorepo root:
   ```bash
   mkdir my-new-project
   ```
2. Add all project files inside `my-new-project/`.
3. Add a `README.md` inside `my-new-project/`.
4. Update the root `README.md` projects table.
5. Commit scoped to the new project:
   ```bash
   git add my-new-project/
   git commit -m "my-new-project: initial project setup"
   ```

This ensures the new project never interferes with existing ones.

---

## Git Configuration

Each developer should have the correct commit email set locally:

```bash
git config user.email "mahendra.k12@gmail.com"
git config user.name "Mahendra Yadav"
```

Verify with:
```bash
git config user.email
```
