# BeforeSubmit

BeforeSubmit helps college students turn assignment instructions into an editable submission checklist so they can catch overlooked requirements before handing in their work.

## Proposal

A student may finish an assignment but still miss a required file, format, or demonstration buried in the instructions. The student pastes instructions they are permitted to share, and an AI model extracts checklist items with supporting passages from the original text. The student reviews and edits the checklist, saves it, and returns later to mark requirements complete.

For example, instructions requiring a repository link, a five-minute video, and an AI-use disclosure become three checklist items with their source passages. Completion is reported by the student; the application does not automatically grade their work.

The first version will request assignment instructions only, without completed student work, grades, email addresses, or school credentials. Users should remove personal details before pasting text.

## Status

Initial project structure only. The application, model deployment, and AWS resources have not been implemented or verified.

## Planned architecture

- **React frontend:** provides login, checklist creation, and saved-checklist views.
- **Python backend:** enforces authentication, administrator permissions, ownership, and access to the model.
- **Private database on AWS:** persists accounts, sessions, checklists, and completion progress across application restarts.
- **Private vLLM server on AWS:** serves an open-weight model through an OpenAI-compatible endpoint.

The browser will reach the public application. Database and vLLM endpoints will remain private. AWS hosting makes the application available across devices without requiring students to run a model or database locally. The exact hosting layout, database, and model are pending; vLLM feasibility on the allowed AWS hardware must be checked.

## Repository structure

```text
frontend/               React frontend workspace
  src/                  Frontend source placeholder
backend/                Python backend workspace
  app/                  Backend source placeholder
deployment/             AWS and private vLLM deployment notes
docs/                   Project discussion and documentation
environment.yml         Local Python environment definition
```

## Local Python environment

```powershell
conda env create -f environment.yml
conda activate beforesubmit
```

If the environment already exists, only run the activation command. Python 3.11 and pip are included; application dependencies will be added during implementation. React setup and launch commands will be documented when the frontend is initialized.

## Development

Implement and verify the project in meaningful increments, committing and pushing each completed step. Keep secrets, local environments, generated dependencies, and runtime data out of Git.

See [the discussion record](docs/PROJECT_DISCUSSION.md) for product scope, course requirements, and open decisions. That record captures the discussion as of December 14, 2026; this README describes the current repository state.

## AI use

OpenAI Codex has assisted with reviewing the assignment, researching and discussing the product idea, documenting the project, creating the Conda environment, and preparing this repository structure. This disclosure will be updated as implementation progresses.
