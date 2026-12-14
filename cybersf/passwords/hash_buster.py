import os
from typing import Optional

from cybersf.core.prompt import get_prompt
from cybersf.core.repo import GitHubRepo


def _validate_hash(value: str) -> Optional[str]:
    if not value:
        return "Hash is required"
    return None


class HashBusterRepo(GitHubRepo):
    def __init__(self):
        super().__init__(
            path="s0md3v/Hash-Buster",
            install=None,
            description="Why crack hashes when you can bust them?",
        )

    def run(self):
        os.chdir(self.full_path)
        prompt = get_prompt()
        user_hash = prompt.text("Enter a hash", validator=_validate_hash)
        return os.system(f"python3 hash.py -s {user_hash}")


hash_buster = HashBusterRepo()
