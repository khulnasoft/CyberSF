import os
from typing import Optional

from cybersf.core.prompt import get_prompt
from cybersf.core.repo import GitHubRepo


def _validate_email(value: str) -> Optional[str]:
    if not value:
        return "Email is required"
    if "@" not in value:
        return "Invalid email: missing '@'"
    return None


class Cr3dov3rRepo(GitHubRepo):
    def __init__(self):
        super().__init__(
            path="D4Vinci/Cr3dOv3r",
            install={"pip": "requirements.txt"},
            description="Your best friend in credential reuse attacks",
        )

    def run(self):
        os.chdir(self.full_path)
        prompt = get_prompt()
        user_email = prompt.text("Enter an email", validator=_validate_email)
        return os.system(f"python3 Cr3d0v3r.py {user_email}")


cr3dov3r = Cr3dov3rRepo()
