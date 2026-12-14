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


class SqlmapRepo(GitHubRepo):
    def __init__(self):
        super().__init__(
            path="sqlmapproject/sqlmap",
            install=None,
            description="Automatic SQL injection and database takeover tool",
        )

    def run(self):
        os.chdir(self.full_path)
        prompt = get_prompt()
        user_url = prompt.text("Enter a URL to scan", validator=_validate_url)
        user_args = ""
        if prompt.confirm("Do you want to add any extra args?", default=False):
            os.system("python3 sqlmap.py --help")
            user_args = prompt.text("Enter any extra args", default="")
        return os.system(f"python3 sqlmap.py -u {user_url} {user_args}")


sqlmap = SqlmapRepo()
