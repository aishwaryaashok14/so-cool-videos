"""Install a complete standalone copy of Make a Reel into a Codex skill location."""
import argparse
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory


def contents(directory):
    return {
        path.relative_to(directory): path.read_bytes()
        for path in directory.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    location = parser.add_mutually_exclusive_group(required=True)
    location.add_argument("--project", type=Path, help="target project directory")
    location.add_argument("--user", action="store_true", help="install for this user")
    args = parser.parse_args()
    root = Path.home() if args.user else args.project.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"Project directory does not exist: {root}")
    source = Path(__file__).resolve().parent / "plugins/reel-studio/skills/make-a-reel"
    target = root / ".agents/skills" / source.name
    if target.exists() or target.is_symlink():
        if target.is_dir() and contents(source) == contents(target):
            print(f"Already installed: {target}")
            return
        parser.exit(1, f"A different copy exists at {target}. Move it aside before installing.\n")
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp) / source.name
        shutil.copytree(source, staged, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        staged.rename(target)
    print(f"Installed Make a Reel at {target}")


if __name__ == "__main__":
    main()
