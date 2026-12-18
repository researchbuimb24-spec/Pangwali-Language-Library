"""HTTP REST API and Digital Language Portal server for PangwaliLang."""

from __future__ import annotations

import hmac
import json
import mimetypes
import os
import secrets
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from pangwalilang import Pangwali
from pangwalilang.storage import default_data_dir, load_json


def default_web_dir() -> Path:
    """Resolve the packaged web UI directory."""
    return Path(__file__).resolve().parent / "web"


class PortalService:
    """Stateless/thread-safe service layer backing the PangwaliLang HTTP endpoints."""

    def __init__(
        self,
        data_dir: Path | str | None = None,
        researcher_token: str | None = None,
    ) -> None:
        self.data_dir = Path(data_dir) if data_dir is not None else default_data_dir()
        env_token = os.environ.get("PANGWALILANG_RESEARCHER_TOKEN")
        self.researcher_token = researcher_token or env_token or secrets.token_urlsafe(24)

    def _pgl(self) -> Pangwali:
        return Pangwali(data_dir=self.data_dir)

    def is_authorized_researcher(self, auth_header: str | None) -> bool:
        if not auth_header or not auth_header.startswith("Bearer "):
            return False
        supplied = auth_header[len("Bearer ") :].strip()
        if not supplied:
            return False
        return hmac.compare_digest(supplied, self.researcher_token)

    def handle_get(self, path: str, query_params: dict[str, list[str]], auth_header: str | None) -> tuple[int, Any]:
        pgl = self._pgl()
        try:
            def qp(name: str, default: str = "") -> str:
                vals = query_params.get(name)
                return vals[0] if vals else default

            if path == "/api/health":
                return HTTPStatus.OK, {"status": "ok", "language": "Pangwali", "iso_639_3": "pgg"}

            if path == "/api/sources":
                sources = load_json(pgl.data_dir / "metadata" / "sources.json").get("sources", [])
                return HTTPStatus.OK, {"count": len(sources), "sources": sources}

            if path == "/api/dictionary/categories":
                cats = pgl.vocabulary.list_categories()
                counts = pgl.vocabulary.category_counts()
                return HTTPStatus.OK, {"categories": cats, "counts": counts}

            if path == "/api/dictionary":
                q = qp("q")
                search_in = qp("search_in", "all")
                cat = qp("category") or None
                pos = qp("part_of_speech") or None
                dial = qp("dialect") or None
                exact = qp("exact").lower() in ("1", "true", "yes")
                results = pgl.dictionary.advanced_search(
                    q,
                    search_in=search_in,
                    category=cat,
                    part_of_speech=pos,
                    dialect=dial,
                    exact=exact,
                )
                return HTTPStatus.OK, {"query": q, "count": len(results), "results": results}

            if path.startswith("/api/dictionary/"):
                entry_id = unquote(path[len("/api/dictionary/") :]).strip()
                entry = pgl.dictionary.get_by_id(entry_id)
                if not entry:
                    return HTTPStatus.NOT_FOUND, {"error": f"Dictionary entry '{entry_id}' not found."}
                return HTTPStatus.OK, entry

            if path == "/api/scripts/detect":
                text = qp("text")
                return HTTPStatus.OK, {"text": text, "script": pgl.scripts.detect_script(text)}

            if path == "/api/scripts/convert":
                text = qp("text")
                target = qp("target", "roman")
                source = qp("source") or None
                return HTTPStatus.OK, pgl.scripts.convert(text, target=target, source=source)

            if path == "/api/dialects":
                return HTTPStatus.OK, {
                    "dialects": pgl.dialects.list_dialects(),
                    "related_languages": pgl.dialects.related_languages(),
                }

            if path == "/api/dialects/compare":
                word = qp("word")
                if not word.strip():
                    return HTTPStatus.BAD_REQUEST, {"error": "Query parameter 'word' is required."}
                return HTTPStatus.OK, pgl.dialects.compare(word)

            if path == "/api/translation":
                text = qp("text")
                target = qp("target", "english")
                source = qp("source") or None
                match_mode = qp("match_mode", "auto")
                return HTTPStatus.OK, pgl.translation.retrieve(
                    text, target=target, source=source, match_mode=match_mode
                )

            if path == "/api/grammar":
                domain = qp("domain") or None
                rules = pgl.grammar.list_rules(domain=domain)
                return HTTPStatus.OK, {"count": len(rules), "rules": rules}

            if path == "/api/literature":
                return HTTPStatus.OK, {
                    "books": pgl.books.list_books(),
                    "works": pgl.literature.list_works(),
                    "traditions": pgl.songs.list_traditions(),
                    "songs": pgl.songs.list_songs(),
                    "folklore": pgl.folklore.list_all(),
                    "culture": pgl.culture.list_all(),
                    "conversations": {
                        "supported_domains": pgl.conversations.list_domains(),
                        "pending_domains": pgl.conversations.pending_domains(),
                        "records": pgl.conversations.list_records(),
                    },
                }

            if path.startswith("/api/literature/books/"):
                book_id = unquote(path[len("/api/literature/books/") :]).strip()
                book = pgl.books.get_book(book_id)
                if not book:
                    return HTTPStatus.NOT_FOUND, {"error": f"Book '{book_id}' not found."}
                book["checksum_valid"] = pgl.books.verify_checksum(book_id)
                return HTTPStatus.OK, book

            if path == "/api/community/summary":
                # Public summary exposes ONLY non-PII aggregate counts and submission status breakdowns.
                subs = pgl.community.list_submissions()
                recordings = pgl.community.list_recordings()
                by_type: dict[str, int] = {}
                by_status: dict[str, int] = {}
                for s in subs:
                    st = s.get("submission_type", "unknown")
                    vs = s.get("verification_status", "unknown")
                    by_type[st] = by_type.get(st, 0) + 1
                    by_status[vs] = by_status.get(vs, 0) + 1
                return HTTPStatus.OK, {
                    "total_submissions": len(subs),
                    "by_type": by_type,
                    "by_status": by_status,
                    "pronunciation_recordings": len(recordings),
                    "registered_contributors": len(pgl.community.list_contributors()),
                    "privacy_note": "Individual contributor details are restricted to authenticated researchers.",
                }

            if path == "/api/community/status":
                sid = qp("id")
                if not sid:
                    return HTTPStatus.BAD_REQUEST, {"error": "Query parameter 'id' is required."}
                status_info = pgl.community.get_submission_status(sid)
                if not status_info:
                    return HTTPStatus.NOT_FOUND, {"error": f"Submission '{sid}' not found."}
                return HTTPStatus.OK, status_info

            if path == "/api/research/dashboard":
                return HTTPStatus.OK, pgl.dashboard.summary()

            if path == "/api/research/analytics":
                return HTTPStatus.OK, pgl.corpus.statistics()

            if path == "/api/research/submissions":
                if not self.is_authorized_researcher(auth_header):
                    return HTTPStatus.UNAUTHORIZED, {"error": "Researcher Bearer authentication required."}
                return HTTPStatus.OK, {
                    "submissions": pgl.community.list_submissions(),
                    "contributors": pgl.community.list_contributors(include_private=True),
                    "assignments": pgl.community.list_assignments(),
                    "dictionary_verifications": pgl.field_research.list_dictionary_verifications(),
                    "regional_collections": pgl.field_research.list_regional_items(),
                    "conversation_queue": pgl.field_research.list_collected_conversations(),
                    "heritage_queue": pgl.field_research.list_heritage_items(),
                    "audio_recordings": pgl.field_research.list_pronunciation_records(),
                }

            if path == "/api/research/conflicts":
                if not self.is_authorized_researcher(auth_header):
                    return HTTPStatus.UNAUTHORIZED, {"error": "Researcher Bearer authentication required."}
                return HTTPStatus.OK, {
                    "submission_conflicts": pgl.community.detect_conflicts(),
                    "dictionary_campaign_conflicts": pgl.field_research.detect_dictionary_campaign_conflicts(),
                }

            if path == "/api/research/reviews":
                if not self.is_authorized_researcher(auth_header):
                    return HTTPStatus.UNAUTHORIZED, {"error": "Researcher Bearer authentication required."}
                return HTTPStatus.OK, {"reviews": pgl.community.list_reviews()}

            if path == "/api/research/audit":
                if not self.is_authorized_researcher(auth_header):
                    return HTTPStatus.UNAUTHORIZED, {"error": "Researcher Bearer authentication required."}
                return HTTPStatus.OK, pgl.quality.full_audit_report()

            return HTTPStatus.NOT_FOUND, {"error": f"Unknown API endpoint '{path}'."}
        except ValueError as exc:
            return HTTPStatus.BAD_REQUEST, {"error": str(exc)}
        finally:
            pgl.close()

    def handle_post(self, path: str, body: dict[str, Any], auth_header: str | None) -> tuple[int, Any]:
        pgl = self._pgl()
        try:
            if path == "/api/scripts/convert":
                return HTTPStatus.OK, pgl.scripts.convert(
                    str(body.get("text", "")),
                    target=str(body.get("target", "roman")),
                    source=body.get("source"),
                )

            if path == "/api/translation":
                return HTTPStatus.OK, pgl.translation.retrieve(
                    str(body.get("text", "")),
                    target=str(body.get("target", "english")),
                    source=body.get("source"),
                    match_mode=str(body.get("match_mode", "auto")),
                )

            if path == "/api/grammar/analyze":
                sentence = str(body.get("sentence", ""))
                if not sentence.strip():
                    return HTTPStatus.BAD_REQUEST, {"error": "'sentence' is required."}
                return HTTPStatus.OK, pgl.grammar.analyze(sentence)

            if path == "/api/community/submit":
                return self._submit_community(pgl, body)

            if path == "/api/community/register":
                prof = pgl.community.register_contributor(
                    display_handle=str(body.get("display_handle", "")),
                    is_native_speaker=bool(body.get("is_native_speaker", False)),
                    voluntary_regional_affiliation=body.get("voluntary_regional_affiliation"),
                    privacy_level=str(body.get("privacy_level", "pseudonymous")),
                )
                return HTTPStatus.CREATED, {
                    "contributor_id": prof["contributor_id"],
                    "privacy_level": prof["privacy_level"],
                    "is_native_speaker": prof["is_native_speaker"],
                    "voluntary_regional_affiliation": prof["voluntary_regional_affiliation"],
                }

            if path == "/api/community/withdraw-consent":
                res = pgl.community.withdraw_consent(
                    target_id=str(body.get("target_id", "")),
                    actor=str(body.get("actor", "")),
                    reason=str(body.get("reason", "Contributor withdrew consent")),
                )
                return HTTPStatus.OK, res

            if path == "/api/community/audio-upload":
                rec = pgl.community.upload_pronunciation_audio(
                    target_id=str(body.get("target_id", "")),
                    audio_base64=body.get("audio_base64"),
                    audio_format=str(body.get("audio_format", "wav")),
                    dialect=str(body.get("dialect", "general")),
                    transcription=str(body.get("transcription", "")),
                    ipa_candidate=body.get("ipa_candidate"),
                    ipa_validated=False,
                    recording_quality_status=str(body.get("recording_quality_status", "unreviewed")),
                    contributor_name=str(body.get("contributor_name", "")),
                    is_native_speaker=bool(body.get("is_native_speaker", False)),
                    consent_granted=body.get("consent_granted") is True,
                    license_name=str(body.get("license", "CC BY 4.0")),
                    source_info=str(body.get("source_info", "Human field recording upload")),
                    is_synthetic=bool(body.get("is_synthetic", False)),
                )
                return HTTPStatus.CREATED, {
                    "recording_id": rec["recording_id"],
                    "submission_id": rec["submission_id"],
                    "audio_format": rec["audio_format"],
                    "sha256_checksum": rec["sha256_checksum"],
                    "verification_status": rec["verification_status"],
                }

            if path == "/api/research/review":
                if not self.is_authorized_researcher(auth_header):
                    return HTTPStatus.UNAUTHORIZED, {"error": "Researcher Bearer authentication required."}
                decision = str(body.get("decision", ""))
                is_native = bool(body.get("is_native_speaker", False))
                if decision == "verified" and not is_native:
                    return HTTPStatus.FORBIDDEN, {
                        "error": "Only a native Pangwali speaker (is_native_speaker=true) may mark a record 'verified'."
                    }
                rev = pgl.community.review_record(
                    target_id=str(body.get("target_id", "")),
                    reviewer_name=str(body.get("reviewer_name", "")),
                    is_native_speaker=is_native,
                    decision=decision,
                    notes=str(body.get("notes", "")),
                    evidence_sources=list(body.get("evidence_sources", []) or []),
                    reason=str(body.get("reason", "")),
                    regional_variety=str(body.get("regional_variety", "general")),
                )
                return HTTPStatus.CREATED, {"review": rev}

            if path == "/api/research/assign":
                if not self.is_authorized_researcher(auth_header):
                    return HTTPStatus.UNAUTHORIZED, {"error": "Researcher Bearer authentication required."}
                asn = pgl.community.assign_reviewer(
                    target_id=str(body.get("target_id", "")),
                    reviewer_name=str(body.get("reviewer_name", "")),
                    is_native_speaker=bool(body.get("is_native_speaker", False)),
                    assigned_by=str(body.get("assigned_by", "")),
                    notes=str(body.get("notes", "")),
                )
                return HTTPStatus.CREATED, {"assignment": asn}

            if path == "/api/research/dictionary-verify":
                if not self.is_authorized_researcher(auth_header):
                    return HTTPStatus.UNAUTHORIZED, {"error": "Researcher Bearer authentication required."}
                dver = pgl.field_research.submit_dictionary_verification(
                    entry_id=str(body.get("entry_id", "")),
                    native_pronunciation=str(body.get("native_pronunciation", "")),
                    meaning_confirmation=str(body.get("meaning_confirmation", "confirmed")),
                    alternative_meanings=list(body.get("alternative_meanings", []) or []),
                    regional_variety=str(body.get("regional_variety", "general")),
                    example_sentences=list(body.get("example_sentences", []) or []),
                    native_speaker_reviewer=str(body.get("native_speaker_reviewer", "")),
                    is_native_speaker=bool(body.get("is_native_speaker", False)),
                    review_comments=str(body.get("review_comments", "")),
                    native_script_confirmation=str(body.get("native_script_confirmation", "")),
                    pronunciation_confirmation=str(body.get("pronunciation_confirmation", "confirmed")),
                    part_of_speech_confirmation=str(body.get("part_of_speech_confirmation", "confirmed")),
                    source_reference=str(body.get("source_reference", "")),
                    consent_granted=body.get("consent_granted") is True,
                    apply_to_dictionary=bool(body.get("apply_to_dictionary", False)),
                )
                return HTTPStatus.CREATED, {"verification": dver}

            return HTTPStatus.NOT_FOUND, {"error": f"Unknown API endpoint '{path}'."}
        except ValueError as exc:
            return HTTPStatus.BAD_REQUEST, {"error": str(exc)}
        finally:
            pgl.close()

    def _submit_community(self, pgl: Pangwali, body: dict[str, Any]) -> tuple[int, Any]:
        kind = str(body.get("submission_type", "")).strip().lower()
        contributor_name = str(body.get("contributor_name", "")).strip()
        is_native = bool(body.get("is_native_speaker", False))
        consent = body.get("consent_granted") is True
        dialect = str(body.get("dialect", "general")).strip() or "general"
        license_name = str(body.get("license", "CC BY-SA 4.0")).strip()
        source_info = str(body.get("source_info", "")).strip()

        if kind == "vocabulary":
            rec = pgl.community.submit_vocabulary(
                headword=str(body.get("headword", "")),
                romanization=str(body.get("romanization", "")),
                devanagari=str(body.get("devanagari", "")),
                english_meaning=list(body.get("english_meaning", []) or []),
                part_of_speech=str(body.get("part_of_speech", "unknown")),
                dialect=dialect,
                contributor_name=contributor_name,
                is_native_speaker=is_native,
                consent_granted=consent,
                license_name=license_name,
                source_info=source_info,
            )
        elif kind == "correction":
            rec = pgl.community.suggest_correction(
                target_id=str(body.get("target_id", "")),
                field_name=str(body.get("field_name", "")),
                proposed_value=body.get("proposed_value", ""),
                reason=str(body.get("reason", "")),
                dialect=dialect,
                contributor_name=contributor_name,
                is_native_speaker=is_native,
                consent_granted=consent,
                license_name=license_name,
                source_info=source_info,
            )
        elif kind == "regional_variant":
            rec = pgl.community.submit_regional_variant(
                target_id=str(body.get("target_id", "")),
                dialect=dialect,
                variant_form=str(body.get("variant_form", "")),
                romanization=str(body.get("romanization", "")),
                notes=str(body.get("notes", "")),
                contributor_name=contributor_name,
                is_native_speaker=is_native,
                consent_granted=consent,
                license_name=license_name,
                source_info=source_info,
            )
        elif kind == "conversation":
            rec = pgl.community.submit_conversation(
                domain=str(body.get("domain", "")),
                pangwali_expression=str(body.get("pangwali_expression", "")),
                romanization=str(body.get("romanization", "")),
                english_meaning=str(body.get("english_meaning", "")),
                hindi_meaning=str(body.get("hindi_meaning", "")),
                context_of_use=str(body.get("context_of_use", "")),
                register=str(body.get("register", "informal")),
                dialect=dialect,
                contributor_name=contributor_name,
                is_native_speaker=is_native,
                consent_granted=consent,
                license_name=license_name,
                source_info=source_info,
            )
        elif kind == "pronunciation":
            rec = pgl.community.submit_pronunciation(
                target_id=str(body.get("target_id", "")),
                audio_uri=str(body.get("audio_uri", "")),
                audio_format=str(body.get("audio_format", "wav")),
                dialect=dialect,
                contributor_name=contributor_name,
                is_native_speaker=is_native,
                consent_granted=consent,
                license_name=license_name,
                source_info=source_info,
            )
        elif kind in ("folk_story", "traditional_song", "oral_history", "story"):
            rec = pgl.community.submit_story(
                title=str(body.get("title", "")),
                genre=kind,
                work_type=str(body.get("work_type", "community_submission")),
                pangwali_text=str(body.get("pangwali_text", "")),
                english_translation=str(body.get("english_translation", "")),
                storyteller=str(body.get("storyteller", "")),
                dialect=dialect,
                contributor_name=contributor_name,
                is_native_speaker=is_native,
                consent_granted=consent,
                license_name=license_name,
                source_info=source_info,
            )
        else:
            return HTTPStatus.BAD_REQUEST, {"error": f"Unsupported submission_type '{kind}'."}

        # Return sanitized public confirmation (do not echo contributor identity publicly in API response).
        return HTTPStatus.CREATED, {
            "submission_id": rec["submission_id"],
            "submission_type": rec["submission_type"],
            "verification_status": rec["verification_status"],
            "native_speaker_verified": rec["native_speaker_verified"],
            "message": "Submission queued for community/native-speaker review. Records are never auto-verified.",
        }


def make_handler(service: PortalService, web_dir: Path) -> type[BaseHTTPRequestHandler]:
    """Bind a PortalService and static web directory to a HTTP request handler class."""

    class PangwaliPortalHandler(BaseHTTPRequestHandler):
        def _send_json(self, status_code: int, payload: Any) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def _send_static(self, rel_path: str) -> None:
            target = (web_dir / rel_path).resolve()
            if not target.is_file() or not str(target).startswith(str(web_dir.resolve())):
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Static asset not found."})
                return
            mime, _ = mimetypes.guess_type(str(target))
            ctype = mime or "application/octet-stream"
            if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
                ctype = f"{ctype}; charset=utf-8"
            raw = target.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path
            if path.startswith("/api/"):
                status_code, payload = service.handle_get(
                    path, parse_qs(parsed.query), self.headers.get("Authorization")
                )
                self._send_json(status_code, payload)
                return

            if path in ("/", "/index.html"):
                self._send_static("index.html")
                return
            clean_rel = path.lstrip("/")
            if (web_dir / clean_rel).is_file():
                self._send_static(clean_rel)
                return
            # SPA fallback for client-side routes
            self._send_static("index.html")

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if not parsed.path.startswith("/api/"):
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "POST supported only on /api/* endpoints."})
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                body = json.loads(raw.decode("utf-8"))
                if not isinstance(body, dict):
                    raise ValueError("JSON object expected.")
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": f"Invalid JSON body: {exc}"})
                return
            status_code, payload = service.handle_post(
                parsed.path, body, self.headers.get("Authorization")
            )
            self._send_json(status_code, payload)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            # Keep test output clean unless verbose server logging is enabled.
            if os.environ.get("PANGWALILANG_VERBOSE_HTTP") == "1":
                super().log_message(format, *args)

    return PangwaliPortalHandler


def create_server(
    host: str = "127.0.0.1",
    port: int = 8000,
    data_dir: Path | str | None = None,
    web_dir: Path | str | None = None,
    researcher_token: str | None = None,
) -> tuple[ThreadingHTTPServer, PortalService]:
    """Instantiate the PangwaliLang Digital Portal HTTP server."""
    service = PortalService(data_dir=data_dir, researcher_token=researcher_token)
    resolved_web = Path(web_dir) if web_dir is not None else default_web_dir()
    handler_cls = make_handler(service, resolved_web)
    server = ThreadingHTTPServer((host, port), handler_cls)
    return server, service


def serve_portal(
    host: str = "127.0.0.1",
    port: int = 8000,
    data_dir: Path | str | None = None,
) -> None:
    """Run the PangwaliLang Digital Portal HTTP server until interrupted."""
    server, service = create_server(host=host, port=port, data_dir=data_dir)
    actual_host, actual_port = server.server_address[:2]
    print(f"PangwaliLang Digital Portal running at http://{actual_host}:{actual_port}")
    if "PANGWALILANG_RESEARCHER_TOKEN" not in os.environ:
        print(f"Session researcher Bearer token: {service.researcher_token}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
