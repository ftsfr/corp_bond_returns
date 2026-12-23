"""The download is checked, and a failed one does not replace the panel. No network, no data."""

import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pull_open_source_bond as pull


class FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def raise_for_status(self):
        pass

    def iter_content(self, chunk_size):
        yield b"something else"


def test_a_file_that_is_not_the_release_is_refused(tmp_path, monkeypatch):
    (tmp_path / pull.FILENAME).write_bytes(b"old panel")
    monkeypatch.setattr(pull.requests, "get", lambda *args, **kwargs: FakeResponse())
    with pytest.raises(ValueError, match="is not the file"):
        pull.pull_bond_panel(tmp_path)
    assert [p.name for p in tmp_path.iterdir()] == [pull.FILENAME]
    assert (tmp_path / pull.FILENAME).read_bytes() == b"old panel"


def test_the_panel_is_taken_from_the_archive(tmp_path):
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as z:
        z.writestr(f"folder/{pull.PANEL}", b"panel")
        z.writestr("folder/README.txt", b"readme")
    pull.extract(tmp_path / "a.zip", tmp_path)
    assert (tmp_path / pull.FILENAME).read_bytes() == b"panel"
    assert (tmp_path / "corporate_bond_returns_README.txt").read_bytes() == b"readme"
