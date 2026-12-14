import os

from cybersf.core.config import INSTALL_DIR
from cybersf.core.prompt import get_prompt
from cybersf.core.repo import GitHubRepo


class HydrareconRepo(GitHubRepo):
    def __init__(self):
        super().__init__(
            path="aufzayed/HydraRecon",
            install={"pip": "requirements.txt"},
            description="Simple recon tool",
        )

    def run(self):
        os.chdir(self.full_path)
        prompt = get_prompt()
        user_domain = prompt.text("Enter a domain to scan")
        arg = "--basic"
        if prompt.confirm("Do you want to crawl?", default=False):
            arg = "--crawl"
        return os.system(
            f"python3 hydrarecon.py -d {user_domain} -o {INSTALL_DIR} {arg}"
        )


hydrarecon = HydrareconRepo()
