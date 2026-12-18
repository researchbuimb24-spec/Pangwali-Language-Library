"""Phase 12 tests: Digital Language Portal backend APIs, auth, privacy, and frontend assets."""

import json
import shutil
import threading
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from pangwalilang.server import create_server

ROOT = Path(__file__).resolve().parent.parent


def _http_request(url: str, method: str = "GET", body: dict | None = None, headers: dict | None = None):
    req_headers = dict(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        req_headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, raw, resp.headers.get("Content-Type", "")
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8")
        return err.code, raw, err.headers.get("Content-Type", "")


def test_portal_live_http_endpoints_and_privacy(tmp_path):
    data_copy = tmp_path / "data"
    shutil.copytree(ROOT / "data", data_copy)

    server, _ = create_server(
        host="127.0.0.1",
        port=0,
        data_dir=data_copy,
        researcher_token="test-secret-token-123",
    )
    port = server.server_address[1]
    base = f"http://127.0.0.1:{port}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        # 1. Static frontend assets & accessibility/responsive checks
        status, html, ctype = _http_request(f"{base}/")
        assert status == 200
        assert "text/html" in ctype
        assert "Preserving Pangwali. Connecting Generations." in html
        assert 'aria-live="polite"' in html

        status, css, _ = _http_request(f"{base}/styles.css")
        assert status == 200
        assert "@media (max-width: 900px)" in css

        status, js, _ = _http_request(f"{base}/app.js")
        assert status == 200
        assert "/api/dictionary" in js

        # 2. Dictionary APIs
        status, raw, _ = _http_request(f"{base}/api/dictionary?q=water&part_of_speech=noun")
        assert status == 200
        d_res = json.loads(raw)
        assert d_res["count"] >= 1
        assert d_res["results"][0]["native_speaker_verified"] is False

        status, raw, _ = _http_request(f"{base}/api/dictionary/PANG-000001")
        assert status == 200
        assert json.loads(raw)["takri"] == "𑚞𑚫𑚌𑚦𑚭𑚪𑚯"

        status, _, _ = _http_request(f"{base}/api/dictionary/PANG-999999")
        assert status == 404

        # 3. Scripts & Translation APIs
        status, raw, _ = _http_request(
            f"{base}/api/scripts/convert",
            method="POST",
            body={"text": "पंगवाड़ी", "target": "takri"},
        )
        assert status == 200
        assert json.loads(raw)["output"] == "𑚞𑚫𑚌𑚦𑚭𑚪𑚯"

        status, raw, _ = _http_request(f"{base}/api/translation?text=unknown_xyz&target=pangwali")
        assert status == 200
        assert json.loads(raw)["status"] == "translation_unavailable"

        # 4. Dialects, Grammar & Literature APIs
        status, raw, _ = _http_request(f"{base}/api/dialects/compare?word={urllib.parse.quote('पोणि')}")
        assert status == 200
        assert json.loads(raw)["has_dialect_specific_evidence"] is False

        status, raw, _ = _http_request(
            f"{base}/api/grammar/analyze",
            method="POST",
            body={"sentence": "टन बइ लेउड़"},
        )
        assert status == 200
        assert json.loads(raw)["attested_token_count"] == 1

        status, raw, _ = _http_request(f"{base}/api/literature/books/BOOK-MANIHELU-EXCERPTS")
        assert status == 200
        assert json.loads(raw)["checksum_valid"] is True

        # 5. Community submission & consent + privacy protections
        status, _, _ = _http_request(
            f"{base}/api/community/submit",
            method="POST",
            body={
                "submission_type": "vocabulary",
                "headword": "testword",
                "contributor_name": "Private Speaker Name",
                "consent_granted": False,
                "source_info": "Field note",
            },
        )
        assert status == 400

        status, raw, _ = _http_request(
            f"{base}/api/community/submit",
            method="POST",
            body={
                "submission_type": "vocabulary",
                "headword": "testword",
                "romanization": "testword",
                "english_meaning": ["test"],
                "dialect": "sach",
                "contributor_name": "Private Speaker Name",
                "is_native_speaker": True,
                "consent_granted": True,
                "source_info": "Field note",
            },
        )
        assert status == 201
        sub = json.loads(raw)
        assert sub["verification_status"] == "community_submitted"
        assert sub["native_speaker_verified"] is False
        assert "Private Speaker Name" not in raw

        status, raw, _ = _http_request(f"{base}/api/community/summary")
        assert status == 200
        assert "Private Speaker Name" not in raw
        assert json.loads(raw)["total_submissions"] == 1

        # 6. Researcher Auth & RBAC enforcement
        status, _, _ = _http_request(f"{base}/api/research/submissions")
        assert status == 401

        status, raw, _ = _http_request(
            f"{base}/api/research/submissions",
            headers={"Authorization": "Bearer test-secret-token-123"},
        )
        assert status == 200
        assert len(json.loads(raw)["submissions"]) == 1

        # Non-native reviewer cannot mark verified (403)
        status, _, _ = _http_request(
            f"{base}/api/research/review",
            method="POST",
            headers={"Authorization": "Bearer test-secret-token-123"},
            body={
                "target_id": sub["submission_id"],
                "reviewer_name": "Non-native Editor",
                "is_native_speaker": False,
                "decision": "verified",
            },
        )
        assert status == 403

        # Native speaker reviewer can mark verified (201)
        status, raw, _ = _http_request(
            f"{base}/api/research/review",
            method="POST",
            headers={"Authorization": "Bearer test-secret-token-123"},
            body={
                "target_id": sub["submission_id"],
                "reviewer_name": "Native Elder",
                "is_native_speaker": True,
                "decision": "verified",
                "notes": "Verified in Sach.",
            },
        )
        assert status == 201
        assert json.loads(raw)["review"]["decision"] == "verified"

        # Public researcher dashboard still separates published-source (60) vs native-verified (0)
        status, raw, _ = _http_request(f"{base}/api/research/dashboard")
        assert status == 200
        dash = json.loads(raw)
        assert dash["vocabulary"]["total_published_source_attested"] == 60
        assert dash["vocabulary"]["native_speaker_verified"] == 0
    finally:
        server.shutdown()
        server.server_close()
