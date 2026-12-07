"""Start an edit from the original template or a reusable creator profile."""
import argparse
import os
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def profile_files(profile):
    if profile == "original":
        return {Path("spec.py"): ROOT / "templates/spec_template.py"}

    folder = Path(profile).expanduser()
    if not folder.is_dir() and profile == folder.name:
        folder = ROOT / "profiles" / profile
    files = {Path("spec.py"): folder / "spec_template.py",
             Path("PROFILE.md"): folder / "PROFILE.md"}
    if (folder / "scenes.py").is_file():
        files[Path("scenes.py")] = folder / "scenes.py"
    for sheet in sorted((folder / "styles").glob("*.css")):
        files[Path("styles") / sheet.name] = sheet
    for source in files.values():
        if not source.is_file():
            raise ValueError(f"Missing profile file: {source}")
    return files


def create_project(destination, profile):
    files = profile_files(profile)
    target = destination.expanduser().absolute()
    if os.path.lexists(target):
        raise ValueError(f"Project path already exists: {target}. Choose a new directory.")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        staged = Path(temp) / "project"
        for relative, source in files.items():
            output = staged / relative
            output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, output)
        # Reserve the name exclusively, then publish all project files together.
        target.mkdir()
        staged.replace(target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new project directory")
    parser.add_argument("--profile", default="original", help="original, field-notes, or a profile directory")
    args = parser.parse_args()
    try:
        print(create_project(args.directory, args.profile))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
