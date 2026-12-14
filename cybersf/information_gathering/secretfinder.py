import os
from typing import Optional

from cybersf.core.prompt import get_prompt
from cybersf.core.repo import GitHubRepo


def _validate_domain(value: str) -> Optional[str]:
    if not value:
        return "Domain is required"
    return None


class SecretFinderRepo(GitHubRepo):
    def __init__(self):
        super().__init__(
            path='m4ll0k/SecretFinder',
            install={'pip': 'requirements.txt'},
            description='SecretFinder - A python script for find sensitive data',
        )

    def run(self):
        os.chdir(self.full_path)
        prompt = get_prompt()
        user_domain = prompt.text(
            "Enter a domain to enumerate for SecretFinder", validator=_validate_domain
        )
        return os.system('python3 SecretFinder.py -v -d ' + user_domain)


secretfinder = SecretFinderRepo()
