# Portfolio

The source for [miraclejester.github.io](https://miraclejester.github.io) — a data-driven React
site covering two tracks of work, Web and Games. Every page, card, tag, image and link on the
site is rendered from a single JSON file. The site was not written page by page: it was produced
by a pipeline of Claude agents, and this README documents both the resulting architecture and
the agent system that built it.

---

## 1. Site architecture

### Stack

| Concern | Choice |
| --- | --- |
| Build | Vite 6 |
| UI | React 19 |
| Language | TypeScript 5.7 (strict) |
| Routing | react-router-dom 7, `createBrowserRouter` |
| Styling | Tailwind CSS v4 via `@tailwindcss/vite` (no `tailwind.config.js`, no PostCSS config) |
| Hosting | GitHub Pages, deployed by GitHub Actions |

### The core idea: content is data, not code

There is no per-project component and no per-project page. `src/data/portfolio.json` is the
single source of truth; `src/data/types.ts` types it and exposes the only accessors the app
uses. Adding a project means adding an object to the JSON and dropping its media in `public/`.
No `.tsx` file changes.

```
portfolio.json
   │
   ├── site      nav, social links, footer
   ├── hero      eyebrow, headline, CTAs, track picker copy
   ├── about     bio paragraphs + grouped skills
   ├── contact   heading, body, links
   ├── sections  default section titles/blurbs
   ├── tracks    [ web, game ] — label, blurb, stack, per-track section copy
   ├── experience[ Entry ]  (3 entries)
   └── projects  [ Entry ]  (20 entries)
```

Professional experience and personal projects share one `Entry` shape, which is why one
`EntryPage` renders all 23 detail pages:

```ts
Entry = {
  id, kind: "project" | "experience",
  tracks: ("web" | "game")[],       // an entry can belong to both
  title, role, tagline, summary, description[],
  genre, engineFamily, status, statusLabel,
  dateLabel, sortDate /* YYYY-MM */, year,
  platforms[], techStack[], highlights[], features[],
  jam, team: { composition, credits[] },
  media: { hero, thumb?, preview?, showcase?[], screenshots[], videos[] },
  links[], whatILearned, featured, order
}
```

Unknown values are `null` / `[]` / `""`. Nothing is ever invented to fill a field, and every
detail block renders conditionally — an entry with no jam has no Jam Result card, an entry with
no screenshots has no Screenshots heading. The optional `media.showcase` (`{ type: "video" | "image", src, alt, label, caption, poster? }`) promotes headline media into an accent-framed panel above the Overview, replacing the hero on the detail page; videos autoplay muted and looped. `media.thumb` is a ~512px WebP of the hero (`public/media/thumbs/<id>.webp`) used by the home hero, and `media.preview` a small muted MP4 loop the hero plays like a GIF. `EntryCard` draws an entry as a pixel cartridge under the Games track and as a browser window (with the first link's address in the URL bar) under Web; an entry in both tracks follows the active one.

### Data access

`src/data/types.ts` is the only module that imports `portfolio.json`:

- `site`, `hero`, `about`, `contact`, `sections`, `tracks`, `projects`, `experience`
- `getEntry(kind, id)` — detail page lookup
- `sortedEntries(kind, track?)` — reverse-chronological, `order` first then `sortDate`, optionally narrowed to a track
- `getTrack(id)`, `resolveEntryTrack(entry, active)`

### Tracks

The site carries two parallel bodies of work without splitting the routes. `TrackContext` holds
the active track (`web` | `game`), the header toggle sets it, and every listing filters through
`sortedEntries(kind, track)`. Details worth knowing:

- The choice persists to `localStorage` (`portfolio:track`), guarded in try/catch because some privacy modes throw on access.
- It is deliberately **not** in the URL, so every existing deep link still resolves.
- `EntryPage` calls `resolveEntryTrack` to flip the site to an entry's own track when someone arrives from a shared link, while leaving the active track alone if the entry already belongs to it.
- An entry can list both tracks and appear in both listings.

### Routing

```
/                    RootLayout > HomePage
/projects            ProjectsPage        (all projects, current track)
/projects/:id        EntryPage           kind derived from the URL prefix
/experience          ExperiencePage
/experience/:id      EntryPage
*                    NotFoundPage
```

Trailing-slash variants are registered explicitly. `RootLayout` renders `SiteHeader`, an
`Outlet`, `SiteFooter`, `ScrollRestoration` and `HashScroll` — header and footer markup exists
in exactly one place in the codebase. `HashScroll` exists because React Router does not scroll
to `#hash` targets on navigation, so `/#projects` would otherwise change the URL and do nothing;
it respects `prefers-reduced-motion`.

### Components

Layout primitives own the page grid, so header, footer and every section share one gutter and
one content width:

- `Container` — page gutter and `max-w-page`
- `Section` — vertical rhythm and the alternating tinted band

Everything else composes those: `SiteHeader`, `SiteFooter`, `TrackToggle`, `TrackPicker`,
`HomeHero` (the home hero: slanted rows of every entry's thumbnail and `media.preview` loop drifting behind the intro, with the track's `highlights` (up to three role or project ids, biggest first) spotlighted in front), `Showcase`, `EntryBackdrop` (the entry's hero art, blurred and faint, behind the top of every detail page),
`SectionHeader`, `Breadcrumb`, `EntryCard`, `EntryGrid`, `Tag`, `MediaGallery`, `Lightbox`
(focus-trapped, Escape to close, scroll locked), `SkillsPanel`, `DetailSidebar`, `Button`,
`HashScroll`.

### Styling

Tailwind v4 only, with design tokens declared in `src/styles/index.css` under `@theme` so each
one generates a real named utility (`--color-fg-muted` → `text-fg-muted`, `--container-page` →
`max-w-page`, `--shadow-card` → `shadow-card`). Two traps the codebase deliberately avoids:

1. Bare arbitrary-variable syntax (`text-[--color-fg]`) does not exist in v4. It compiles to nothing and fails silently, so the page builds clean and renders unstyled. Use the named utility, or `text-(--var)`.
2. Tailwind v4 defaults every border to `currentColor`, which paints bright hairlines on a dark theme, so the base layer anchors `border-color` to `--color-line`.

The palette is dark and media-forward, responsive from 360px up. Headings use Space Grotesk (Google Fonts). Each track has its own accent pair: `TrackProvider` sets `data-track` on `<html>` and `:root[data-track="game"]` swaps `--color-accent`, `--color-accent-bright` and `--color-accent-2` from blue/teal to orange/pink, so every accent utility recolors with the track. A track may also set its own home `headline` and `highlights`.

### Accessibility

Semantic landmarks, one `h1` per page, a skip-to-content link as the first focusable element,
alt text sourced from the data on every image, `aria-expanded` on the nav toggle, `aria-current`
on the active nav link, visible focus rings, AA contrast, and `rel="noopener noreferrer"` on
external links.

### Build and deploy

`npm run build` runs `tsc -b && vite build` into `dist/`. A small local Vite plugin
(`githubPagesOutput` in `vite.config.ts`) then copies `index.html` to `404.html` and writes an
empty `.nojekyll`. Deep links on GitHub Pages are served that `404.html`, whose inline script
encodes the requested path as `?p=` and redirects to root; `index.html` decodes it back with
`history.replaceState` before React mounts. `.github/workflows/deploy.yml` builds on every push
to `master` and publishes `dist/` to Pages.

```bash
npm install
npm run dev        # local dev server
npm run typecheck  # tsc -b --noEmit
npm run build      # dist/ ready to deploy
```

---

## 2. How agentic development built this site

The site is generated by an orchestrated multi-agent pipeline built on the
[Claude Agent SDK](https://docs.claude.com/en/api/agent-sdk/overview). The driver is
`orchestrator.py` one level above this repo, in the `portfolio-builder` workspace:

```
portfolio-builder/
├── orchestrator.py              # agent definitions + the orchestrator prompt
├── run.log.jsonl                # full streamed transcript of the last run
├── templates/README.md          # the template every source README follows
└── workspace/
    ├── projects/{id}/           # hand-written source READMEs + media (personal work)
    ├── professional-experience/{id}/
    ├── content/projects.json    # machine inventory of those folders
    ├── copy/                    # generated portfolio copy, one file per entry
    ├── site/                    # the old hand-written static site (migration source)
    ├── qa-report.md             # last QA pass
    └── app/                     # ← this repository
        └── agent/orchestrator.py    # reference copy of the driver, committed here
```

A copy of that driver is committed to this repository at [`agent/orchestrator.py`](agent/orchestrator.py)
so the pipeline can be read alongside the site it produced. It is a snapshot for reading, not an
entry point — it resolves its paths relative to its own location and expects the sibling content
folders above, which are not part of this repository. See [`agent/README.md`](agent/README.md).

A single `query()` call runs an orchestrator with nine subagents registered as
`AgentDefinition`s. Each agent gets its own system prompt, its own restricted tool list, and
runs on Sonnet; the orchestrator invokes them **in sequence**, summarizing each result before
starting the next, because every stage consumes the previous stage's output.

### Two shared contracts

Every agent prompt is concatenated with one or both of two shared blocks, so no agent can drift
from the others:

- **`DATA_SCHEMA`** — the full `portfolio.json` and `Entry` shape, plus the rules that bind everyone: media paths are absolute `/media/...` site paths, ids are stable URL slugs, and *never invent a value* (unknown scalar `null`, unknown list `[]`, unknown text `""`).
- **`STYLING_RULES`** — six hard Tailwind v4 rules learned from failures that build cleanly and break visually: no bare `[--var]` syntax, anchor `border-color`, no `text-wrap: pretty` on paragraphs, no global `max-width` on `<p>`, layout primitives own the grid, and `noEmit` in every tsconfig so `tsc -b` does not litter `src/` with `.js` and `.d.ts` files.

### The agents

**1. Migration Agent** — `Read, Glob, Grep, Write, Edit, Bash`
Runs once, and only if `portfolio.json` does not yet exist. The site started as hand-written
static HTML that had been edited past the point where the old generator data was accurate, so
this agent treats the *HTML as the source of truth* and lifts every page under `workspace/site/`
into structured data, cross-referencing the older JSON only for fields the HTML cannot carry
(jam themes, credit URLs, dates). It also writes `excluded.json`, copies the referenced media
into `public/media/`, and verifies every `src` resolves on disk. It preserves the old home page
ordering by choosing `featured` and `sortDate` values that reproduce it exactly.

**2. Content Agent** — `Read, Glob, Grep, Write, Edit`
Inventories the hand-written source folders (`workspace/projects/`,
`workspace/professional-experience/`) into `workspace/content/projects.json` — an inventory of
*folders*, not of the site. Those READMEs follow a fixed template, so the agent extracts
tagline, description, timeline, team composition, credits, jam result, tech stack, platforms,
features, media and links from known sections. It patches rather than replaces: new entries are
added, changed fields updated, nothing removed.

**3. About Agent** — `Read, Write, Edit`
Derives `about.json`, `hero.json` and `site.json` by aggregating tech stacks across all projects
into skill groups. Its central instruction is restraint: the bio, hero and skills already live
on the site have been hand-tuned, so the copy already in `portfolio.json` is authoritative and
the agent may only extend it — add a newly learned skill, mention a new project — never rewrite
a paragraph that is still true.

**4. Writer Agent** — `Read, Glob, Write, Edit`
Writes polished portfolio copy (`tagline`, `summary`, `description`, `highlights`, `features`)
into `workspace/copy/{projects|experience}/{id}.json`, but **only** for entries that are new and
not in `excluded.json`. It globs for existing copy first and never touches it: anything already
on the site keeps the wording it has. It copies `what_i_learned` verbatim and leaves it empty
rather than writing a reflection on someone else's behalf.

**5. Data Agent** — `Read, Glob, Grep, Write, Edit, Bash`
The only agent permitted to write `portfolio.json`. It merges the inventory and the copy files
under four strict, ordered rules: never remove an existing entry; never add an excluded id; for
an existing entry only fill fields that are `null`/`""`/`[]`, so hand edits always win over
generated data; add a new entry only when it is in the inventory, absent from `portfolio.json`,
and absent from `excluded.json`. It also derives `engineFamily` from the tech stack, maps status
strings onto the enum, copies new media into `public/`, then validates the whole file — unique
ids, non-empty titles, `YYYY-MM` sort dates, hero images that exist on disk — and reports
failures instead of patching them with invented data.

**6. Scaffold Agent** — `Read, Glob, Write, Edit`
Owns build configuration and the route table: `package.json`, `vite.config.ts` (including the
GitHub Pages output plugin), the tsconfig set, `index.html`, `main.tsx`, the `@theme` token
block in `src/styles/index.css`, the `Container`/`Section` primitives, `routes.tsx`, and
`data/types.ts` with its typed loader. If the app already exists it verifies the settings and
repairs drift rather than recreating anything. It never installs and never builds.

**7. Developer Agent** — `Read, Write, Glob, Grep, Edit`
Builds the components and pages, and reads `qa-report.md` first so each pass starts by fixing
the last pass's findings. Its hard rules are the architecture: no content hardcoded in a
component, no per-entry components, no `switch` on entry id, no conditional that names a
specific project, chrome lives in the layout, and sections render conditionally on data
presence. If a component needs a value the data lacks, the agent must extend the schema and
hand it to the Data Agent instead of inlining a string.

**8. Build Agent** — `Read, Glob, Bash, Write`
Installs, typechecks, builds. It stops and reports on the first failure rather than deleting
anything, because it operates on a live deploy repository. It is explicitly forbidden from
running any git command: review and deploy stay manual.

**9. QA Agent** — `Read, Glob, Grep, Write, Bash`
Validates and writes `workspace/qa-report.md` with stable finding ids (E1, W1, ...). It fixes
nothing — reporting and repair are separate roles. Nine check groups: data integrity; content
parity against `git show HEAD:` of the old static site, so the rewrite cannot silently lose a
page; media existence; **no repetition** (greps `src/` for project titles, credit names, itch.io
and github.com URLs, per-entry conditionals, duplicate header/footer markup — each hit is an
error, because the whole point is that content lives only in the JSON); build output shape; dead
Tailwind classes, including confirming the built CSS actually contains the utilities the
components use; accessibility and structure; routing, including that `HashScroll` exists and
that nav active state compares pathname *and* hash; and emitted build junk in `src/`.

### The orchestration loop

```
portfolio.json exists?  ──no──>  migration-agent
        │
        └──>  content-agent ──> about-agent ──> writer-agent ──> data-agent
                 ──> scaffold-agent ──> developer-agent ──> build-agent ──> qa-agent
                                                                               │
        re-run the agent that owns the error, then build + qa again  <──── errors?
                        (at most two repair rounds)
```

The orchestrator reads the QA report and routes each error back to the agent that owns it —
data problems to the Data Agent, component problems to the Developer Agent, output problems to
the Build Agent — then re-runs build and QA to verify. It caps itself at two repair rounds and
reports what remains rather than looping forever. It is also told to stop rather than let a
later agent delete files an earlier one failed to produce.

### What made this work

- **One shared schema, injected into every prompt.** The agents never have to negotiate a data shape at runtime.
- **Single-writer ownership.** Exactly one agent may write `portfolio.json`; exactly one owns build config; exactly one owns components. There is no merge conflict because there is no shared write.
- **Hand edits outrank generated output, always.** Several prompts exist mainly to say "do not rewrite what is already correct." The pipeline is safely re-runnable precisely because it is additive.
- **Least privilege per agent.** The About and Writer agents cannot run Bash. The QA agent cannot Edit. The Build agent cannot touch git.
- **QA as a separate role with a written artifact.** The report is a file, so the next Developer Agent pass begins by reading it — findings survive between runs instead of living in one conversation.
- **Past failures encoded as rules.** `STYLING_RULES` is a list of bugs that already happened once. Every one of them builds cleanly and breaks the site visually, which is exactly the class of bug that a passing build never catches.

The full streamed transcript of the last pipeline run — every delegation, tool call and file
write — is in `run.log.jsonl`.

### Where the pipeline ended and hand work began

Some of what is here now post-dates the generator and was added by hand or in follow-up
sessions: the Web/Games track system (`TrackContext`, `TrackToggle`, `TrackPicker`, the `tracks`
block in the data and the `tracks[]` field on every entry), and the move from building into a
separate `workspace/site/` deploy repo to building into `dist/` and publishing through GitHub
Actions. That is the merge policy working as designed — the pipeline can be re-run over
hand-edited output without stepping on it.
