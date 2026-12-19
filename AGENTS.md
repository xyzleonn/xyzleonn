# Repository guidelines

Syntax-check `scripts/stats.py` locally. Keep schedule, API permissions and generated assets consistent. Do not execute live publishing or access tokens for local verification.

Scheduled publishing commits the generated stats cards to the `profile-stats` branch, never to main; the README loads them from there. Validate `scripts/publish-stats.sh` with `bash -n`.
