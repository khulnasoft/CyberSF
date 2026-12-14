import os
from typing import Optional

from cybersf.core.prompt import get_prompt
from cybersf.core.repo import GitHubRepo


def _validate_ip(value: str) -> Optional[str]:
    if not value:
        return "IP is required"
    return None


class CuteitRepo(GitHubRepo):
    def __init__(self) -> None:
        super().__init__(
            path="D4Vinci/Cuteit",
            install=None,
            description="IP obfuscator made to make a malicious ip a bit cuter",
        )

    def run(self) -> int:
        os.chdir(self.full_path)
        prompt = get_prompt()
        user_ip = prompt.text("Enter an IP", validator=_validate_ip)
        if not user_ip:
            print("Invalid IP")
            return 1
        return os.system(f"python3 Cuteit.py {user_ip}")


cuteit = CuteitRepo()
