import { useState } from "react";
import type { MediaAsset, ShowcaseItem } from "@/data/types";
import Lightbox from "./Lightbox";

/**
 * The entry's headline media, shown above the overview in an accent-framed
 * panel. Videos autoplay muted and looped (GIF-style, with controls); images
 * open full size in the lightbox.
 */
export default function Showcase({ items }: { items: ShowcaseItem[] }) {
  const [lightbox, setLightbox] = useState<MediaAsset | null>(null);
  if (items.length === 0) return null;

  return (
    <section
      aria-label="Showcase"
      className="flex flex-col gap-6 rounded-xl border border-accent/40 bg-surface p-3 shadow-[0_0_0_1px_color-mix(in_oklab,var(--color-accent)_12%,transparent),0_12px_40px_-12px_color-mix(in_oklab,var(--color-accent)_35%,transparent)] sm:p-4"
    >
      {items.map((item, i) => (
        <figure key={i} className="flex flex-col gap-3">
          <div className="overflow-hidden rounded-lg border border-line bg-elevated">
            {item.type === "video" ? (
              <video
                src={item.src}
                poster={item.poster ?? undefined}
                autoPlay
                muted
                loop
                playsInline
                controls
                preload="metadata"
                aria-label={item.alt}
                className="aspect-video w-full bg-elevated"
              >
                {item.alt}
              </video>
            ) : (
              <button
                type="button"
                onClick={() => setLightbox(item)}
                aria-label={`View full size: ${item.alt}`}
                className="group block w-full cursor-zoom-in"
              >
                <img
                  src={item.src}
                  alt={item.alt}
                  className="w-full transition-transform duration-300 group-hover:scale-[1.01]"
                />
              </button>
            )}
          </div>
          <figcaption className="flex flex-col gap-1 px-1 pb-1">
            <span className="text-xs font-semibold uppercase tracking-[0.12em] text-accent">
              {item.label}
            </span>
            <span className="max-w-[68ch] text-sm leading-relaxed text-fg-muted">
              {item.caption}
            </span>
          </figcaption>
        </figure>
      ))}

      {lightbox && (
        <Lightbox
          src={lightbox.src}
          alt={lightbox.alt}
          onClose={() => setLightbox(null)}
        />
      )}
    </section>
  );
}
