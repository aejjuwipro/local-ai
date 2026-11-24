import json
import os
import re
import shutil
import stat
import sys
from collections import Counter
from dotenv import load_dotenv
from git import Repo
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

load_dotenv()
GITHUB_OWNER = os.getenv("GITHUB_OWNER")
SSH_KEY_PATH = os.getenv("SSH_KEY_PATH")
BASE_CLONE_DIR = os.getenv("CLONE_DIR", "./cloned_repos")
LOCAL_AI_API_URL = os.getenv("LOCAL_AI_API_URL", "http://127.0.0.1:8000").rstrip("/")
LOCAL_AI_API_KEY = os.getenv("LOCAL_AI_API_KEY")
LOCAL_AI_PROJECT_ID = os.getenv("LOCAL_AI_PROJECT_ID")

TARGET_FILES = {
    "package.json", "requirements.txt", "pyproject.toml", "Pipfile",
    "pom.xml", "build.gradle", "Cargo.toml", "go.mod", "composer.json",
    "Gemfile", "Dockerfile", "docker-compose.yml"
}

def remove_readonly(func, path, _):
    os.chmod(path, stat.S_IWRITE)
    func(path)

# --- AGENT 1: Strict Repo Name Extractor ---
def extract_repo_name(user_prompt: str) -> str | None:
    """Extract an explicit GitHub repository name without making an LLM call."""
    owner_repo = re.search(r"(?<![\w.-])([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)(?![\w.-])", user_prompt)
    if owner_repo:
        return owner_repo.group(1)

    named_repo = re.search(
        r"\b(?:repo|repository)(?:\s+(?:named|called))?\s+[`\"']?([A-Za-z0-9_.-]+)",
        user_prompt,
        flags=re.IGNORECASE,
    )
    if named_repo:
        candidate = named_repo.group(1)
        if candidate.lower() not in {"my", "the", "this", "a", "please"}:
            return candidate

    hyphenated_repo = re.search(
        r"\b(?:in|for)\s+[`\"']?([A-Za-z0-9_.-]*-[A-Za-z0-9_.-]+)",
        user_prompt,
        flags=re.IGNORECASE,
    )
    if hyphenated_repo:
        return hyphenated_repo.group(1)
    return None

# --- TOOL: SSH Git Clone & Fingerprint Scanner ---
def clone_and_scan_ssh(repo_name: str) -> str:
    """Builds the SSH URL and dynamic clone path from repo_name, clones, and scans."""
    # Extract clean repo name (handles both 'my-repo' and 'owner/my-repo')
    clean_repo_name = repo_name.split("/")[-1]
    target_dir = os.path.join(BASE_CLONE_DIR, clean_repo_name)

    if "/" in repo_name:
        ssh_url = f"git@github.com:{repo_name}.git"
    else:
        if not GITHUB_OWNER:
            raise ValueError("GITHUB_OWNER is missing in .env")
        ssh_url = f"git@github.com:{GITHUB_OWNER}/{repo_name}.git"

    # Ensure base directory exists and clear any previous clone of this specific repo
    os.makedirs(BASE_CLONE_DIR, exist_ok=True)
    if os.path.exists(target_dir):
        shutil.rmtree(target_dir, onerror=remove_readonly)

    git_env = {}
    if SSH_KEY_PATH:
        expanded_key = os.path.expanduser(SSH_KEY_PATH)
        git_env["GIT_SSH_COMMAND"] = f'ssh -i "{expanded_key}" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new'

    print(f"📥 Cloning {ssh_url} into {target_dir}...")
    Repo.clone_from(ssh_url, target_dir, depth=1, env=git_env)

    ext_counts = Counter()
    extracted_configs = []

    for root, dirs, files in os.walk(target_dir):
        dirs[:] = [d for d in dirs if d not in {".git", "node_modules", "venv", "__pycache__", "dist", "build"}]
        for file in files:
            ext = os.path.splitext(file)[1].lower()
            if ext:
                ext_counts[ext] += 1
            if file in TARGET_FILES:
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, target_dir)
                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        extracted_configs.append(f"--- FILE: {rel_path} ---\n{f.read(3000)}")
                except Exception:
                    pass

    # Optional: Remove this line if you want to keep ./cloned_repos/<repo_name> cached locally
    shutil.rmtree(target_dir, onerror=remove_readonly)

    summary = f"Repository: {clean_repo_name}\nFile Extensions: {dict(ext_counts.most_common(15))}\n\n"
    summary += "\n\n".join(extracted_configs[:8])
    return summary


# --- AGENT 2: Tech Stack Analyzer ---
def analyze_tech_stack(repo_name: str, scan_data: str) -> dict:
    """Ask the Local-AI project chat API to analyze the scan with project RAG evidence."""
    if not LOCAL_AI_API_KEY:
        raise RuntimeError("LOCAL_AI_API_KEY is missing; set it in .env or the environment")
    if not LOCAL_AI_PROJECT_ID:
        raise RuntimeError("LOCAL_AI_PROJECT_ID is missing; set the ID of the indexed project")
    if not re.fullmatch(r"[0-9a-f]{32}", LOCAL_AI_PROJECT_ID):
        raise RuntimeError("LOCAL_AI_PROJECT_ID must be a 32-character project ID from Local-AI")

    question = (
        f"Analyze the technology stack for GitHub repository {repo_name}. "
        "Use the scan details below to identify candidate technologies, and use "
        "the selected Local-AI project's retrieved documents as the evidence "
        "boundary. List technologies only when supported by that evidence; cite "
        "the source documents. If the project does not contain evidence for this "
        "repository, say so rather than guessing.\n\n"
        f"Repository scan details:\n{scan_data[:16_000]}"
    )
    if len(question) > 20_000:
        question = question[:20_000]

    request = Request(
        f"{LOCAL_AI_API_URL}/api/v1/projects/{LOCAL_AI_PROJECT_ID}/chat",
        data=json.dumps({"question": question}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {LOCAL_AI_API_KEY}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=180) as response:
            result = json.load(response)
    except HTTPError as exc:
        # Avoid echoing request headers or the configured API key in errors.
        detail = exc.read(1000).decode("utf-8", errors="replace")
        raise RuntimeError(f"Local-AI API returned HTTP {exc.code}: {detail}") from None
    except URLError as exc:
        raise RuntimeError(f"Could not reach Local-AI API at {LOCAL_AI_API_URL}: {exc.reason}") from None

    return result

# --- MAIN AGENT ENTRYPOINT ---
def run_github_agent(user_prompt: str) -> str:
    repo_name = extract_repo_name(user_prompt)
    
    # Strict Guardrail
    if not repo_name:
        return "no repo specified"

    scan_data = clone_and_scan_ssh(repo_name)
    result = analyze_tech_stack(repo_name, scan_data)
    sources = ", ".join(item.get("source", "unknown") for item in result.get("sources", []))
    source_line = f"\nSources: {sources}" if sources else "\nSources: none"
    return (
        f"Local-AI project: {result.get('project_name', LOCAL_AI_PROJECT_ID)}"
        f"\nEvidence status: {result.get('evidence_status', 'unknown')}"
        f"{source_line}\n\n{result.get('answer', 'No answer returned.')}"
    )

if __name__ == "__main__":
    prompt = " ".join(sys.argv[1:]).strip()
    if not prompt:
        raise SystemExit(
            'Usage: python agents/ssh_repo_agent.py "Analyze repo owner/repository-name"'
        )
    print(run_github_agent(prompt))
