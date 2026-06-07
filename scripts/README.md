# Scripts

## Purpose

Utility scripts for scaffolding and maintenance (not runtime application code).

## Contains

- `generate_folder_readmes.py` – Regenerate folder README.md files
- `scaffold_remaining.py` – Backend services, routers, ML placeholders
- `scaffold_frontend.py` – Frontend React/Vite scaffold

## Responsibilities

- One-time or repeatable project generation
- Developer tooling only

## Future Expansion

- OpenAPI codegen script
- Database seed CLI

## Usage

```powershell
Set-Location "D:\MEGHNA TOMAR\krishinect-smart-agriculture-platform"
python scripts\generate_folder_readmes.py
python scripts\scaffold_remaining.py
python scripts\scaffold_frontend.py
```
