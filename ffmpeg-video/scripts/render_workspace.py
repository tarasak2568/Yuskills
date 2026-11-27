"""Stage render outputs on their destination volume before publishing them."""

from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import tempfile
from uuid import uuid4


@contextmanager
def render_workspace(parent):
    if os.name == "nt":
        # Moving a finished file preserves its ACL. Inherit the destination
        # folder's permissions so a render worker can deliver a readable file.
        work = Path(parent) / (".render-" + uuid4().hex)
        work.mkdir()
        try:
            yield work.resolve()
        finally:
            shutil.rmtree(work)
    else:
        with tempfile.TemporaryDirectory(dir=parent) as tmp:
            yield Path(tmp).resolve()
