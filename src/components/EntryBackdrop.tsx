import type { Entry } from "@/data/types";

/**
 * Decorative backdrop for a detail page: the entry's hero art, blown up,
 * blurred and faint behind the top of the page, fading out before the
 * content. The small thumbnail is enough, since the blur hides the
 * resolution. Hidden from assistive tech.
 */
export default function EntryBackdrop({ entry }: { entry: Entry }) {
  const src = entry.media.thumb ?? entry.media.hero?.src;
  if (!src) return null;

  return (
    <div
      aria-hidden="true"
      className="pointer-events-none absolute inset-x-0 top-0 h-[760px] overflow-hidden"
    >
      <img
        src={src}
        alt=""
        className="absolute inset-0 h-full w-full scale-110 object-cover opacity-25 blur-2xl saturate-150"
      />
      {/* Fade into the page: faint at the top, solid by the time the body copy starts. */}
      <div className="absolute inset-0 bg-gradient-to-b from-bg/40 via-bg/75 to-bg" />
      <div className="absolute inset-0 bg-gradient-to-r from-bg/50 via-transparent to-bg/50" />
    </div>
  );
}
