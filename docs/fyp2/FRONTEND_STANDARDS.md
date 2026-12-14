# Frontend standards: how Halite looks, reads and behaves

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed. The design direction in section 3 is decided by Shahmeer in `SH-E1` |

Every agent that touches `frontend/` reads this file first. It exists because agents generate interfaces that look
finished in one screenshot and fall apart everywhere else: invented data, missing states, broken light mode, text
overflowing at 1280 pixels, five shades of grey, a new chart library per page. Halite is shown to a university panel,
to airline engineers and to recruiters. Its interface has to look like an instrument an engineer would trust.

Shahmeer owns the design system (`src/components/ui/`, tokens, shell). Each owner builds their own pages from it.
Behaviour rules that already exist in `knowledge/context/modules/frontend.md` stay in force; this file adds to them.

## 1. The three rules above all others

1. **Never show something the backend did not say.** No invented records, numbers, labels, statuses or "example"
   data in production code. A missing field is omitted, not shown as zero, "No" or "N/A".
2. **Every page has every state.** Loading, empty, error, degraded, forbidden and not found are designed, built and
   tested, not left to chance (section 11).
3. **Look at it before you say it is done.** Open the page in a browser, take screenshots at the four widths in both
   themes, look at them, and attach them to the pull request (section 16).

## 2. The people and their screens

| Person | Where they are | Screen | What they need first |
| --- | --- | --- | --- |
| Line technician | Hangar or ramp, at night, gloves, a tablet | 768 to 1024 px, touch | The investigation: symptom in, evidence and one question out, big targets |
| Maintenance control engineer | Desk, two monitors | 1440 to 1920 px | Dense lists, fast filters, side-by-side records |
| Reliability engineer | Desk, preparing a monthly meeting | 1440 px, prints and exports | ATA chapter charts, tables that export cleanly |
| Supervisor | Desk or tablet | 1280 px and up | The review workbench, the queue, the audit trail |
| Instructor and learner | Classroom, laptop or tablet | 1024 to 1440 px | The Academy case, hints, feedback |
| Panel and booth visitors | A projector or a phone | 1280 x 720 projector, 390 px phone | Legibility from three metres; the guest workspace on a phone |

Design for the 1280 x 720 projector and the 768 px tablet first. They are where Halite is judged and where it
would be used.

## 3. Design direction (proposal for Shahmeer to decide in SH-E1)

**Flight-deck clarity.** Modern flight decks solve the same problem Halite does: show a lot of information to a busy
expert, and make the abnormal impossible to miss. Their colour philosophy is the most subject-specific source of
visual identity we have, and every airline engineer recognises it.

Principles:

- **Colour carries meaning, never decoration.** The interface is neutral until something needs attention. Then
  colour says what kind of attention, using flight-deck conventions:

  | Meaning | Colour family | Halite uses it for |
  | --- | --- | --- |
  | Warning | Red | Superseded or contradicted records, failed actions, cross-checks that failed |
  | Caution | Amber | Needs review, weak or unsupported sentences, degraded mode, stale data |
  | Normal | Green | Verified citations, supported sentences, accepted links, healthy services |
  | Interactive and information | Cyan | Links, selectable controls, focus, informational notes |
  | Active target | Magenta | The current top hypothesis, the case in focus, the slider position in the time machine |

- **Brand orange is for the brand.** The Halite orange (`#E8650A`) stays on the wordmark, the landing page and the
  poster. Inside the app it never marks a state, so it cannot be confused with caution.
- **Evidence is the hero.** Every claim sits one click from the record that supports it. Record IDs, tail numbers
  and ATA codes are first-class, copyable and set in the data typeface.
- **Calm density.** Engineers want information-rich screens. Hierarchy comes from type size, weight, spacing and
  alignment, not from boxes, shadows and gradients.
- **One memorable thing per page.** The belief bars on the investigation, the slider on the time machine, the alert
  lines on the reliability radar. Everything around it stays quiet.

The decision Shahmeer makes in `SH-E1`: adopt this direction, or keep the current palette and adopt only the
semantic-colour rules. Either way, sections 4 to 18 apply.

## 4. Tokens and themes

All colour, type, spacing, radius and shadow values come from tokens defined once in `src/index.css` as CSS
variables and exposed through `tailwind.config.js`. **A component never contains a raw hex value, a raw pixel font
size or an arbitrary Tailwind value** (such as `text-[13px]` or `bg-[#1d2a37]`) unless the line carries a comment
explaining the constraint.

Proposed starting values (verify every text and background pair with a contrast checker; these are targets, not
measurements):

| Token | Night shift (dark) | Daylight hangar (light) | Use |
| --- | --- | --- | --- |
| `--halite-page` | `#0F1720` | `#F2F5F8` | Page background |
| `--halite-surface` | `#16212C` | `#FFFFFF` | Panels |
| `--halite-surface-alt` | `#1D2A37` | `#E8EEF4` | Table stripes, inspector, inputs |
| `--halite-border` | `#2A3A4A` | `#C9D5E1` | Dividers and outlines |
| `--halite-text-primary` | `#E7EEF5` | `#0E1A26` | Body and headings |
| `--halite-text-secondary` | `#9FB0C2` | `#4A5B6C` | Labels, captions |
| `--halite-interactive` | `#4CC9F0` | `#0B6E99` | Links, focus ring, selected controls |
| `--halite-normal` | `#3DD68C` | `#17804D` | Verified, supported, healthy |
| `--halite-caution` | `#F5B83D` | `#8A5A00` | Needs review, weak, degraded |
| `--halite-warning` | `#FF6B6B` | `#B42318` | Superseded, failed |
| `--halite-active` | `#E07BF0` | `#9333AA` | Top hypothesis, focus target |

Each semantic colour also has a `-subtle` background token (about 12% strength) for chips and row highlights.

Rules:

- Both themes are first-class. Every pull request is checked in both. Light mode is not a recolour of dark mode;
  it is designed for daylight and print.
- Text meets WCAG 2.2 AA contrast: 4.5:1 for body text, 3:1 for large text and for non-text indicators such as
  focus rings, chart lines and chip borders.
- **Colour never carries meaning alone.** Every state also has an icon and a word ("Superseded", "Needs review").

## 5. Type, icons, shape and spacing

- **Typefaces (proposal):** IBM Plex Sans for interface text and headings; B612 Mono for record IDs, tail numbers,
  ATA and JASC codes, and numbers in readouts. B612 was designed with Airbus for cockpit display legibility, which
  is exactly the job here. Alternative if Shahmeer prefers continuity: keep the current families and add only B612
  Mono for codes. Fonts are self-hosted from `public/fonts/` with their licence files; the sovereign profile has no
  internet, so no font CDN.
- **Scale:** 12, 14, 16, 20, 24, 32 px, with line heights about 1.5 for body and 1.2 for headings. Body text is
  14 px at desk density and 16 px in hangar mode. One `h1` per page.
- **Numbers** use tabular figures (`font-variant-numeric: tabular-nums`) and align right in tables.
- **Case:** sentence case for everything, including buttons, tabs and headings. Codes keep their own case.
- **Icons:** Heroicons only (already a dependency), outline 24 px in navigation, solid 20 px inline. No emoji in the
  interface. An icon-only button has an `aria-label` and a tooltip.
- **Radius scale:** 4 px for inputs, chips and buttons; 8 px for panels; 12 px for dialogs. Hierarchy is not shown
  by giving everything the same rounded card.
- **Elevation:** shadows only for things that float (menus, dialogs, toasts). Panels on the page are separated by
  borders and spacing.
- **Spacing:** a 4 px base scale (4, 8, 12, 16, 24, 32, 48). Related items sit closer than unrelated ones. No
  one-off margins.

## 6. Layout and page anatomy

Content is left-aligned. Reading columns stay under about 80 characters. Pages follow one anatomy so a user learns
it once:

```text
+--------------------------------------------------------------------------------+
| Sidebar | Page title                                  [primary action]          |
|         | One line: what this page is for     scope: Operator A · 813SK · 2025   |
|         |--------------------------------------------------------------------- |
|         | Filters / segmented controls                                         |
|         |----------------------------------------------+---------------------- |
|         | Primary panel (the list, the conversation,   | Inspector (the record, |
|         | the chart)                                   | the evidence, details) |
|         |                                              |                        |
+--------------------------------------------------------------------------------+
```

- **One primary action per page**, in the header. Secondary actions are quieter.
- **The inspector pattern:** selecting an item opens its detail in a right-hand inspector on wide screens and as a
  full-screen sheet on tablets and phones. Do not open a modal for reading.
- **Scope is always visible:** the organisation, aircraft and data year the page is showing.
- **No nested scroll areas** unless a list must scroll inside a fixed layout; never two scrollbars on one axis.
- **The safety notice** ("Decision support only. Approved maintenance data and qualified personnel remain
  authoritative.") appears wherever a hypothesis or recommendation is shown, in quiet secondary text.

## 7. Components

Use the kit in `src/components/ui/` (Button, Tabs, PageHeader, Card, ErrorCard, EmptyState, Skeleton, Badge,
ConfirmDialog, ErrorBoundary, Pagination, ResearchChart and the research primitives). `SH-E1` adds what FYP-II pages
need, each with a gallery entry at `/app/_kit` and tests:

`DataTable` (sortable, sticky header, density, keyboard row navigation), `Inspector` (panel and sheet),
`RecordId` (data typeface, copy button, link to history), `StatusChip` (semantic colour, icon, word), `Field` set
(label, help, error, required marker), `SegmentedControl`, `Combobox` (organisation and aircraft pickers), `Tooltip`,
`Toast` (server-confirmed outcomes only), `Timeline` (record chronology with supersession), `Stepper` (Academy
progress), `Slider` (time machine), `KeyValueList`, `Banner` (degraded, stale, read-only guest).

Rules:

- **Kit first.** If a page needs a pattern twice, it belongs in the kit. Ask Shahmeer before adding it.
- **No component frameworks** and **one chart wrapper** (`ResearchChart` over Recharts).
- A kit component is accessible on its own: roles, labels, keyboard, focus, reduced motion.
- Pages compose kit components; they do not restyle them with overrides.

## 8. Data display and words

### 8.1 Display

- **Dates:** `12 Mar 2025` in tables; the full timestamp with time zone in the tooltip. Knowledge time and
  occurrence time are labelled differently ("Submitted", "Occurred"). Never show "Invalid Date".
- **Missing values:** omit the field, or show an em dash with a tooltip saying "Not reported". Never `null`,
  `undefined`, `NaN` or `0` standing in for missing.
- **Scores:** called "rank score", "support" or "confidence (calibrated)" exactly as the backend defines them. A
  score is never shown as a percentage chance unless the backend marks it calibrated.
- **Counts** say what they count ("153 reports", not "153"). Large numbers use thousands separators.
- **Truncation** keeps the start of the text, shows the full text on hover or expand, and never cuts a record ID.

### 8.2 Words

- Name things the way an airline engineer would: tail number, report, ATA chapter, part, finding, correction,
  repeat defect, review queue. Not "entity", "node", "payload" or "item".
- Buttons say what happens: "Accept link", "Start investigation", "Export CSV". Never "Submit", "OK" or "Click here".
  The same action keeps the same word everywhere, and its toast echoes it ("Link accepted").
- Errors say what happened and what to do, in the interface's voice: "The model did not answer within 60 seconds.
  Evidence and ranking are shown below. Try again, or continue without an explanation." No "Oops", no apologies,
  no blame.
- Empty states invite the next action: "No investigations yet. Start one from an aircraft's history."
- No marketing words inside the app: no "AI-powered", "magic", "smart" or "revolutionary".
- Keep domain terms in one place (`src/lib/terms.js`) so the glossary, tooltips and report use the same words.

## 9. Charts

All charts go through `ResearchChart`. Each one shows:

- a title that states the finding or the question, not the chart type;
- axis labels with units, and the sample size, data year and source file in the caption;
- 95% intervals as whiskers or bands whenever the backend sends them;
- the same colour for "Halite" and for "baseline" on every page (defined once in the wrapper);
- "Descriptive, not a forecast" on every analytics chart (FR-35), and "SDR data has no flight hours; rates are per
  aircraft-month" wherever a rate appears;
- a text summary for screen readers, and a "view as table" toggle.

No 3D charts, no pie charts with more than four slices, no dual y-axes, no animated chart entrances.

## 10. Performance

| Budget | Target |
| --- | --- |
| Initial JavaScript (gzip) | At most 300 kB; every page route is lazy-loaded; the 3D graph and charts load on demand |
| Largest contentful paint on staging | At most 2.5 s on a laptop over a normal connection |
| Interaction to next paint | At most 200 ms on the investigation and review pages |
| Layout shift | At most 0.1; skeletons reserve the final layout |
| Lists | More than 200 rows are paginated or virtualised |
| Requests | Every request has a timeout (the shared `http.js` default) and is aborted when its page unmounts; no waterfall deeper than two |

Measure with the browser's performance panel or Lighthouse on staging, and record the numbers in the pull request
for any page that changes its data loading.

## 11. States

Every page implements the states that apply to it, and each state has a test.

| State | How it looks | Rule |
| --- | --- | --- |
| Loading | A skeleton shaped like the final layout | Appears only after about 150 ms, so fast loads do not flicker |
| Empty | What is missing, and the next action | Never confused with an error |
| Error | What failed, what to do, a retry, the request ID | Never shown as "empty"; never a raw stack trace |
| Degraded | Amber banner: what is unavailable and what still works | Deterministic content stays on screen (model off, dense signal off) |
| Long-running | Progress with elapsed time and a cancel action | For model calls and exports |
| Forbidden | "Your role cannot do this", with who can | Server decides; the UI only explains |
| Not found | "This record does not exist in your workspace" | Same message for missing and other tenant's records |
| Stale | "Data as of 14:02" with a refresh | For cached dashboards |
| Read-only guest | A slim banner on every page | Write controls hidden and refused by the server |
| Success | Only after the server confirms | No optimistic success for actions that change records |

## 12. Accessibility

Target WCAG 2.2 AA. Concretely:

- Every interactive element is reachable and operable by keyboard, in a logical order, with a visible focus ring
  (the interactive token, at least 2 px).
- Landmarks (`header`, `nav`, `main`), one `h1`, headings in order, a skip link.
- Every input has a visible label; errors are linked with `aria-describedby` and announced.
- Live updates that matter (belief bars moving, a link created, a job finished) are announced through an
  `aria-live="polite"` region, in words.
- Targets are at least 24 x 24 px at desk density and 44 x 44 px in hangar mode.
- `prefers-reduced-motion` turns off every movement that is not essential.
- Images and charts have text alternatives; decorative graphics are hidden from assistive technology.
- Zero serious or critical violations from axe on every page, checked in tests or in the browser.

## 13. Responsive layout and hangar mode

Check every page at **390, 768, 1280 and 1440 px**, plus 1280 x 720 for the projector.

- Below 1024 px the inspector becomes a sheet, tables become stacked rows with the key columns, and the sidebar
  collapses to a menu.
- **Hangar mode** is a density setting (`data-density="touch"`), on by default for coarse pointers and switchable in
  Settings. It raises body text to 16 px, targets to 44 px, spacing one step, and moves the page's primary action to
  a bottom bar within thumb reach. The investigation, asset history and Academy pages must be fully usable in it.
- Nothing overflows horizontally at 390 px. Long codes wrap or scroll inside their own cell.
- Print styles exist for the investigation report, the reliability tables and the Academy feedback.

## 14. Motion

- Motion shows what changed in response to the user: belief bars moving after an answer, a link drawing after an
  accept, the time machine's ranking reordering as the slider moves, an inspector sliding in.
- 150 to 250 ms, ease-out, transform and opacity only.
- No entrance animations on every card, no hover effects on every surface, no looping decoration, no parallax.
- One orchestrated moment per page at most.

## 15. Code structure

- A feature lives in `src/features/<name>/` with `manifest.jsx`, `api.js` and its pages, hooks and components. The
  registry picks up the manifest; nobody edits `App.jsx` or `Sidebar.jsx`.
- **Pages are thin.** A page composes a data hook (`useReliabilitySeries`) and presentational components. Business
  rules live in hooks or pure helpers with unit tests, never inline in JSX.
- Data access goes through the feature's `api.js` and the shared `http.js` instance. No `fetch` or `axios` calls in
  components.
- Components receive data through props and are documented with JSDoc for non-obvious props.
- No inline styles except computed values such as a bar's width. No `!important`. No global CSS outside the token
  layer.
- Keys in lists are stable IDs, never array indexes for changing lists.
- No `console.log` left behind; the browser console stays free of errors and warnings on every page.

## 16. Testing and visual QA

- **Unit and component tests** (Vitest, Testing Library) query by role and accessible name, not by class or test ID
  where a role exists. Each state in section 11 that applies has a test. API calls are mocked at the feature's
  `api.js` boundary.
- **Journey tests** in `frontend/e2e/` cover the cross-vertical journeys (`US-M4`) against a real backend in CI.
- **Visual QA protocol, required for every UI pull request:**
  1. Run the page against staging or a local backend with realistic data (never hand-made mocks in the page).
  2. Capture screenshots at 390, 768, 1280 and 1440 px in light and dark, plus one at 1280 x 720.
  3. Look at every screenshot. Check alignment, overflow, truncation, contrast, empty and error states, and that
     numbers match the API response.
  4. Walk the page with the keyboard only. Turn on reduced motion. Run axe.
  5. Attach the screenshots and the axe result to the pull request.
- **Visual baseline:** the kit gallery and the main pages keep reference screenshots so a token change shows its
  effect everywhere at once (`SH-E1` sets this up).

## 17. Mistakes agents make, and must not

- Filling a page with sample data "until the API is ready". Build the empty and loading states instead.
- Typing a number from a report or a results file into JSX.
- Building the dark theme only and discovering light mode is unreadable at the demo.
- Checking only at 1920 px; the projector is 1280 x 720 and the tablet is 768 px.
- Chopping every page into identical rounded cards with the same shadow and a gradient wash.
- An all-caps tracked label above every heading, a middle-dot meta line under every title, an arrow on every link.
- Using colour as decoration, so red, amber and green stop meaning anything.
- Adding a new chart library, icon set, component framework or animation package.
- Spinners that flash on every fast request; skeletons that do not match the final layout.
- Showing "No data" when the request failed.
- Optimistic success toasts for actions the server later rejects.
- Opening modals for reading content; stacking modals.
- Icon-only buttons without labels; clickable `div`s without roles or keyboard support.
- Text overflowing its container, IDs cut in half, tooltips covering the thing they explain.
- Two scrollbars on one page; layout jumping as data loads.
- Fetching in components, duplicating the same request on several components, never aborting requests.
- 600-line page files; styling decisions repeated across pages instead of a kit component.
- Leaving `console.log`, commented-out code, "TODO" or lorem ipsum in a merged page.
- Claiming the page works without having opened it.

## 18. UI definition of done

- [ ] Uses only kit components and tokens; no raw hex, arbitrary values or inline styles without a stated reason.
- [ ] Every applicable state from section 11 is implemented and tested.
- [ ] Shows only backend-supplied values; scores and descriptive statistics labelled as such.
- [ ] Screenshots at 390, 768, 1280, 1440 px in both themes, plus 1280 x 720, attached and reviewed.
- [ ] Keyboard-only walk-through done; focus visible; zero serious or critical axe violations.
- [ ] Hangar mode works on the pages that need it.
- [ ] No console errors or warnings; requests time out and abort on unmount.
- [ ] Performance budget held for routes whose loading changed, with numbers in the pull request.
- [ ] Copy follows section 8: sentence case, verbs on buttons, errors that say what to do.
- [ ] The knowledge-bank frontend note is updated if a behaviour rule changed.
