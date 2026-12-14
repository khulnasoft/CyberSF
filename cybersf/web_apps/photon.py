import os
from typing import Optional

from cybersf.core.prompt import get_prompt
from cybersf.core.repo import GitHubRepo


def _validate_url(value: str) -> Optional[str]:
    if not value:
        return "URL is required"
    if not value.startswith(("http://", "https://")):
        return "Invalid URL: must start with http:// or https://"
    return None


class PhotonRepo(GitHubRepo):
    def __init__(self):
        super().__init__(
            path="s0md3v/Photon",
            install={"pip": "requirements.txt"},
            description="Incredibly fast crawler designed for OSINT",
        )

    def run(self):
        os.chdir(self.full_path)
        prompt = get_prompt()
        user_url = prompt.text("Enter a URL to scan", validator=_validate_url)
        args = []
        if prompt.confirm("Do you want to clone the site?", default=False):
            args.append("--clone")
        if prompt.confirm("Do you want to use wayback?", default=False):
            args.append("--wayback")
        args_str = " ".join(args)
        return os.system(f"python3 photon.py --url {user_url} {args_str}")


photon = PhotonRepo()
