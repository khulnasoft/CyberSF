import os
from typing import Optional

from cybersf.core.prompt import get_prompt
from cybersf.core.repo import GitHubRepo


def _validate_domain(value: str) -> Optional[str]:
    if not value:
        return "Domain is required"
    return None


class StrikerRepo(GitHubRepo):
    def __init__(self):
        super().__init__(
            path="s0md3v/Striker",
            install={"pip": "requirements.txt"},
            description="Recon & Vulnerability Scanning Suite",
        )

    def run(self):
        os.chdir(self.full_path)
        prompt = get_prompt()
        user_domain = prompt.text("Enter a domain to scan", validator=_validate_domain)
        return os.system(f"python3 striker.py {user_domain}")


striker = StrikerRepo()
