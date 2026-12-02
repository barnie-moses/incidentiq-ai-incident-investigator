
from pathlib import Path
import subprocess

REPO_URL = "https://github.com/logpai/loghub.git"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "data" / "raw" / "loghub"

# Download every dataset folder, but not the repository metadata.
DATASET_FOLDERS = [
    "Android",
    "Apache",
    "BGL",
    "HDFS",
    "HPC",
    "Hadoop",
    "HealthApp",
    "Linux",
    "Mac",
    "OpenSSH",
    "OpenStack",
    "Proxifier",
    "Spark",
    "Thunderbird",
    "Windows",
    "Zookeeper",
]


def run_command(command):
    print("Running:", " ".join(command))
    subprocess.run(command, check=True)


def download_datasets():
    # Create the output directory if it doesn't exist
    OUTPUT_DIR.parent.mkdir(parents=True, exist_ok=True)

    if not (OUTPUT_DIR / ".git").exists():
        run_command([
            "git",
            "clone",
            "--filter=blob:none",
            "--no-checkout",
            REPO_URL,
            str(OUTPUT_DIR),
        ])

    run_command([
        "git",
        "-C",
        str(OUTPUT_DIR),
        "sparse-checkout",
        "set",
        *DATASET_FOLDERS,
    ])

    run_command([
        "git",
        "-C",
        str(OUTPUT_DIR),
        "checkout",
    ])

    print("\nAll selected dataset folders downloaded.")
    print(f"Saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    download_datasets()
