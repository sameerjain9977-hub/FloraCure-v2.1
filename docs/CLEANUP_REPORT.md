# FloraCure v2.1 Repository Cleanup Report

**Date:** 2026-12-17  
**Branch:** `feature/model-training`  
**Scope:** Repository inventory and conservative cleanup of generated artifacts, production/development dependency separation, setup documentation, and Docker build context.

## Summary

The review did not identify source files, UI assets, dependencies, or documentation that were safe to delete based on evidence. No application source, plant photograph, dataset image or manifest, attribution record, model/checkpoint, database, migration, user upload, test, license, or project document was deleted or moved. FloraCure v1.1 was not accessed or modified.

The only removals were generated Python bytecode caches and `.pytest_cache`. The production requirements were separated from test-only requirements. Ignore rules and setup documentation were updated, and the Docker build context now excludes test and dataset/training-only paths.

## Removed

Removed **24 `__pycache__` directories** and the root `.pytest_cache`; all contained generated cache data rather than source. The affected locations were:

- `backend/app/api/v1/endpoints/`, `backend/app/api/v1/`, `backend/app/api/`
- `backend/app/ml/pipeline/`, `backend/app/ml/`
- `backend/app/dataset_tools/` and its `quality/`, `sources/`, and `verification/` subdirectories
- `backend/app/agent/` and its `tools/` and `providers/` subdirectories
- `backend/app/data/`, `backend/app/schemas/`, `backend/app/core/`, `backend/app/models/`, `backend/app/database/`, `backend/app/services/`, `backend/app/utils/`
- `backend/app/`, `backend/scripts/`, `backend/tests/`
- `alembic/` and `alembic/versions/`

No user-authored files were removed. No files were archived because the review found no ambiguous item that required relocation; uncertain or referenced items were retained in place.

## Modified or added during this cleanup

- [`.dockerignore`](../.dockerignore): excludes tests, local scripts, dataset collection tools, ML training pipeline files, and `datasets/` from Docker build context. Runtime import paths were checked before excluding these development/data paths.
- [`backend/requirements.txt`](../backend/requirements.txt): removes pytest packages from runtime installation.
- [`backend/requirements-dev.txt`](../backend/requirements-dev.txt): adds a development/test requirements entry point that includes runtime requirements and the pinned pytest packages.
- [`README.md`](../README.md): corrects setup and dependency instructions, describes optional assistant providers accurately, and documents the required Compose secret.
- `docs/CLEANUP_REPORT.md`: this report.

The working tree already contained unrelated or earlier task changes before this cleanup. They were preserved and are **not attributed to this cleanup**: `.gitignore`; `Dockerfile.frontend`; `docker-compose.yml`; frontend `package.json` and lockfile; dataset collector/orchestrator files; `backend/app/ml/pipeline/`; `datasets/`; and `docs/FLORACURE_V2_1_TECHNICAL_REPORT.md`. No existing changes were staged, committed, or discarded.

## Retained after reference and safety review

- The UI herb image map references 60 image assets; all 60 referenced assets were present.
- Screenshot files inspected had distinct SHA-256 hashes. Screenshots and design-related documents were retained because project documentation or scripts refer to them.
- Existing frontend dependencies were retained because repository imports/usages were found; no dependency removal was justified.
- Dataset images, metadata, licensing/attribution data, manifests, split files, checkpoints, database files, migrations, uploads, tests, licenses, and existing reports were retained.
- `node_modules/` and `frontend/dist/` were retained as ignored local install/build outputs. They are reproducible and excluded from source control and Docker build context.
- Existing experimental or collection scripts were retained where references or active workflows exist; names alone were not treated as evidence that files were obsolete.

## Verification results

| Check | Result |
|---|---|
| Frontend production build | Passed with Vite 6.4.6; build completed and emitted the frontend assets. |
| Frontend dependency audit | `npm audit` reported 0 vulnerabilities. |
| Backend tests | `venv/bin/pytest -q backend/tests` passed: 87 tests. This ran before deleting only generated cache directories. |
| Backend and ML/RAG import checks | Passed for the application entry point, inference, 60-class pipeline modules, assistant, Ollama provider, and provider router. |
| Frontend referenced assets | 60 mapped plant assets found; no missing mapped files. |
| Diff whitespace check | `git diff --check` passed. |
| Docker Compose configuration/build | Not verified: the environment has no `docker` executable (`zsh: command not found: docker`). No installation was attempted. |

The test suite and imports were run against the working source before cache removal; cache deletion does not alter Python source or behavior. Docker build-context exclusions were checked against the runtime import paths, but a container build could not be run without Docker.

## Remaining observations

- No certain dead application component, utility, route, dependency, or source file was found that could be removed safely in this pass.
- Docker deployment remains unverified until run in an environment with Docker Compose.
- This cleanup does not claim a full production deployment or independent validation of every external integration.
