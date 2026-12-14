import os
from typing import Optional

from cybersf.core.prompt import get_prompt
from cybersf.core.repo import GitHubRepo


def _validate_domain(value: str) -> Optional[str]:
    if not value:
        return "Domain is required"
    return None


class ReconSpiderRepo(GitHubRepo):
    def __init__(self):
        super().__init__(
            path='bhavsec/reconspider',
            install={
                "linux": "sudo apt install python3 python3-pip && cd reconspider && sudo python3 setup.py install"
            },
            description='ReconSpider is most Advanced Open Source Intelligence (OSINT)',
        )

    def run(self):
        os.chdir(self.full_path)
        prompt = get_prompt()
        user_domain = prompt.text(
            "Enter a domain to enumerate for ReconSpider", validator=_validate_domain
        )
        return os.system('python3 reconspider.py -v -d ' + user_domain)


reconspider = ReconSpiderRepo()
