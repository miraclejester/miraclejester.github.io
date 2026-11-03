import { Link } from "react-router-dom";
import { resolveEntryTrack, type Entry } from "@/data/types";
import { useTrack } from "@/context/TrackContext";
import Tag from "./Tag";

interface EntryCardProps {
  entry: Entry;
}

const entryHref = (entry: Entry) =>
  entry.kind === "experience" ? `/experience/${entry.id}` : `/projects/${entry.id}`;

/** The address shown in a browser card's URL bar: the entry's first link, or its page here. */
function displayUrl(entry: Entry) {
  const href = entry.links[0]?.href;
  if (href?.startsWith("http")) {
    try {
      const url = new URL(href);
      return (url.host + url.pathname).replace(/\/$/, "");
    } catch {
      // Fall through to the site path.
    }
  }
  return entryHref(entry).slice(1);
}

function HeroImage({ entry, className }: { entry: Entry; className: string }) {
  return entry.media.hero ? (
    <img
      src={entry.media.hero.src}
      alt={entry.media.hero.alt}
      className={className}
      loading="lazy"
    />
  ) : (
    <div
      className={`${className} flex items-center justify-center text-sm text-fg-faint`}
      role="img"
      aria-label="No preview available"
    >
      No preview available
    </div>
  );
}

/** Title as a stretched link: the whole card is clickable, one link in the a11y tree. */
function TitleLink({ entry, className }: { entry: Entry; className: string }) {
  return (
    <Link
      to={entryHref(entry)}
      className={`transition-colors before:absolute before:inset-0 before:z-10 before:content-[''] group-hover:text-accent ${className}`}
    >
      {entry.title}
    </Link>
  );
}

function Badges({ entry }: { entry: Entry }) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <Tag label={entry.statusLabel} variant="status" status={entry.status} />
      {entry.jam?.placement && <Tag label={entry.jam.placement} variant="jam" />}
    </div>
  );
}

function Footer({ entry, className = "" }: { entry: Entry; className?: string }) {
  return (
    <div className={`flex flex-wrap items-center justify-between gap-3 ${className}`}>
      <div className="flex flex-wrap gap-1.5">
        {entry.techStack.slice(0, 3).map((tech) => (
          <Tag key={tech} label={tech} />
        ))}
        {entry.techStack.length > 3 && <Tag label={`+${entry.techStack.length - 3}`} />}
      </div>
      <span className="shrink-0 text-xs tabular-nums text-fg-faint">{entry.year}</span>
    </div>
  );
}

/** Web work, framed as a browser window with the entry's address in the URL bar. */
function BrowserCard({ entry }: EntryCardProps) {
  return (
    <article className="browser-window group relative flex flex-col overflow-hidden rounded-xl">
      {/* Window chrome: traffic lights and a raised tab, then the address bar */}
      <div aria-hidden="true" className="browser-chrome">
        <div className="flex items-end gap-3 px-3 pt-2.5">
          <div className="flex shrink-0 gap-1.5 pb-2.5">
            <span className="h-2.5 w-2.5 rounded-full bg-[#ff5f57]" />
            <span className="h-2.5 w-2.5 rounded-full bg-[#febc2e]" />
            <span className="h-2.5 w-2.5 rounded-full bg-[#28c840]" />
          </div>
          <div className="relative flex min-w-0 max-w-[70%] items-center gap-2 rounded-t-lg bg-[#2f3747] px-3 py-1.5 text-[11px] font-medium text-fg-muted shadow-[inset_0_1px_0_rgb(255_255_255/0.08)]">
            <span className="h-2 w-2 shrink-0 rounded-sm bg-gradient-to-br from-accent to-accent-2" />
            <span className="truncate">{entry.title}</span>
            <span className="ml-1 shrink-0 text-fg-faint">×</span>
          </div>
        </div>
        <div className="flex items-center gap-2 bg-[#2f3747] px-3 py-2">
          <span className="shrink-0 text-xs text-fg-faint">&larr;</span>
          <span className="shrink-0 text-xs text-fg-faint">&rarr;</span>
          <div className="flex min-w-0 flex-1 items-center gap-1.5 rounded-full border border-white/5 bg-[#151a23] px-3 py-1 text-[11px] text-fg-muted transition-colors group-hover:text-fg">
            <svg viewBox="0 0 16 16" className="h-3 w-3 shrink-0 text-accent" fill="currentColor">
              <path d="M5 7V5a3 3 0 1 1 6 0v2h.5A1.5 1.5 0 0 1 13 8.5v5a1.5 1.5 0 0 1-1.5 1.5h-7A1.5 1.5 0 0 1 3 13.5v-5A1.5 1.5 0 0 1 4.5 7H5Zm1.5 0h3V5a1.5 1.5 0 1 0-3 0v2Z" />
            </svg>
            <span className="truncate font-mono">{displayUrl(entry)}</span>
          </div>
        </div>
      </div>

      <div className="overflow-hidden border-y border-black/40 bg-elevated">
        <HeroImage
          entry={entry}
          className="aspect-video w-full object-cover object-top transition-transform duration-500 group-hover:scale-[1.03]"
        />
      </div>

      <div className="browser-page flex flex-1 flex-col gap-4 p-6">
        <Badges entry={entry} />
        <div className="flex flex-col gap-2">
          <h3 className="text-fg">
            <TitleLink entry={entry} className="" />
          </h3>
          {entry.role && <p className="text-sm font-medium text-accent">{entry.role}</p>}
          <p className="line-clamp-3 text-sm leading-relaxed text-fg-muted">{entry.tagline}</p>
        </div>
        <div className="flex-1" />
        <Footer entry={entry} className="border-t border-line-soft pt-4" />
      </div>
    </article>
  );
}

/** Game work, as a cartridge: grip ridges, a sticker label with the art, gold pins below. */
function CartridgeCard({ entry }: EntryCardProps) {
  return (
    <article className="cartridge group relative flex">
      <div className="cartridge-shell flex flex-1 flex-col px-4 pb-0 pt-3">
        <div aria-hidden="true" className="cartridge-grip mx-auto mb-3 h-3 w-1/2 rounded-sm" />

        {/* Sticker label */}
        <div className="overflow-hidden rounded-md border-[3px] border-[#14161b] bg-[#14161b] shadow-[0_0_0_1px_rgb(255_255_255/0.06)]">
          <div className="overflow-hidden">
            <HeroImage
              entry={entry}
              className="aspect-video w-full object-cover transition-transform duration-500 group-hover:scale-[1.04]"
            />
          </div>
          <div className="flex items-center justify-between gap-2 bg-accent px-3 py-1.5 text-bg">
            <h3 className="font-pixel min-w-0 truncate text-base font-bold leading-tight tracking-normal">
              <TitleLink entry={entry} className="group-hover:text-bg" />
            </h3>
            <span className="font-pixel shrink-0 text-xs font-bold tabular-nums">{entry.year}</span>
          </div>
        </div>

        <div className="flex flex-1 flex-col gap-3 px-1 pb-4 pt-4">
          <Badges entry={entry} />
          {entry.role && <p className="text-sm font-medium text-accent">{entry.role}</p>}
          <p className="line-clamp-3 text-sm leading-relaxed text-fg-muted">{entry.tagline}</p>
          {entry.jam && (
            <p className="flex items-center gap-2 text-xs text-gold">
              <span aria-hidden="true">★</span>
              <span className="truncate">{entry.jam.name}</span>
            </p>
          )}
          <div className="flex-1" />
          <div className="flex flex-wrap gap-1.5">
            {entry.techStack.slice(0, 3).map((tech) => (
              <Tag key={tech} label={tech} />
            ))}
            {entry.techStack.length > 3 && <Tag label={`+${entry.techStack.length - 3}`} />}
          </div>
        </div>

        {/* Edge connector */}
        <div aria-hidden="true" className="mx-auto h-2.5 w-[72%] rounded-t-sm bg-black/40 px-1 pt-1">
          <div className="cartridge-pins h-full w-full" />
        </div>
      </div>
    </article>
  );
}

/**
 * An entry's card takes the shape of the track it is shown under: a
 * cartridge for games, a browser window for web. An entry in both
 * tracks follows whichever one is active.
 */
export default function EntryCard({ entry }: EntryCardProps) {
  const { track } = useTrack();
  return resolveEntryTrack(entry, track) === "game" ? (
    <CartridgeCard entry={entry} />
  ) : (
    <BrowserCard entry={entry} />
  );
}
