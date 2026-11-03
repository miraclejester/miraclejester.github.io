import type { ReactNode } from "react";
import { hero, sortedEntries, tracks, type TrackId } from "@/data/types";
import { useTrack } from "@/context/TrackContext";

/**
 * Segmented control in the home hero letting a visitor choose which
 * body of work to look at. Selecting one filters every experience and
 * projects listing on the site and recolors the accent; the header
 * toggle mirrors the same state.
 */

const icons: Record<TrackId, ReactNode> = {
  web: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18M12 3c2.5 2.6 3.75 5.6 3.75 9S14.5 18.4 12 21c-2.5-2.6-3.75-5.6-3.75-9S9.5 5.6 12 3Z" />
    </svg>
  ),
  game: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
      <path d="M7.5 7h9a5 5 0 0 1 4.9 4l.9 5.2A2.6 2.6 0 0 1 19.7 19c-.9 0-1.7-.5-2.2-1.2L16.2 16H7.8l-1.3 1.8C6 18.5 5.2 19 4.3 19a2.6 2.6 0 0 1-2.6-2.8l.9-5.2A5 5 0 0 1 7.5 7Z" />
      <path d="M7.2 11v2.4M6 12.2h2.4" strokeLinecap="round" />
      <circle cx="15.6" cy="11.4" r=".9" fill="currentColor" stroke="none" />
      <circle cx="17.6" cy="13.2" r=".9" fill="currentColor" stroke="none" />
    </svg>
  ),
};

/** Static counts — the data set is fixed at build time. */
const projectCounts = Object.fromEntries(
  tracks.map((t) => [t.id, sortedEntries("project", t.id).length])
) as Record<TrackId, number>;

export default function TrackPicker() {
  const { track, setTrack } = useTrack();

  return (
    <div className="flex flex-col gap-2">
      <p id="track-picker-label" className="sr-only">
        {hero.trackPicker.heading}
      </p>
      <div
        role="group"
        aria-labelledby="track-picker-label"
        className="inline-flex w-full rounded-xl border border-line bg-bg/60 p-1 sm:w-auto"
      >
        {tracks.map((t) => {
          const active = t.id === track;
          return (
            <button
              key={t.id}
              type="button"
              aria-pressed={active}
              onClick={() => setTrack(t.id)}
              className={`flex flex-1 items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition duration-200 sm:flex-none ${
                active
                  ? "bg-accent/15 text-accent shadow-[inset_0_0_0_1px_color-mix(in_oklab,var(--color-accent)_45%,transparent)]"
                  : "text-fg-muted hover:bg-elevated hover:text-fg"
              }`}
            >
              <span className="h-4 w-4 shrink-0">{icons[t.id]}</span>
              {t.label}
              <span
                className={`text-xs tabular-nums ${active ? "text-accent/80" : "text-fg-faint"}`}
              >
                {projectCounts[t.id]}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
