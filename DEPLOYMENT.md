# Deployment readiness

Kept permanently in the repo. Updated by the `ship-readiness` skill before every release.

- **App:** Photo Organizer
- **Production URL:** none (runs on the user's computer)
- **Hosting / database / auth / AI providers:** none / none / none / Claude Code on the user's own plan, optional Jev
- **Last audit:** 2026-12-27 - verdict: Ready to ship
- **Totals:** PASS 23 · FAIL 0 · NOT VERIFIED 1 · N/A 21

Status: PASS, FAIL, NOT VERIFIED, N/A. Severity (when not PASS): Critical, High, Medium, Low.

## Branding & SEO

| # | Check | Status | Severity | Evidence | Fix / manual step |
|---|-------|--------|----------|----------|-------------------|
| 1 | Favicon | PASS |  | Inline SVG icon, `dashboard/index.html` |  |
| 2 | Meta title and description | PASS |  | Title and description in `dashboard/index.html` |  |
| 3 | Open Graph sharing image | N/A |  | The app only runs on the user's own computer (127.0.0.1); the page is never shared as a link |  |
| 4 | Custom 404 page | N/A |  | One page, no routes; unknown addresses return a plain 404 |  |
| 5 | Sitemap | N/A |  | The app only runs on the user's own computer (127.0.0.1) |  |
| 6 | robots.txt | N/A |  | The app only runs on the user's own computer (127.0.0.1) |  |
| 7 | WWW/non-WWW redirect | N/A |  | No domain |  |

## UI/UX & accessibility

| # | Check | Status | Severity | Evidence | Fix / manual step |
|---|-------|--------|----------|----------|-------------------|
| 8 | Mobile testing | PASS |  | Fits 375 px wide with no sideways scroll. Buttons are 34 px high; phones cannot reach the app |  |
| 9 | Loading states | PASS |  | Live progress for sorting, Find people, bulk actions and Share |  |
| 10 | Empty states | PASS |  | "Nothing in this folder yet." checked in the browser |  |
| 11 | Error messages | PASS |  | Server errors show as messages; a closed app shows "Photo Organizer is closed" |  |
| 12 | Form success messages | PASS |  | Actions confirm with a message or an updated count |  |
| 13 | Image compression | PASS |  | Only one image ships: `docs/preview.png`, under 300 KB |  |
| 14 | Alt text | PASS |  | 0 images without `alt` and 0 unnamed buttons in the browser check |  |
| 15 | Keyboard focus states | PASS |  | `:focus-visible` outline, `dashboard/tokens.css` |  |

## Security & cost protection

| # | Check | Status | Severity | Evidence | Fix / manual step |
|---|-------|--------|----------|----------|-------------------|
| 16 | No private API keys in frontend | PASS |  | Gitleaks: no leaks. The page only learns whether a Jev key exists |  |
| 17 | Env secrets excluded via .gitignore | PASS |  | .env ignored, `.env.example` has no value, no secrets in history |  |
| 18 | Supabase RLS / database access control | N/A |  | No database |  |
| 19 | Rate limiting | N/A |  | The app only runs on the user's own computer (127.0.0.1); other hosts and origins get 403, and one job runs at a time |  |
| 20 | Server-side input validation | PASS |  | Folder names, ids, steps and paths are checked in `scripts/server.py`; unsafe folder names were refused in a test |  |
| 21 | AI API spending limits | PASS |  | Claude uses the person's own plan and starts with a 100-file sample. Jev shows an estimate and asks first |  |
| 22 | Email verification | N/A |  | No accounts |  |
| 23 | Password reset flow | N/A |  | No accounts |  |

## Production operations

| # | Check | Status | Severity | Evidence | Fix / manual step |
|---|-------|--------|----------|----------|-------------------|
| 24 | Analytics | N/A |  | No tracking, on purpose |  |
| 25 | Error tracking | N/A |  | Local app: errors show on the page. Problems are reported as GitHub issues |  |
| 26 | Database backups | N/A |  | No database; originals are never changed |  |
| 27 | Privacy policy | PASS |  | Privacy section in `README.md` |  |
| 28 | Cookie consent where required | N/A |  | No cookies; only the light or dark choice is stored |  |
| 29 | Sensitive / unnecessary console logs removed | PASS |  | 0 `console.log`; the request log is off |  |
| 30 | Production smoke test (build + essential journeys) | PASS |  | Fresh Windows installs (about a minute), then clicked through in the browser: Choose folder, Start sorting (real Claude sort), Find people, This is me, Share. The app also starts on Linux | Mac not tested; Linux setup script not run to the end |

## Performance

Measured on: local Windows 11 install. Baseline numbers go in Evidence.

| # | Check | Status | Severity | Evidence | Fix / manual step |
|---|-------|--------|----------|----------|-------------------|
| 31 | No unnecessary database queries | N/A |  | No database |  |
| 32 | Frequently used queries indexed | N/A |  | No database |  |
| 33 | Large datasets paginated | PASS |  | Folders show 120 photos at a time |  |
| 34 | API responses contain only required fields | N/A |  | Only the owner's own page reads the data |  |
| 35 | Long-running tasks in durable background jobs | PASS |  | Long jobs run outside the page; finished Claude batches are kept and failed ones retried |  |
| 36 | Backend and database regions aligned | N/A |  | No servers |  |
| 37 | Private data excluded from shared caches | PASS |  | `Cache-Control: no-store` on data and previews |  |
| 38 | Images and fonts optimised | PASS |  | System fonts; grid uses 256 px previews loaded lazily |  |
| 39 | Heavy components lazy-loaded | N/A |  | No heavy components |  |
| 40 | JavaScript bundles analysed | PASS |  | One 60 KB script, 36 KB of styles, no build step |  |
| 41 | Realtime subscriptions optimised | N/A |  | No realtime service |  |
| 42 | Concurrent-user load test | N/A |  | One user |  |
| 43 | Core Web Vitals measured | NOT VERIFIED | Low | Local load 65 ms and first byte 8 ms; LCP, INP and CLS not measured | Optional: Lighthouse on a large library |
| 44 | Security and RLS preserved | PASS |  | Host and origin checks tested: 403 for foreign ones |  |
| 45 | Performance regression tests pass | N/A |  | No performance baseline to compare with yet |  |

## Security scanners and auth audit

From `ship-security-check` (00 scanners, 04 authentication and sessions). Supporting evidence for checks 16-23; not extra numbered checks.

| Item | Status | Severity | Evidence | Fix / manual step |
|------|--------|----------|----------|-------------------|
| Gitleaks: secrets in git history and working tree | PASS | | No leaks in files or history | |
| OSV-Scanner / npm audit: vulnerable production dependencies | PASS | Low | One advisory in Pillow 13.0.0 (GHSA-rr9w-vmjp-9cg9, no fix yet). It needs `ImageMath`, which this app never uses | Update Pillow when a fix is out |
| Auth 1-6: OTP, enumeration, brute force, server-side session checks | N/A | | No accounts, sign-in or hosted service | |
| Auth 7-12: JWT verification, token storage, refresh rotation, logout, trusted roles | N/A | | No accounts, sign-in or hosted service | |
| Auth 13-16: reset tokens, email change, session revocation | N/A | | No accounts, sign-in or hosted service | |
| Auth 17-20: OAuth state/PKCE, admin enforcement, default accounts, admin MFA | N/A | | No accounts, sign-in or hosted service | |
| Auth 21-26: realtime, DB functions, tenant isolation, uploads, caching, headers | N/A | | No accounts, sign-in or hosted service | |

## Manual steps for the owner

- [ ] Try the Mac starter on a Mac
- [ ] Try dragging the Share box into WhatsApp (pasting files is tested; the drag itself needs a person)

## Run log

Newest first. Never delete old entries.

### 2026-12-27 (ChatGPT backup) - Ready to ship
- Changed: optional ChatGPT backup when Claude's limit runs out. Off by default, no API keys, no commands, no web search or connected apps
- Ran: 180 drawings with each model (180 right both), a full sort on the page, simulated limits (switch, option off, short error, both used up), Gitleaks
- Not verified: a real Claude limit, ChatGPT's accuracy on real photos

### 2026-12-27 (update) - Ready to ship
- Changed: Windows setup adds a Desktop icon with the app's logo
- Ran: fresh install with the icon opened from the Desktop, Gitleaks
- Open: same as below

### 2026-12-27 - Ready to ship
- Changed: refused requests for other host names; blocked unsafe folder names; setup no longer counts as done when it stopped halfway; a clear message when the app is closed
- Ran: 51 checks for delete, history and favorites, all passing; fresh install; real sort; Find people; Share; Gitleaks; OSV-Scanner
- Open: Core Web Vitals not measured (Low), Mac not tested
