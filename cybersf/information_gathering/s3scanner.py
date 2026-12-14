import os
from typing import Optional

from cybersf.core.config import INSTALL_DIR
from cybersf.core.prompt import get_prompt
from cybersf.core.repo import GitHubRepo


def _validate_domains(value: str) -> Optional[str]:
    if not value:
        return "At least one domain is required"
    return None


class S3scannerRepo(GitHubRepo):
    def __init__(self):
        super().__init__(
            path="sa7mon/S3Scanner",
            install={"pip": "requirements.txt"},
            description="A tool to find open S3 buckets and dump their contents",
        )

    def run(self):
        os.chdir(self.full_path)
        prompt = get_prompt()
        user_domains = prompt.text("Enter one or more domains", validator=_validate_domains)
        txt_path = os.path.join(INSTALL_DIR, "s3_domains.txt")
        with open(txt_path, "w", encoding="utf-8") as domains_file:
            for domain in user_domains.split():
                domains_file.write(domain)
        return os.system(f"python3 s3scanner.py {txt_path}")


s3scanner = S3scannerRepo()
