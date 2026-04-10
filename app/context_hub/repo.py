from __future__ import annotations

import logging
from pathlib import Path

from app.config import settings

logger = logging.getLogger(__name__)


class ContextHubRepo:
    def __init__(self) -> None:
        self.path = Path(settings.context_hub_path)

    def pull_latest(self) -> None:
        if not settings.context_hub_repo:
            return
        try:
            from git import InvalidGitRepositoryError, Repo
            repo = Repo(self.path)
            if repo.remotes:
                repo.remotes[0].pull(rebase=True)
        except Exception as exc:
            logger.warning("context hub pull failed: %s", exc)

    def commit_and_push(self, message: str) -> None:
        if not settings.context_hub_repo:
            return
        try:
            from git import InvalidGitRepositoryError, Repo
            repo = Repo(self.path)
            if repo.is_dirty(untracked_files=True):
                repo.git.add(all=True)
                repo.index.commit(message)
            if repo.remotes:
                repo.remotes[0].push()
        except Exception as exc:
            logger.warning("context hub push failed: %s", exc)
