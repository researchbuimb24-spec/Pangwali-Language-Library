# PangwaliLang — Phase 12 Digital Language Portal

## 1. Architecture Overview

The **PangwaliLang Digital Language Portal** is a full-stack web interface layered directly over the existing `pangwalilang` Python library and `data/` corpus—without duplicating linguistic data or business logic.

- **Backend (`pangwalilang/server.py`):** Zero-dependency Python `ThreadingHTTPServer` serving static SPA assets and REST endpoints backed directly by `Pangwali(data_dir=...)`.
- **Frontend (`pangwalilang/web/`):** Responsive single-page application (`index.html`, `styles.css`, `app.js`) using semantic HTML5, CSS Grid/Flexbox breakpoints (`900px` and `760px`), keyboard navigation, `aria-live` status updates, and vanilla ES modules.

---

## 2. Running the Portal

```bash
# Optional: specify a persistent researcher Bearer token
set PANGWALILANG_RESEARCHER_TOKEN=your-secret-token

# Start server (default 127.0.0.1:8000)
pangwalilang serve --host 127.0.0.1 --port 8000
```

If `PANGWALILANG_RESEARCHER_TOKEN` is unset, `pangwalilang serve` generates a random ephemeral session token (`secrets.token_urlsafe(24)`) and prints it to stdout at startup.

---

## 3. REST API Endpoints

### Public Endpoints
| Endpoint | Method | Backing Python API | Description |
|---|---|---|---|
| `/api/health` | `GET` | — | Service health & ISO 639-3 status |
| `/api/sources` | `GET` | `data/metadata/sources.json` | Source attribution & licensing registry |
| `/api/dictionary` | `GET` | `pgl.dictionary.advanced_search()` | Filtered search (`q`, `search_in`, `category`, `part_of_speech`, `dialect`, `exact`) |
| `/api/dictionary/categories` | `GET` | `pgl.vocabulary` | 30 semantic categories with entry counts |
| `/api/dictionary/<id>` | `GET` | `pgl.dictionary.get_by_id()` | Full lexical detail view |
| `/api/scripts/detect` | `GET` | `pgl.scripts.detect_script()` | Script detection (`devanagari`, `takri`, `roman`) |
| `/api/scripts/convert` | `GET`, `POST` | `pgl.scripts.convert()` | Lexicon-first script conversion with warnings |
| `/api/dialects` | `GET` | `pgl.dialects` | 4 regional varieties & neighboring languages |
| `/api/dialects/compare` | `GET` | `pgl.dialects.compare()` | Dialect comparison separating `general` vs dialect-specific evidence |
| `/api/translation` | `GET`, `POST` | `pgl.translation.retrieve()` | Exact/partial retrieval of attested translations |
| `/api/grammar` | `GET` | `pgl.grammar.list_rules()` | 7 documented grammar rules |
| `/api/grammar/analyze` | `POST` | `pgl.grammar.analyze()` | Token & case-marker analyzer |
| `/api/literature` | `GET` | `pgl.books`, `literature`, `songs`, `folklore`, `culture`, `conversations` | Heritage & literature collections |
| `/api/literature/books/<id>` | `GET` | `pgl.books.get_book()`, `verify_checksum()` | Book detail & local excerpt chapters |
| `/api/community/summary` | `GET` | `pgl.community` | Sanitized aggregate queue counts (no PII) |
| `/api/community/submit` | `POST` | `pgl.community` | Submit vocabulary, corrections, variants, audio metadata, conversations, or heritage items (`consent_granted: true` required) |
| `/api/research/dashboard` | `GET` | `pgl.dashboard.summary()` | Public separated verification & coverage counts |
| `/api/research/analytics` | `GET` | `pgl.corpus.statistics()` | Corpus analytics & missing field metrics |

### Authenticated Researcher Endpoints (`Authorization: Bearer <token>`)
| Endpoint | Method | Description |
|---|---|---|
| `/api/research/submissions` | `GET` | Inspect full community queues, audio metadata, and field collections |
| `/api/research/reviews` | `GET` | Inspect contributor review logs |
| `/api/research/audit` | `GET` | Full Phase 9 data quality audit payload |
| `/api/research/review` | `POST` | Submit review decision (`403 Forbidden` if non-native speaker attempts `decision="verified"`) |

---

## 4. Privacy & Authenticity Protections

- **No public PII exposure:** `/api/community/summary` returns only aggregate counts; contributor names and location notes are restricted to authenticated `/api/research/submissions`.
- **Constant-time token verification:** Researcher Bearer tokens are verified via `hmac.compare_digest`.
- **Strict verification separation:** Public views display `Published-Source Attested (60)` vs `Native-Speaker Verified (0)`. Community submissions enter `community_submitted` status and are never auto-verified.

---

## 5. Limitations

- The portal currently reflects `0` native-speaker-verified entries, `0` pronunciation audio files, `0` verified traditional song lyrics, and `11` uncollected conversational domains.
- No server-side binary audio upload handler is included; `/api/community/submit` registers audio metadata/URIs with speaker consent and licensing.
- Built on Python's standard-library `ThreadingHTTPServer` for local and institutional research deployment; for high-traffic public production hosting, place behind a reverse proxy (e.g. Nginx/Caddy) with TLS.
