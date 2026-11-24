import os
import shutil
import stat
from collections import Counter
from dotenv import load_dotenv
from git import Repo
import ollama

# 1. Load environment variables
load_dotenv()
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
REPO_URL = os.getenv("REPO_URL")
CLONE_DIR = os.getenv("CLONE_DIR", "./temp_repo")
MODEL = "qwen3.5:4b"

# Files that reveal frameworks, dependencies, and infrastructure
TARGET_FILES = {
    "package.json", "requirements.txt", "pyproject.toml", "Pipfile",
    "pom.xml", "build.gradle", "Cargo.toml", "go.mod", "composer.json",
    "Gemfile", "Dockerfile", "docker-compose.yml", ".github"
}

def remove_readonly(func, path, _):
    """Helper to delete read-only .git files on Windows/Linux."""
    os.chmod(path, stat.S_IWRITE)
    func(path)

def clone_and_scan_repo(repo_url: str, token: str, target_dir: str) -> str:
    """Clones the repo using .env credentials and extracts tech fingerprints."""
    if os.path.exists(target_dir):
        shutil.rmtree(target_dir, onerror=remove_readonly)

    # Inject token into HTTPS URL for private repo authentication
    auth_url = repo_url
    if token and repo_url.startswith("https://"):
        auth_url = repo_url.replace("https://", f"https://{token}@")

    print(f"📥 Cloning {repo_url}...")
    Repo.clone_from(auth_url, target_dir, depth=1)  # depth=1 for a fast shallow clone

    ext_counts = Counter()
    extracted_configs = []

    for root, dirs, files in os.walk(target_dir):
        # Skip heavy/irrelevant folders
        dirs[:] = [d for d in dirs if d not in {".git", "node_modules", "venv", "__pycache__", "dist", "build"}]
        
        for file in files:
            ext = os.path.splitext(file)[1].lower()
            if ext:
                ext_counts[ext] += 1

            # Read key dependency/config files (limit to first 3,000 chars per file)
            if file in TARGET_FILES:
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, target_dir)
                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read(3000)
                        extracted_configs.append(f"--- FILE: {rel_path} ---\n{content}")
                except Exception:
                    pass

    # Clean up cloned repository after scanning
    shutil.rmtree(target_dir, onerror=remove_readonly)

    summary = f"File Extension Counts: {dict(ext_counts.most_common(15))}\n\n"
    summary += "\n\n".join(extracted_configs[:8])  # Cap at 8 config files to fit context window
    return summary

def analyze_tech_stack(repo_fingerprint: str) -> str:
    """Runs the local LLM agent to identify technologies from the scanned data."""
    system_prompt = """
    You are a Senior Solutions Architect. Analyze the provided repository file extensions 
    and dependency files. Identify the exact technologies used across these categories:
    1. Programming Languages
    2. Frameworks & Libraries
    3. Databases & Storage (if evident)
    4. DevOps, Containerization & CI/CD
    
    Output a clean, structured Markdown breakdown. Only list technologies supported by evidence in the files.
    """

    response = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Repository Scan Data:\n\n{repo_fingerprint}"}
        ],
        options={"temperature": 0.1}
    )
    return response["message"]["content"]

if __name__ == "__main__":
    if not REPO_URL:
        raise ValueError("Missing REPO_URL in .env file.")

    scan_data = clone_and_scan_repo(REPO_URL, GITHUB_TOKEN, CLONE_DIR)
    print("🧠 Agent is analyzing the tech stack...\n")
    report = analyze_tech_stack(scan_data)
    print(report)
