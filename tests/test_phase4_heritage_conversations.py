"""Phase 4 tests: songs archive, folklore, cultural heritage, and daily conversations."""

from pathlib import Path

from pangwalilang.conversations import ConversationDatabase
from pangwalilang.culture import CultureArchive
from pangwalilang.folklore import FolkloreArchive
from pangwalilang.songs import SongArchive
from pangwalilang.validation import validate_heritage_and_conversations

ROOT = Path(__file__).resolve().parent.parent


def test_heritage_and_conversations_validate():
    report = validate_heritage_and_conversations(ROOT / "data")
    assert report.is_valid, f"Validation errors: {report.errors}"
    assert report.checked_records == 12


def test_songs_archive_no_fabricated_lyrics():
    songs = SongArchive(ROOT / "data")
    assert len(songs.list_traditions()) == 4
    folk = songs.search("Killara")
    assert len(folk) == 1
    assert folk[0]["original_lyrics"] == ""
    assert folk[0]["recording_metadata"]["lyrics_status"] == "metadata_only_pending_transcription"


def test_folklore_and_culture():
    folklore = FolkloreArchive(ROOT / "data")
    assert len(folklore.list_all()) == 2
    assert len(folklore.search("khadeṛā")) == 1

    culture = CultureArchive(ROOT / "data")
    jukaru = culture.search("Jukaru")
    assert len(jukaru) == 1
    assert any("Silah" in c for c in jukaru[0]["key_customs"])


def test_conversations_transparency():
    conv = ConversationDatabase(ROOT / "data")
    assert len(conv.list_domains()) == 13
    assert len(conv.list_records()) == 2
    assert "greetings" in conv.pending_domains()
