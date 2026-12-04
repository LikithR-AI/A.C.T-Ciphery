import asyncio

from backend.app.storage.local import LocalStorage


def test_upload_is_confined_and_hashed(tmp_path):
    storage = LocalStorage(tmp_path)
    class FakeUpload:
        filename = "../../unsafe.txt"

        def __init__(self):
            self.done = False

        async def read(self, _size):
            if self.done:
                return b""
            self.done = True
            return b"evidence"

        async def close(self):
            return None

    upload = FakeUpload()
    saved = asyncio.run(storage.save_upload(upload))
    assert saved["sha256"]
    assert saved["path"].is_file()
    assert tmp_path.resolve() in saved["path"].resolve().parents
    saved["path"].unlink()
