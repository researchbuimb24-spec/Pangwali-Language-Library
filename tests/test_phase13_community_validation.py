"""Phase 13 tests: multi-review conflicts, audio uploads, consent withdrawal, privacy, audit trails, and APIs."""

import base64
import json
import shutil
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from pangwalilang.community import CommunityValidationSystem, validate_audio_bytes
from pangwalilang.field_research import FieldResearchManager
from pangwalilang.server import create_server

ROOT = Path(__file__).resolve().parent.parent


def _sample_wav_bytes() -> bytes:
    # Minimal valid RIFF/WAVE header + PCM frames for audio magic-byte validation tests
    return b"RIFF" + b"\x24\x00\x00\x00" + b"WAVEfmt " + b"\x10\x00\x00\x00" + b"\x00" * 20


def _http(url: str, method: str = "GET", body: dict | None = None, headers: dict | None = None):
    hdrs = dict(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


def test_multiple_reviews_and_conflicting_decisions(tmp_path):
    data_copy = tmp_path / "data"
    shutil.copytree(ROOT / "data", data_copy)
    comm = CommunityValidationSystem(data_dir=data_copy)
    field = FieldResearchManager(data_dir=data_copy)

    # 1. Submission multi-review conflict
    sub = comm.submit_vocabulary(
        headword="candidate_word",
        romanization="candidate",
        english_meaning=["gloss a"],
        dialect="sach",
        contributor_name="Speaker 1",
        is_native_speaker=True,
        consent_granted=True,
        source_info="Elicitation",
    )
    comm.assign_reviewer(
        target_id=sub["submission_id"],
        reviewer_name="Native Reviewer 1",
        is_native_speaker=True,
        assigned_by="Lead Linguist",
    )
    comm.review_record(
        target_id=sub["submission_id"],
        reviewer_name="Native Reviewer 1",
        is_native_speaker=True,
        decision="verified",
        reason="Confirmed in Sach",
    )
    comm.review_record(
        target_id=sub["submission_id"],
        reviewer_name="Native Reviewer 2",
        is_native_speaker=True,
        decision="needs_review",
        reason="Different sense in Killar",
    )

    status = comm.get_submission_status(sub["submission_id"])
    assert status["has_conflicting_reviews"] is True
    assert status["verification_status"] == "under_review"
    assert status["native_speaker_verified"] is False
    assert comm.detect_conflicts()["conflict_count"] == 1

    # 2. Dictionary campaign conflicting meaning & regional disagreement reports
    field.submit_dictionary_verification(
        entry_id="PANG-000006",
        native_pronunciation="poṇi",
        meaning_confirmation="confirmed",
        regional_variety="killar",
        native_speaker_reviewer="Reviewer Killar",
        is_native_speaker=True,
        consent_granted=True,
        apply_to_dictionary=False,
    )
    field.submit_dictionary_verification(
        entry_id="PANG-000006",
        native_pronunciation="pāṇi",
        meaning_confirmation="needs_revision",
        alternative_meanings=["spring water"],
        regional_variety="sach",
        native_speaker_reviewer="Reviewer Sach",
        is_native_speaker=True,
        consent_granted=True,
        apply_to_dictionary=True,  # Must NOT promote due to conflict
    )
    conflicts = field.detect_dictionary_campaign_conflicts()
    assert len(conflicts["conflicting_meaning_reports"]) == 1
    assert len(conflicts["regional_disagreement_reports"]) == 1


def test_audio_upload_validation_and_consent_withdrawal(tmp_path):
    data_copy = tmp_path / "data"
    shutil.copytree(ROOT / "data", data_copy)
    comm = CommunityValidationSystem(data_dir=data_copy)

    # Reject invalid / spoofed / synthetic audio
    with pytest.raises(ValueError, match="Invalid WAV"):
        validate_audio_bytes(b"NOT_A_REAL_WAV_FILE", "wav")

    with pytest.raises(ValueError, match="Synthetic"):
        comm.upload_pronunciation_audio(
            target_id="PANG-000006",
            audio_bytes=_sample_wav_bytes(),
            audio_format="wav",
            transcription="poṇi",
            contributor_name="Bot",
            consent_granted=True,
            is_synthetic=True,
        )

    rec = comm.upload_pronunciation_audio(
        target_id="PANG-000006",
        audio_bytes=_sample_wav_bytes(),
        audio_format="wav",
        dialect="killar",
        transcription="poṇi",
        ipa_candidate="poɳi",
        ipa_validated=False,
        contributor_name="Private Speaker",
        is_native_speaker=True,
        consent_granted=True,
    )
    stored_file = data_copy / rec["stored_file_path"]
    assert stored_file.exists()
    assert rec["ipa"] is None
    assert rec["ipa_candidate"] == "poɳi"

    # Withdraw consent -> deletes audio file, redacts payload, blocks subsequent verification
    wd = comm.withdraw_consent(target_id=rec["submission_id"], actor="Private Speaker", reason="Privacy request")
    assert wd["consent_withdrawn"] is True
    assert not stored_file.exists()

    st = comm.get_submission_status(rec["submission_id"])
    assert st["consent_withdrawn"] is True
    assert st["verification_status"] == "rejected"

    with pytest.raises(ValueError, match="withdrawn"):
        comm.review_record(
            target_id=rec["submission_id"],
            reviewer_name="Native Elder",
            is_native_speaker=True,
            decision="verified",
        )


def test_contributor_privacy_regional_isolation_and_http_routes(tmp_path):
    data_copy = tmp_path / "data"
    shutil.copytree(ROOT / "data", data_copy)
    comm = CommunityValidationSystem(data_dir=data_copy)
    field = FieldResearchManager(data_dir=data_copy)

    # Privacy-controlled contributor profiles
    anon = comm.register_contributor(
        display_handle="Real Name Kept Private",
        is_native_speaker=True,
        voluntary_regional_affiliation="sach",
        privacy_level="anonymous",
    )
    assert anon["contributor_id"].startswith("CONTRIB-")
    public_list = comm.list_contributors(include_private=False)
    assert public_list[0]["display_handle"] == "Anonymous Contributor"
    assert "Real Name Kept Private" not in json.dumps(public_list)

    # Regional isolation
    reg = field.collect_regional_item(
        dialect_id="dharwasi",
        aspect="alternative_spellings",
        pangwali_form="regional_form",
        contributor_name="Dharwas Speaker",
        is_native_speaker=True,
        consent_granted=True,
    )
    assert reg["applies_only_to_recorded_dialect"] is True
    assert len(field.list_regional_items("killar")["killar"]) == 0

    # Live HTTP checks for Phase 13 endpoints
    server, _ = create_server(host="127.0.0.1", port=0, data_dir=data_copy, researcher_token="tok-13")
    base = f"http://127.0.0.1:{server.server_address[1]}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        st, reg_res = _http(
            f"{base}/api/community/register",
            method="POST",
            body={"display_handle": "Elder", "is_native_speaker": True, "privacy_level": "pseudonymous"},
        )
        assert st == 201
        assert reg_res["privacy_level"] == "pseudonymous"

        b64_wav = base64.b64encode(_sample_wav_bytes()).decode("ascii")
        st, aud_res = _http(
            f"{base}/api/community/audio-upload",
            method="POST",
            body={
                "target_id": "PANG-000006",
                "audio_base64": b64_wav,
                "audio_format": "wav",
                "dialect": "killar",
                "transcription": "poṇi",
                "contributor_name": "Hidden Name",
                "is_native_speaker": True,
                "consent_granted": True,
            },
        )
        assert st == 201
        assert "Hidden Name" not in json.dumps(aud_res)

        st, sub_st = _http(f"{base}/api/community/status?id={aud_res['submission_id']}")
        assert st == 200
        assert sub_st["verification_status"] == "community_submitted"

        # Conflicts endpoint requires auth
        st, _ = _http(f"{base}/api/research/conflicts")
        assert st == 401
        st, conf_res = _http(f"{base}/api/research/conflicts", headers={"Authorization": "Bearer tok-13"})
        assert st == 200
        assert "submission_conflicts" in conf_res

        st, _ = _http(
            f"{base}/api/community/withdraw-consent",
            method="POST",
            body={"target_id": aud_res["submission_id"], "actor": "Hidden Name"},
        )
        assert st == 200
    finally:
        server.shutdown()
        server.server_close()
