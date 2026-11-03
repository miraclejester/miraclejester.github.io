import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { allEntries, hero, sortedEntries, type Entry } from "@/data/types";
import { useTrack, useTrackData } from "@/context/TrackContext";
import Container from "./Container";
import Button from "./Button";
import Tag from "./Tag";
import TrackPicker from "./TrackPicker";

const WALL_ROWS = 3;
const WALL_SPEEDS = ["95s", "120s", "105s"];

function usePrefersReducedMotion() {
  const [reduced, setReduced] = useState(false);
  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    setReduced(mq.matches);
    const onChange = (e: MediaQueryListEvent) => setReduced(e.matches);
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);
  return reduced;
}

const entryHref = (e: Entry) =>
  e.kind === "experience" ? `/experience/${e.id}` : `/projects/${e.id}`;

/** Looping clip if the entry has one, else a still. */
function EntryMedia({
  entry,
  still,
  autoplay,
  className,
}: {
  entry: Entry;
  still: string | undefined;
  autoplay: boolean;
  className: string;
}) {
  if (entry.media.preview) {
    return (
      <video
        src={entry.media.preview}
        poster={still}
        autoPlay={autoplay}
        muted
        loop
        playsInline
        preload={autoplay ? "auto" : "none"}
        aria-hidden="true"
        className={className}
      />
    );
  }
  return still ? <img src={still} alt="" className={className} /> : null;
}

/**
 * Every role and project's art, in slanted rows drifting sideways behind
 * the hero. Purely decorative: hidden from assistive tech, not focusable.
 */
function MediaWall({ autoplay }: { autoplay: boolean }) {
  const rows = useMemo(() => {
    const all = allEntries();
    return Array.from({ length: WALL_ROWS }, (_, r) => all.filter((_, i) => i % WALL_ROWS === r));
  }, []);

  return (
    <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
      <div className="absolute -inset-x-1/4 -top-24 flex -rotate-[7deg] flex-col gap-4 opacity-45">
        {rows.map((row, r) => (
          <div
            key={r}
            className="wall-row gap-4"
            data-reverse={r % 2 === 1 ? "" : undefined}
            style={{ ["--wall-speed" as string]: WALL_SPEEDS[r] }}
          >
            {[...row, ...row].map((entry, i) => (
              <div
                key={`${entry.id}-${i}`}
                className="relative h-[150px] w-[260px] shrink-0 overflow-hidden rounded-xl border border-white/5 bg-elevated sm:h-[190px] sm:w-[330px]"
              >
                <EntryMedia
                  entry={entry}
                  still={entry.media.thumb ?? entry.media.hero?.src}
                  autoplay={autoplay}
                  className="absolute inset-0 h-full w-full object-cover"
                />
              </div>
            ))}
          </div>
        ))}
      </div>
      {/* Keep the foreground legible: dark on the text side, softer over the cards. */}
      <div className="absolute inset-0 bg-gradient-to-r from-bg via-bg/80 to-bg/55" />
      <div className="absolute inset-x-0 bottom-0 h-40 bg-gradient-to-t from-bg to-transparent" />
      <div className="absolute inset-x-0 top-0 h-24 bg-gradient-to-b from-bg to-transparent" />
    </div>
  );
}

function HighlightCard({
  entry,
  large,
  autoplay,
}: {
  entry: Entry;
  large: boolean;
  autoplay: boolean;
}) {
  const still = large ? entry.media.hero?.src : entry.media.thumb ?? entry.media.hero?.src;
  return (
    <article
      className={`glow-hover group relative overflow-hidden rounded-2xl border border-line bg-elevated shadow-lift ${
        large ? "aspect-[16/9] sm:col-span-2 lg:aspect-auto" : "aspect-[16/10] lg:aspect-auto"
      }`}
    >
      <EntryMedia
        entry={entry}
        still={still}
        autoplay={autoplay}
        className="absolute inset-0 h-full w-full object-cover transition-transform duration-700 group-hover:scale-[1.04]"
      />
      <div aria-hidden="true" className="absolute inset-0 bg-gradient-to-t from-bg via-bg/55 to-transparent" />
      <div className={`relative flex h-full flex-col justify-end gap-2 ${large ? "p-5 sm:p-7" : "p-4 sm:p-5"}`}>
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full bg-accent px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-[0.12em] text-bg">
            {entry.kind === "experience" ? "Work" : "Project"}
          </span>
          {large && <Tag label={entry.statusLabel} variant="status" status={entry.status} />}
        </div>
        <h2 className={`text-fg ${large ? "text-[clamp(1.6rem,1.1rem+1.6vw,2.4rem)]" : "text-lg sm:text-xl"}`}>
          <Link to={entryHref(entry)} className="before:absolute before:inset-0 before:content-['']">
            {entry.title}
          </Link>
        </h2>
        <p className={`text-fg-muted ${large ? "text-sm sm:text-base" : "text-xs sm:text-sm"}`}>
          {entry.kind === "experience" ? entry.role : entry.genre}
          {large && entry.dateLabel ? <span className="text-fg-faint"> · {entry.dateLabel}</span> : null}
        </p>
        {large && (
          <p className="line-clamp-2 max-w-[60ch] text-sm leading-relaxed text-fg-muted max-sm:hidden">
            {entry.tagline}
          </p>
        )}
      </div>
    </article>
  );
}

/** The track's spotlight entries from data, else its first featured role and two projects. */
function useHighlights(): Entry[] {
  const { track } = useTrack();
  const trackData = useTrackData();
  return useMemo(() => {
    const byId = new Map(allEntries().map((e) => [e.id, e]));
    const picked = (trackData.highlights ?? [])
      .map((id) => byId.get(id))
      .filter((e): e is Entry => Boolean(e));
    if (picked.length > 0) return picked.slice(0, 3);
    const role = sortedEntries("experience", track).filter((e) => e.featured).slice(0, 1);
    const projects = sortedEntries("project", track).filter((e) => e.featured).slice(0, 3 - role.length);
    return [...role, ...projects];
  }, [track, trackData]);
}

/**
 * Home hero: a drifting wall of all the work behind the intro, with a
 * few roles and projects in the foreground given room to breathe.
 */
export default function HomeHero() {
  const trackData = useTrackData();
  const reducedMotion = usePrefersReducedMotion();
  const highlights = useHighlights();

  return (
    <section
      aria-label="Introduction and highlighted work"
      className="relative overflow-hidden pb-14 pt-8 lg:flex lg:min-h-[calc(100svh-4rem)] lg:items-center lg:py-10"
    >
      <MediaWall autoplay={!reducedMotion} />

      <Container className="relative w-full">
        <div className="grid gap-10 lg:grid-cols-12 lg:items-center lg:gap-12">
          {/* Intro: no panel, the wall shows through */}
          <div className="flex flex-col gap-6 lg:col-span-5">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-accent">{hero.eyebrow}</p>
            <h1 className="text-[clamp(2.2rem,1.4rem+2.6vw,3.6rem)] leading-[1.02] text-fg">
              <span className="text-gradient">{trackData.headline ?? hero.headline}</span>
            </h1>
            <p className="max-w-[46ch] text-lg leading-relaxed text-fg-muted">{trackData.blurb}</p>
            <div className="flex flex-wrap gap-3">
              {hero.ctas.map((cta) => (
                <Button key={cta.href} href={cta.href} variant={cta.variant}>
                  {cta.label}
                </Button>
              ))}
            </div>
            <TrackPicker />
          </div>

          {/* Spotlight */}
          {highlights.length > 0 && (
            <div className="grid gap-4 sm:grid-cols-2 lg:col-span-7 lg:h-[min(calc(100svh-9rem),600px)] lg:grid-rows-[1.35fr_1fr]">
              {highlights.map((entry, i) => (
                <HighlightCard
                  key={entry.id}
                  entry={entry}
                  large={i === 0 && highlights.length !== 2}
                  autoplay={!reducedMotion}
                />
              ))}
            </div>
          )}
        </div>
      </Container>
    </section>
  );
}
