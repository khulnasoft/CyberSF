import os
from shlex import quote
from typing import Optional

from cybersf.core.prompt import get_prompt
from cybersf.core.repo import GitHubRepo


def _validate_domain(value: str) -> Optional[str]:
    if not value:
        return "Domain is required"
    return None


class rang3rRepo(GitHubRepo):
    def __init__(self):
        super().__init__(
            path='floriankunushevci/rang3r',
            install={'pip': 'requirements.txt'},
            description='rang3r is a python script which scans in multi thread',
        )

    def run(self):
        os.chdir(self.full_path)
        prompt = get_prompt()
        user_domain = prompt.text(
            "Enter a domain to enumerate for rang3r", validator=_validate_domain
        )
        return os.system('python3 rang3r.py -v -d ' + quote(user_domain))


rang3r = rang3rRepo()
