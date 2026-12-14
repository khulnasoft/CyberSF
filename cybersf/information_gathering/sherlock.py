import os
from typing import Optional

from cybersf.core.prompt import get_prompt
from cybersf.core.repo import GitHubRepo
from cybersf.core.usernames import add_username, get_usernames


def _validate_usernames(value: str) -> Optional[str]:
    if not value:
        return "At least one username is required"
    return None


class SherlockRepo(GitHubRepo):
    def __init__(self):
        super().__init__(
            path="sherlock-project/sherlock",
            install={"pip": "requirements.txt"},
            description="Hunt down social media accounts by username across social networks",
        )

    def run(self):
        os.chdir(self.full_path)
        usernames = get_usernames()
        prompt = get_prompt()
        user_usernames = prompt.text("Enter one or more usernames", validator=_validate_usernames)
        for username in user_usernames.split():
            if username not in usernames:
                add_username(username)
        return os.system(f"python3 sherlock {user_usernames}")


sherlock = SherlockRepo()
