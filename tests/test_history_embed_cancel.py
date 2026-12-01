from iris.knowledge import wiki_note_index
from iris.storage.database import Database


def test_cancel_stops_pending_note_embedding_between_requests(tmp_path, monkeypatch):
    db = Database(tmp_path / "history.db")
    wiki_note_index.ensure_note_schema(db)
    for index in range(3):
        db._execute(
            "INSERT INTO wiki_notes(rel_path, title, body, folder) VALUES(?, ?, ?, ?)",
            (f"note-{index}.md", f"note {index}", "body", ""),
        )
    db._commit()
    monkeypatch.setattr(wiki_note_index, "sync_knowledge_notes", lambda *_: 0)
    calls = []
    monkeypatch.setattr(wiki_note_index, "embed_note", lambda _db, note_id, *_: calls.append(note_id) or 1)
    embedder = type("Embedder", (), {"model": "test"})()
    assert wiki_note_index.embed_pending_notes(db, object(), embedder, cancelled=lambda: bool(calls)) == 1
    assert len(calls) == 1
