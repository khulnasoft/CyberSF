import os
from typing import Optional

from cybersf.core.hosts import InvalidHost, add_host, get_hosts
from cybersf.core.prompt import get_prompt
from cybersf.core.repo import GitHubRepo


def _validate_host(value: str) -> Optional[str]:
    if not value:
        return "Host is required"
    return None


class ChangemeRepo(GitHubRepo):
    def __init__(self):
        super().__init__(
            path="ztgrace/changeme",
            install={"pip": "requirements.txt"},
            description="A default credential scanner",
        )

    def run(self):
        os.chdir(self.full_path)
        hosts = get_hosts()
        prompt = get_prompt()
        user_host = prompt.text("Enter a host", validator=_validate_host)
        if not user_host:
            raise InvalidHost
        if user_host not in hosts:
            add_host(user_host)
        return os.system(f"python3 changeme.py {user_host}")


changeme = ChangemeRepo()
