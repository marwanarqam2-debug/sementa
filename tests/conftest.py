import pathlib

import pytest

from sementa.store import Store


@pytest.fixture()
def store(tmp_path: pathlib.Path) -> Store:
    instance = Store(tmp_path / "collection.db", actor="curator")
    yield instance
    instance.close()
