import sqlite3

import database
import integrity


def test_genesis_and_linkage_are_valid(monkeypatch, tmp_path):
    db_path = tmp_path / "legacy.db"
    monkeypatch.setattr(database, "DB_PATH", str(db_path))
    database.init_db()
    database.add_evidence("ACT-TEST", "file.txt", "storage/file.txt", "document", 1, "a" * 64, 0, "Inconclusive")
    integrity.add_custody_block("ACT-TEST", "REGISTERED", "tester", "a" * 64)
    valid, message = integrity.validate_chain()
    assert valid, message

    with sqlite3.connect(db_path) as connection:
        connection.execute("UPDATE chain_of_custody SET previous_hash = ? WHERE block_index = 0", ("b" * 64,))
        connection.commit()
    valid, message = integrity.validate_chain()
    assert not valid
    assert "Genesis" in message
