# Eljamel Inquiry archive

Archive of public material from the [Eljamel Inquiry](https://www.eljamelinquiry.scot), with daily evidence summaries for the Section 2 hearings (1–18 December 2026).

## Structure

| Path | Contents |
|---|---|
| `transcripts/` | Official hearing transcripts (PDF) published by the Inquiry |
| `transcripts-text/` | Plain-text versions of the official transcripts, with `[p.N]` page markers (`scripts/clean_transcript.py`) |
| `documents/` | Other published files, by site section: `hearings`, `key-documents`, `evidence-library`, `news`, `other` |
| `summaries/YYYY-MM-DD.md` | Evening summary of each hearing day, generated from the YouTube auto-transcript |
| `youtube-transcripts/YYYY-MM-DD-*.txt` | Raw YouTube auto-caption text used for each summary |
| `manifest.json` | Source URL, source page, SHA-256, size and first-seen time for every downloaded file |
| `scripts/fetch_documents.py` | Site crawler / downloader |

## Update process

- `.github/workflows/fetch-documents.yml` crawls the site twice daily (07:17 and 18:23 UTC) and on manual dispatch, downloading any file not already in `manifest.json`.
- A scheduled Claude task runs at 19:40 UK time, Tue–Fri, during Section 2 hearings: it extracts the day's YouTube transcript, commits it with a summary, and dispatches the fetch workflow.

## Caveats

- Summaries derive from YouTube auto-captions; names and medical terms may be mis-transcribed (flagged `[?]`). Use the official transcript for verbatim quotation.
- Official transcripts have typically appeared on the Inquiry site around a week after the hearing.
