# Repository guidelines

Syntax-check `scripts/stats.py` locally. Keep schedule, API permissions and generated assets consistent. Do not execute live publishing or access tokens for local verification.

Scheduled publishing uses a temporary branch and explicitly dispatches CI for its generated commit before updating main. Validate `scripts/publish-stats.sh` with `bash -n`.
