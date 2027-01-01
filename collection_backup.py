"""Timestamped copies of the collection's data files, and putting one back."""
import os
import re
import shutil
from datetime import datetime
from typing import Dict, List

NAME = re.compile(r"\d{8}-\d{6}-\d{6}")


class CollectionBackup:
    def __init__(self, folder: str, keep: int = 50):
        self.folder = folder
        self.keep = keep

    def create(self, files: Dict[str, str], reason: str = "") -> str:
        """Copy each existing file; `files` maps a stable name to its path."""
        name = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        target = os.path.join(self.folder, name)
        os.makedirs(target)
        for label, path in files.items():
            if os.path.exists(path):
                shutil.copy2(path, os.path.join(target, label))
        with open(os.path.join(target, "reason.txt"), "w") as f:
            f.write(reason)
        for old in self._names()[self.keep:]:
            shutil.rmtree(os.path.join(self.folder, old))
        return name

    def list(self) -> List[Dict]:
        backups = []
        for name in self._names():
            try:
                with open(os.path.join(self.folder, name, "reason.txt")) as f:
                    reason = f.read()
            except OSError:
                reason = ""
            when = datetime.strptime(name, "%Y%m%d-%H%M%S-%f")
            backups.append({"name": name, "created": when.isoformat(" ", "seconds"), "before": reason})
        return backups

    def restore(self, name: str, files: Dict[str, str]) -> None:
        """Make the files match the backup, including files that didn't exist then."""
        if name not in self._names():
            raise ValueError("No backup with that name.")
        for label, path in files.items():
            saved = os.path.join(self.folder, name, label)
            if os.path.exists(saved):
                shutil.copy2(saved, path)
            elif os.path.exists(path):
                os.remove(path)

    def _names(self) -> List[str]:
        """Newest first; ignores anything in the folder that isn't a backup."""
        if not os.path.isdir(self.folder):
            return []
        return sorted((n for n in os.listdir(self.folder) if NAME.fullmatch(n)), reverse=True)
