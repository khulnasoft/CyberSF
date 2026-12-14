import os
from typing import Optional

from cybersf.core.prompt import get_prompt
from cybersf.core.repo import GitHubRepo


def _validate_query(value: str) -> Optional[str]:
    if not value:
        return "Search query is required"
    return None


class GitgraberRepo(GitHubRepo):
    def __init__(self):
        super().__init__(
            path="hisxo/gitGraber",
            install={"pip": "requirements.txt"},
            description="Search and find sensitive data in real time for GitHub",
        )

    def run(self):
        os.chdir(self.full_path)
        wordlists_path = os.path.join(self.full_path, "wordlists")
        prompt = get_prompt()
        user_query = prompt.text("Enter a search query", validator=_validate_query)
        keyword_files = [
            f
            for f in os.listdir(wordlists_path)
            if os.path.isfile(os.path.join(wordlists_path, f))
        ]
        user_keywords = prompt.text(
            "Enter a keywords path", default="keywords.txt"
        )
        keywords_path = os.path.join(wordlists_path, user_keywords)
        if prompt.confirm("Do you want to add a GitHub token?", default=False):
            github_token = prompt.text("Enter a GitHub token", password=True)
            os.environ["GITHUB_TOKENS"] = f"['{github_token}']"
        return os.system(f"python3 gitGraber.py -k {keywords_path} -q {user_query}")


gitgraber = GitgraberRepo()
