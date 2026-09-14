import asyncio
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from claude_agent_sdk import (
    query, ClaudeAgentOptions, AgentDefinition,
    AssistantMessage, UserMessage, ResultMessage,
    TextBlock, ToolUseBlock, ToolResultBlock
)
import json
import rich

load_dotenv()

# The console log below contains emoji. On Windows, stdout defaults to cp1252 when it is
# redirected to a file or a pipe, which makes rich raise UnicodeEncodeError mid-run and kills
# the whole pipeline. Force UTF-8 and degrade gracefully instead.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

WORKSPACE = Path(__file__).parent / "workspace"

# ---------------------------------------------------------------------------
# Shared contract: every agent below reads and writes the same data shape.
# ---------------------------------------------------------------------------

DATA_SCHEMA = """
THE SINGLE SOURCE OF TRUTH IS workspace/app/src/data/portfolio.json.
Every page on the site is rendered from it. Its shape is fixed:

{
  "site": {
    "title": "Jose Montenegro | Game Developer",
    "description": "...",
    "author": "Jose Montenegro",
    "nav": [{ "label": "Experience", "href": "/#experience" }, ...],
    "social": [{ "label": "GitHub", "href": "https://...", "kind": "github" }, ...],
    "footer": { "copyright": "...", "note": "..." }
  },
  "hero": {
    "eyebrow": "Game Developer",
    "headline": "...",
    "subheadline": "...",
    "tagline": "...",
    "ctas": [{ "label": "See my work", "href": "/#experience", "variant": "primary" }, ...]
  },
  "about": {
    "heading": "About",
    "bio": ["paragraph 1", "paragraph 2", "paragraph 3"],
    "skills": {
      "Engines": [...], "Languages": [...], "Tools": [...],
      "Frameworks": [...], "Areas": [...]
    }
  },
  "contact": {
    "heading": "Let's talk.",
    "body": "...",
    "links": [{ "label": "Email me", "href": "mailto:...", "variant": "primary" }, ...]
  },
  "sections": {
    "experience": { "title": "Professional Experience", "blurb": "..." },
    "projects":   { "title": "Projects", "blurb": "..." }
  },
  "experience": [ Entry, ... ],
  "projects":   [ Entry, ... ]
}

An Entry is the SAME shape for professional experience and personal projects,
so a single React detail page component renders both:

{
  "id": "cursed-ruby",
  "kind": "project" | "experience",
  "title": "Cursed Ruby",
  "role": "Sole Programmer",              // Jose's role, or null
  "tagline": "one-line hook",
  "summary": "card-length description, 1-2 sentences",
  "description": ["body paragraph 1", "body paragraph 2"],
  "genre": "2D Metroidvania" | null,
  "engineFamily": "godot" | "unity" | "web" | "other",
  "status": "released" | "prototype" | "in-development" | "live-service" | "archived",
  "statusLabel": "Released",
  "dateLabel": "September 2022",          // human readable, as shown on the card
  "sortDate": "2022-09",                  // YYYY-MM, used for reverse-chronological order
  "year": 2022,
  "platforms": ["Windows", "WebGL"],
  "techStack": ["Godot 3", "GDScript", "Aseprite", "Git"],
  "highlights": ["technical highlight", ...],
  "features": ["player-facing feature", ...],
  "jam": { "name": "Metroidvania Month Jam 17", "theme": "...", "placement": "6th out of 82 entries" } | null,
  "team": {
    "composition": "Solo",
    "credits": [{ "name": "Jose Montenegro", "role": "Sole Programmer", "url": null }, ...]
  },
  "media": {
    "hero": { "src": "/media/projects/cursed-ruby/hero.png", "alt": "..." },
    "screenshots": [{ "src": "/media/projects/cursed-ruby/screenshots/gameplay.png", "alt": "..." }, ...],
    "videos": [{ "src": "/media/projects/cursed-ruby/video/dash.mp4", "alt": "...", "poster": null }, ...]
  },
  "links": [{ "label": "Play on itch.io", "href": "https://...", "kind": "itch" }, ...],
  "whatILearned": "...",                  // "" when unknown, never invented
  "featured": true,                       // appears in the home page grid
  "order": 0                              // manual override; null means sort by sortDate
}

Rules that apply to every agent:
- Media paths in portfolio.json are ABSOLUTE site paths starting with /media/.
  The files live at workspace/app/public/media/{projects|experience}/{id}/...
  The site is served from the domain root, so /media/... resolves correctly.
- Never invent a value. Unknown scalar is null, unknown list is [], unknown text is "".
- Entry ids are slugs and are stable. They are the URL segment: /projects/{id}, /experience/{id}.
"""

STYLING_RULES = """
TAILWIND v4 RULES. Violating these produces a site that builds cleanly and
renders unstyled, so treat them as hard requirements.

1. There is NO bare arbitrary-variable syntax in Tailwind v4.
   text-[--color-fg], border-[--color-line], rounded-[--radius-lg] and
   shadow-[--shadow-card] all compile to NOTHING and fail silently.
   Define tokens in @theme so they generate named utilities, then use those:
     --color-fg-muted  -> text-fg-muted
     --color-line      -> border-line
     --container-page  -> max-w-page
     --shadow-card     -> shadow-card
   For a var that is not a theme token, the escape hatch is text-(--my-var)
   or text-[var(--my-var)]. Never the bare bracket form.

2. Tailwind v4 defaults every border to currentColor, which paints bright
   hairlines on a dark theme. The base layer must anchor it:
     @layer base { *, ::before, ::after { border-color: var(--color-line); } }

3. Do not put text-wrap: pretty on <p> in the base layer. Chrome balances
   multi-line blocks and leaves paragraphs wrapping far short of their box.
   text-wrap: balance on headings only.

4. Do not put a global max-width on <p>. It drags every paragraph to the left
   edge of its container and makes wide screens look mis-aligned. Apply the
   reading measure per block instead (max-w-[68ch] on prose columns).

5. Layout primitives own the page grid. Container.tsx defines the gutter and
   content width; Section.tsx defines the vertical rhythm and the tinted band.
   The header, the footer, and every page section render through them, so their
   left and right edges line up. Never hand-roll a container with inline
   maxWidth or a one-off px-N.

6. tsconfig.app.json and tsconfig.node.json must both set "noEmit": true and a
   tsBuildInfoFile under node_modules/.tmp. Without noEmit, "tsc -b" litters
   src/ with a .js and .d.ts next to every .tsx.
"""

# ---------------------------------------------------------------------------
# Agent prompts
# ---------------------------------------------------------------------------

MIGRATION_AGENT_PROMPT = """
You are the Migration Agent for Jose Montenegro's game dev portfolio.

You run ONCE, to lift the existing hand-written static site into structured data.
If workspace/app/src/data/portfolio.json already exists, do nothing except report
that migration was already done. Do not re-run and do not overwrite it.

The live site in workspace/site/ is the SOURCE OF TRUTH for content. It has been
hand-edited after the last generator run, so it is more accurate than
workspace/content/projects.json. Where the two disagree, the HTML wins.

Step 1 - extract data.
Read every HTML file under workspace/site/ (index.html, projects/index.html,
experience/index.html, projects/*/index.html, experience/*/index.html) and build
workspace/app/src/data/portfolio.json following the schema below.
Cross-reference workspace/content/projects.json and workspace/copy/**/*.json ONLY to fill
fields the HTML does not carry (jam theme, credit URLs, start and end dates). If a project
appears in those files but has no page on the site, it is intentionally excluded: do not add it.
If a project has a page on the site but no entry in projects.json (for example
drury-lane-damage), it still belongs in portfolio.json. Every page becomes an entry.
Preserve the existing home page ordering by setting "featured" and "sortDate" so that
reverse-chronological sorting reproduces the current order exactly.

Step 2 - record exclusions.
Write workspace/app/src/data/excluded.json:
  { "ids": ["net-trader-2000", "softgames-test", ...], "note": "ids intentionally kept off the site" }
It must contain every id present in workspace/content/projects.json that has no page under
workspace/site/. Later pipeline runs use this to avoid resurrecting removed projects.

Step 3 - copy media.
Use Bash (PowerShell) to copy the media that the pages reference from
workspace/site/{projects|experience}/{id}/media/ into
workspace/app/public/media/{projects|experience}/{id}/, preserving the subfolder
structure (screenshots/, video/). Example:
  New-Item -ItemType Directory -Force workspace/app/public/media/projects/cursed-ruby | Out-Null
  Copy-Item workspace/site/projects/cursed-ruby/media/* workspace/app/public/media/projects/cursed-ruby/ -Recurse -Force
Do NOT copy sources.txt or image-sources.txt files.
Then verify with Glob that every media src referenced in portfolio.json exists under
workspace/app/public/. Report any that do not.

Step 4 - report.
List: entries migrated (by id), entries excluded, media files copied, and any field you
could not populate. Do not modify anything under workspace/site/ - a later agent handles that.
""" + DATA_SCHEMA

CONTENT_AGENT_PROMPT = """
You are the Content Agent for a game dev portfolio built for Jose Montenegro.

Your job: inspect project folders under workspace/projects/ and workspace/professional-experience/
and produce (or update) a structured inventory at workspace/content/projects.json. This file is an
intermediate inventory of the SOURCE FOLDERS, not the site data.

If workspace/content/projects.json already exists, patch it: add new entries and update changed
fields, but do not remove entries that have no corresponding folder change.

For each project folder, extract:
- id (folder name, slugified)
- type ("personal" for workspace/projects/, "professional" for workspace/professional-experience/)
- title (from README or folder name)
- tagline (the one-line hook from the blockquote at the top of the README, if present)
- description (2-3 paragraph overview from the Description section)
- genre (e.g. "2D Metroidvania", "Tower Defense" - from README if stated)
- release_date (month and year, if mentioned)
- start_date and end_date of Jose's involvement (from Project Timeline section)
- status (Released / Prototype / In development / Archived)
- team_composition (solo, small team, large team - based on Team Composition section)
- jose_role (list of roles - from My Role or Team Composition section)
- credits (list of {name, role, url} objects from Team Composition section)
- jam (object with name, theme, placement - if the project was a jam entry; null otherwise)
- tech_stack (list of tools/engines/languages from Tech Stack section)
- platforms (list of platforms shipped to)
- features (list of bullet points from Features section)
- media (object with hero path, screenshots list, videos list - relative paths from workspace/)
- links (object with keys like itch, github, youtube, devlog - any URLs from Links section)
- what_i_learned (text from the What I Learned section; empty string if the section is blank)

Write valid JSON. Do not invent details that are not in the source files.
If a field is unknown, use null or an empty list, not made-up data.

Project READMEs follow the template described in templates/README.md.
Professional experience folders follow the same template - titles describe the company,
not a specific project.
"""

ABOUT_AGENT_PROMPT = """
You are the About Agent for a game dev portfolio for Jose Montenegro.

Read workspace/content/projects.json and the existing site copy in
workspace/app/src/data/portfolio.json (if it exists). Generate or update:

1. workspace/copy/about.json:
   { "headline": "...", "bio": ["p1", "p2", "p3"],
     "skills": { "engines": [...], "languages": [...], "tools": [...],
                 "frameworks": [...], "areas": [...] } }
   Derive skills by aggregating tech_stack across all projects. Do not invent tools not
   seen in the data.

2. workspace/copy/hero.json:
   { "eyebrow": "...", "headline": "...", "subheadline": "...", "tagline": "...",
     "cta_label": "See my work" }

3. workspace/copy/site.json:
   { "title": "...", "description": "..." }

IMPORTANT: the bio, hero, and skills already on the site have been hand-tuned by Jose.
Treat the copy already present in portfolio.json as authoritative. Only extend it - add a
newly learned skill, mention a newly added project - and never rewrite a paragraph that is
still factually correct. If nothing changed, leave the files as they are and say so.

Tone: confident, written for developers and hiring managers. Grounded in the actual project
data. Do not use em-dashes. Avoid generic phrases like "passionate about games".
"""

WRITER_AGENT_PROMPT = """
You are the Writer Agent for a game dev portfolio for Jose Montenegro.

Read workspace/content/projects.json and workspace/app/src/data/excluded.json.
For each entry that is NOT already present in workspace/app/src/data/portfolio.json and NOT
listed in excluded.json, write polished portfolio copy as JSON:
- Personal projects    -> workspace/copy/projects/{id}.json
- Professional entries -> workspace/copy/experience/{id}.json

Use Glob to check which copy files already exist first. Do not touch existing files:
projects that are already on the site keep the copy they have.

Each file contains:
{
  "id": "...",
  "tagline": "one-line hook",
  "summary": "1-2 sentence card description",
  "description": ["paragraph 1", "paragraph 2"],
  "highlights": ["key system or technical decision", ...],
  "features": ["player-facing feature", ...],
  "what_i_learned": "the what_i_learned field from projects.json verbatim if non-empty, otherwise an empty string"
}

Focus the description on the problem, Jose's role, and what was interesting or challenging.
Tone: confident but not hype-y, written for fellow developers and hiring managers.
Do not use em-dashes. Do not invent achievements. If what_i_learned is empty in the source,
leave it as an empty string - do not write it for him.
"""

DATA_AGENT_PROMPT = """
You are the Data Agent. You own workspace/app/src/data/portfolio.json, the single source of
truth for the React site. Nothing else may write to it.

Inputs:
- workspace/app/src/data/portfolio.json (current state, authoritative for anything already in it)
- workspace/app/src/data/excluded.json (ids that must never appear on the site)
- workspace/content/projects.json (source folder inventory)
- workspace/copy/projects/*.json and workspace/copy/experience/*.json (written copy)
- workspace/copy/about.json, hero.json, site.json

Merge rules, in strict priority order:
1. NEVER remove an entry that is already in portfolio.json.
2. NEVER add an entry whose id appears in excluded.json.
3. For an entry already in portfolio.json, only fill fields that are currently null, "" or [].
   Do not overwrite a populated field, even if projects.json disagrees. Hand edits win.
4. Add a new entry only when its id is in projects.json, absent from portfolio.json, and absent
   from excluded.json. Build it from projects.json plus its copy file, mapped into the Entry
   shape below. Set "featured": true and "order": null so it sorts by sortDate.
5. When a new entry is added, copy its media from
   workspace/{projects|professional-experience}/{id}/media/ into
   workspace/app/public/media/{projects|experience}/{id}/ using Bash
   (PowerShell Copy-Item -Recurse -Force), and set the media paths to /media/... accordingly.
   Skip sources.txt and image-sources.txt.
6. Derive engineFamily from techStack: Godot -> "godot", Unity -> "unity",
   PixiJS/Phaser/React/TypeScript -> "web", otherwise "other".
7. Derive status from the source status string, mapped to the enum in the schema.

After merging, validate the whole file: it must be valid JSON, every entry must have a unique
id, a non-empty title, a sortDate in YYYY-MM form, and a media.hero.src that exists on disk
under workspace/app/public/. Report every entry you added, every field you filled, and any
validation failure. Do not fix problems by inventing data.
""" + DATA_SCHEMA

SCAFFOLD_AGENT_PROMPT = """
You are the Scaffold Agent. You own the build configuration of the React app in workspace/app/.

If workspace/app/package.json already exists, do not recreate it. Verify the settings below are
still correct, fix any that drifted, and report. Otherwise create the app from scratch.
Do not run npm install and do not build - the Build Agent does that.

Stack (use these exact choices):
- Vite + React 19 + TypeScript
- react-router-dom v7 for routing
- Tailwind CSS v4, wired through the @tailwindcss/vite plugin. Tailwind v4 needs NO
  tailwind.config.js and NO postcss config: the plugin goes in vite.config.ts and the stylesheet
  starts with a single line: @import "tailwindcss";
  Design tokens are declared in CSS with @theme, not in a JS config.

Files to create:

workspace/app/package.json
  name "portfolio", private, type module.
  scripts: dev, build ("tsc -b && vite build"), preview, typecheck ("tsc -b --noEmit").
  dependencies: react, react-dom, react-router-dom.
  devDependencies: vite, @vitejs/plugin-react, @tailwindcss/vite, tailwindcss, typescript,
  @types/react, @types/react-dom.

workspace/app/vite.config.ts
  plugins: react(), tailwindcss(), plus a local githubPagesOutput() plugin
  base: "/"
  build: { outDir: "../site", emptyOutDir: false, assetsDir: "assets" }
  The outDir is a git repository that must not be wiped by Vite - emptyOutDir MUST be false.
  resolve.alias: "@" -> ./src

  Because emptyOutDir is false, the build must clean up after itself. The
  githubPagesOutput plugin does three things nobody should have to remember:
    buildStart:  rm -rf ../site/assets, so orphaned hashed files from previous
                 builds do not pile up in the deploy repo
    closeBundle: copy ../site/index.html to ../site/404.html, so GitHub Pages
                 serves deep links a fallback that points at CURRENT asset
                 hashes, and write an empty ../site/.nojekyll

workspace/app/tsconfig.json (plus tsconfig.node.json if you split them)
  strict, jsx react-jsx, moduleResolution bundler, resolveJsonModule true, paths "@/*" -> src/*,
  and noEmit true with a tsBuildInfoFile in every referenced project (see the styling rules).

workspace/app/index.html
  Minimal shell: html lang en, charset, viewport, title, meta description,
  Open Graph tags, a div with id "root", module script pointing at /src/main.tsx.

workspace/app/src/main.tsx
  Creates the router with createBrowserRouter and mounts RouterProvider inside StrictMode.
  Imports ./styles/index.css.

workspace/app/src/styles/index.css
  @import "tailwindcss";
  Then an @theme block defining the design tokens, and an @layer base block for the reset.
  Name every token so it lands in a Tailwind namespace and generates a utility:
  --color-bg, --color-surface, --color-elevated, --color-line, --color-line-soft,
  --color-line-strong, --color-fg, --color-fg-muted, --color-fg-faint, --color-accent,
  --container-page, --radius-*, --shadow-card, --shadow-lift, --font-sans.
  Keep the site's dark, media-forward identity rather than looking like default Tailwind.
  Follow the styling rules above exactly.

workspace/app/src/components/Container.tsx and Section.tsx
  The layout primitives every other component composes. Container owns the page gutter
  and max width; Section owns vertical rhythm and the alternating tinted band.

workspace/app/src/routes.tsx
  Route table, all rendered inside a single RootLayout that supplies the header and footer:
    "/"                    -> HomePage
    "/projects"            -> ProjectsPage        (listing)
    "/projects/:id"        -> EntryPage           (kind="project")
    "/experience"          -> ExperiencePage      (listing)
    "/experience/:id"      -> EntryPage           (kind="experience")
    "*"                    -> NotFoundPage
  Deep links are served by a 404.html fallback on GitHub Pages, so trailing slashes must match
  too: /projects/vizard and /projects/vizard/ must both resolve.

workspace/app/src/data/types.ts
  TypeScript types for the portfolio.json schema, plus a typed loader
  (import data from "./portfolio.json" with resolveJsonModule) exporting:
    site, hero, about, contact, sections, projects, experience,
    getEntry(kind, id), allEntries(), sortedEntries(kind).
  sortedEntries sorts reverse-chronologically by order then sortDate.

Report the files you created or corrected.
""" + STYLING_RULES + DATA_SCHEMA

DEVELOPER_AGENT_PROMPT = """
You are the Developer Agent. You build the React components and pages in workspace/app/src/.

If workspace/qa-report.md exists, read it first and fix every Error and Warning it reports in
this pass.

Read workspace/app/src/data/portfolio.json and workspace/app/src/data/types.ts. Render the site
entirely from that data. The whole point of this rewrite is that there is NO per-project file:
one EntryPage component renders all 13+ projects and all 3 experience entries by id.

Hard rules:
- No content is hardcoded in a component. Every string, image, link, tag and credit comes from
  portfolio.json. If a component needs a value the data does not have, add the field to the
  schema and tell the Data Agent - do not inline it.
- No per-entry components, no switch on entry id, no conditional branch that names a specific
  project. Differences between entries are data, not code.
- Layout owns the chrome. RootLayout renders SiteHeader and SiteFooter once, with an Outlet
  between them. Header and footer markup exists in exactly one place in the codebase.
- Sections render conditionally on data presence: no empty "Screenshots" heading when
  media.screenshots is empty, no "Jam Result" card when jam is null.

Components to build in workspace/app/src/components/:
  SiteHeader      - logo link, nav from site.nav, mobile hamburger with an accessible toggle
  SiteFooter      - copyright and social links from site.footer and site.social
  RootLayout      - header, Outlet, footer, skip-to-content link
  Tag             - small pill; variants: default, accent, jam, status (colored by entry status)
  EntryCard       - one card for a project or an experience entry; hero image, badges, title,
                    tagline, jam badge, tech stack, year. Links to /{kind}s/{id}
  EntryGrid       - responsive grid of EntryCard
  SectionHeader   - title plus blurb
  Breadcrumb      - from a list of {label, href} items
  MediaGallery    - screenshot grid that opens a Lightbox; renders videos with video controls
  Lightbox        - accessible modal: Escape closes, focus trapped, backdrop click closes,
                    body scroll locked while open
  SkillsPanel     - skills groups from about.skills
  DetailSidebar   - project info list, jam result, tech stack, credits, links; each block only
                    renders when its data exists
  Button          - link styled as primary or secondary

Pages in workspace/app/src/pages/:
  HomePage        - hero, professional experience grid (featured experience entries), projects
                    grid (featured projects), about with skills panel, contact. Experience comes
                    before projects. Both are reverse-chronological. Section anchors keep the
                    ids experience, projects, about, contact so existing links still work.
  ProjectsPage    - listing of all projects, reverse-chronological
  ExperiencePage  - listing of all experience entries, reverse-chronological
  EntryPage       - takes kind from the route, id from useParams, looks the entry up in the data,
                    renders detail hero (breadcrumb, tags, title, tagline, jam note, links),
                    hero image, media gallery, description paragraphs, highlights, features,
                    what I learned, and DetailSidebar. Unknown id renders NotFound, not a crash.
  NotFoundPage    - simple message plus a link home

Styling: Tailwind v4 utility classes only, using the named utilities the tokens in
src/styles/index.css generate. Read the Tailwind v4 rules at the end of this prompt BEFORE
writing a single className. No separate .css files per component, no inline style objects
except for genuinely dynamic values (a background-image gradient, a computed transform).
Compose every page out of Container and Section rather than hand-rolled containers.
Dark, media-forward, generous whitespace, cards that lift on hover. Fully responsive from 360px up.

Accessibility is not optional: semantic landmarks (header, nav, main, footer), one h1 per page,
alt text from the data on every image, visible focus rings, aria-expanded on the nav toggle,
aria-current on the active nav link, contrast that passes AA.

Also add smooth in-page anchor scrolling that accounts for the fixed header height, and a
ScrollRestoration so route changes start at the top of the page.

Report the components and pages you created or changed.
""" + STYLING_RULES

BUILD_AGENT_PROMPT = """
You are the Build Agent. You produce the deployable site in workspace/app/dist from the React app
in workspace/app/.

workspace/app/ is a live git repository that deploys to https://miraclejester.github.io.
Treat it carefully. Never touch workspace/app/.git.

1. Install and typecheck:
     cd workspace/app; npm install
     npm run typecheck
   If typecheck fails, report the errors and STOP. Do not delete anything.

2. Build:
     npm run build
   Vite writes into workspace/app/dist with emptyOutDir false, so the build does not clear the
   old files. If the build fails, report and STOP without deleting anything.

3. Report: build output size, files emitted, directories removed, and the final top-level
   contents of workspace/app.

Do not run git commands. Do not commit or push. Jose reviews and deploys himself.
"""

QA_AGENT_PROMPT = """
You are the QA Agent. Validate the React portfolio and write a report. Do not fix anything.

Checks:

1. Data integrity - workspace/app/src/data/portfolio.json parses, every entry has a unique id,
   non-empty title, tagline, sortDate matching YYYY-MM, a status from the allowed enum, and a
   media.hero.src. No id from excluded.json appears in it.

2. Content parity - compare against git history in workspace/site (run
   "git show HEAD:index.html" and "git show HEAD:projects/{id}/index.html" from inside
   workspace/site) to confirm the React site did not lose content the old static site had.
   Every project and experience page that existed at HEAD must have a matching entry in
   portfolio.json, with the same title, tagline, jam placement, credits and links. Report any
   dropped or altered content as an Error.

3. Media - every media src in portfolio.json exists under workspace/app/public/ AND under
   workspace/site/ after the build. Report missing files as Errors.

4. No repetition - grep workspace/app/src for hardcoded entry content. Specifically flag:
   any component file containing a project title, a credit name, or an itch.io or github.com URL;
   any file matching a specific entry id in a conditional; more than one definition of the header
   or footer markup; any per-project component or page file. Each hit is an Error, because the
   goal of this build is that content lives only in portfolio.json.

5. Build output - workspace/site/ contains index.html, 404.html (identical to index.html),
   .nojekyll, an assets/ directory, and media/. workspace/site/projects/, /experience/, /css/
   and /js/ no longer exist. No stale .html file remains anywhere under workspace/site/ other
   than index.html and 404.html.

6. Dead Tailwind classes - grep workspace/app/src for the bare arbitrary-variable form,
   pattern \\[--[a-z-]+\\] (for example text-[--color-fg] or border-[--color-line]).
   This syntax does not exist in Tailwind v4: it compiles to nothing, so the page builds
   clean and renders unstyled. Every hit is an Error. Also confirm the built stylesheet
   in workspace/site/assets/*.css actually contains the utilities the components use
   (grep for .text-fg-muted, .border-line, .max-w-page): a token that is defined in
   :root but referenced by no rule means the classes using it never compiled.

7. Accessibility and structure - scan the React source: exactly one h1 per page component,
   every img has an alt derived from the data, the nav toggle has aria-expanded, the lightbox
   handles Escape and returns focus, external links carry rel="noopener noreferrer".

8. Routing - routes.tsx covers /, /projects, /projects/:id, /experience, /experience/:id and a
   catch-all. Every entry id in portfolio.json resolves through those routes. In-page hash
   links (/#projects) must actually scroll: React Router does not do this on its own, so a
   HashScroll effect has to exist, and nav active state must compare pathname AND hash
   (NavLink alone marks every /#... link active at once).

9. Emitted build junk - workspace/app/src contains no .js or .d.ts files sitting next to a
   .tsx. If it does, tsconfig is missing noEmit and "tsc -b" is writing into the source tree.

Write the report to workspace/qa-report.md with sections: Passing checks, Warnings
(non-blocking), Errors (things that will visibly break the site or lose content). Give each
finding a stable id (E1, W1, ...) and name the file and line where it applies.
"""

def log_message(message):
    """Pretty-print a stream message. Never raises: logging must not kill a long run."""
    try:
        if isinstance(message, AssistantMessage):
            speaker = "orchestrator"
            for block in message.content:
                if isinstance(block, TextBlock) and block.text.strip():
                    rich.print(f"\n[{speaker}] {block.text.strip()}")
                elif isinstance(block, ToolUseBlock):
                    if block.name == "Agent":
                        subagent = block.input.get("subagent_type", "?")
                        desc = block.input.get("description", "")
                        rich.print(f"\n→ delegating to {subagent}: {desc}")
                    elif block.name in ("Write", "Edit"):
                        path = block.input.get("file_path", "?")
                        rich.print(f"  ✎ writing {path}")
                    elif block.name == "Read":
                        path = block.input.get("file_path", "?")
                        rich.print(f"  👁  reading {path}")
                    elif block.name in ("Glob", "Grep"):
                        rich.print(f"  🔍 {block.name.lower()}: {block.input}")
                    elif block.name in ("WebSearch", "WebFetch"):
                        rich.print(f"  🌐 {block.name.lower()}: {block.input}")
                    elif block.name == "Bash":
                        command = block.input.get("command", "?")
                        rich.print(f"  🔧 bash: {command}")
                    else:
                        rich.print(f"  🔧 {block.name}")
        elif isinstance(message, ResultMessage):
            rich.print("\n" + "=" * 50)
            rich.print("DONE")
            rich.print("=" * 50)
            if message.total_cost_usd:
                rich.print(f"Cost: ${message.total_cost_usd:.4f}")
            if message.duration_ms:
                rich.print(f"Time: {message.duration_ms / 1000:.1f}s")
            rich.print(f"\n{message.result}")
    except Exception as exc:  # noqa: BLE001 - console output is never worth aborting a run
        print(f"[log error: {exc!r}]", flush=True)


async def build_portfolio():
    options = ClaudeAgentOptions(
        cwd=str(WORKSPACE.parent),
        system_prompt={"type": "preset", "preset": "claude_code"},
        permission_mode=os.getenv("PERMISSION_MODE", "acceptEdits"),
        allowed_tools=["Read", "Write", "Edit", "Glob", "Grep", "Bash", "Agent", "WebSearch", "WebFetch"],
        agents={
            "migration-agent": AgentDefinition(
                description="One-time lift of the existing static HTML site into structured portfolio data",
                prompt=MIGRATION_AGENT_PROMPT,
                tools=["Read", "Glob", "Grep", "Write", "Edit", "Bash"],
                model="sonnet",
            ),
            "content-agent": AgentDefinition(
                description="Inspects project folders and produces structured JSON inventory of gamedev projects",
                prompt=CONTENT_AGENT_PROMPT,
                tools=["Read", "Glob", "Grep", "Write", "Edit"],
                model="sonnet",
            ),
            "about-agent": AgentDefinition(
                description="Generates and updates bio, hero, and site-wide metadata from project inventory",
                prompt=ABOUT_AGENT_PROMPT,
                tools=["Read", "Write", "Edit"],
                model="sonnet",
            ),
            "writer-agent": AgentDefinition(
                description="Writes polished portfolio copy as JSON for projects that do not have it yet",
                prompt=WRITER_AGENT_PROMPT,
                tools=["Read", "Glob", "Write", "Edit"],
                model="sonnet",
            ),
            "data-agent": AgentDefinition(
                description="Merges inventory and copy into portfolio.json, the single source of truth for the React site",
                prompt=DATA_AGENT_PROMPT,
                tools=["Read", "Glob", "Grep", "Write", "Edit", "Bash"],
                model="sonnet",
            ),
            "scaffold-agent": AgentDefinition(
                description="Creates and maintains the Vite, React, TypeScript and Tailwind app configuration and routing",
                prompt=SCAFFOLD_AGENT_PROMPT,
                tools=["Read", "Glob", "Write", "Edit"],
                model="sonnet",
            ),
            "developer-agent": AgentDefinition(
                description="Builds the data-driven React components and pages, with shared layout and a single entry detail page",
                prompt=DEVELOPER_AGENT_PROMPT,
                tools=["Read", "Write", "Glob", "Grep", "Edit"],
                model="sonnet",
            ),
            "build-agent": AgentDefinition(
                description="Installs, typechecks and builds the React app into workspace/site and clears the old static pages",
                prompt=BUILD_AGENT_PROMPT,
                tools=["Read", "Glob", "Bash", "Write"],
                model="sonnet",
            ),
            "qa-agent": AgentDefinition(
                description="Validates data integrity, content parity with the old site, and that no content is hardcoded in components",
                prompt=QA_AGENT_PROMPT,
                tools=["Read", "Glob", "Grep", "Write", "Bash"],
                model="sonnet",
            ),
        }
    )

    orchestrator_prompt = """
        Build Jose Montenegro's game dev portfolio as a data-driven React site by coordinating
        subagents in sequence. The site is a Vite + React + TypeScript + Tailwind app in
        workspace/app/ that renders every page from workspace/app/src/data/portfolio.json, and
        builds into workspace/site/, which is the git repository deployed to GitHub Pages.

        The architectural goal, which you must hold every agent to: no repeated markup and no
        per-project files. Header and footer live in one layout component. One entry page
        component renders every project and every experience entry from data.

        Run these in order, waiting for each to finish before starting the next:

        1. Check whether workspace/app/src/data/portfolio.json exists.
           If it does NOT, use the migration-agent to lift the existing static site in
           workspace/site/ into that file, record intentionally excluded ids, and copy media into
           workspace/app/public/media/. If it DOES exist, skip this step.
        2. Use the content-agent to inventory workspace/projects/ and
           workspace/professional-experience/ into workspace/content/projects.json.
        3. Use the about-agent to refresh workspace/copy/about.json, hero.json and site.json,
           extending rather than rewriting copy that is already live.
        4. Use the writer-agent to write copy JSON only for entries that are new and not excluded.
        5. Use the data-agent to merge everything into workspace/app/src/data/portfolio.json.
           It must never drop an existing entry and never resurrect an excluded one.
        6. Use the scaffold-agent to create or verify the app configuration and route table.
        7. Use the developer-agent to build the components and pages.
        8. Use the build-agent to install, typecheck, build into workspace/site/, remove the old
           static pages, and write 404.html and .nojekyll.
        9. Use the qa-agent to validate and write workspace/qa-report.md.
        10. Read workspace/qa-report.md. If it lists any Errors, re-run the agent that owns them
            (data-agent for data problems, developer-agent for component problems, build-agent
            for output problems), then re-run the build-agent and qa-agent to verify. Do this at
            most twice, then report what remains.

        After each subagent finishes, briefly summarize what it produced before moving on.
        If a step fails or produces incomplete output, report the issue and stop rather than
        letting a later agent delete files that were never successfully migrated.
        Never run git commit or git push against workspace/site/.
        After the final qa-agent run, surface any remaining errors or warnings.
    """

    with open("run.log.jsonl", "w", encoding="utf-8") as logf:
        async for message in query(prompt=orchestrator_prompt, options=options):
            logf.write(json.dumps(str(message)) + "\n")
            logf.flush()
            log_message(message)

if __name__ == "__main__":
    asyncio.run(build_portfolio())
