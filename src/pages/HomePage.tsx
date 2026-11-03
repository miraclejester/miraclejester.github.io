import { useMemo } from "react";
import { Link } from "react-router-dom";
import { about, contact, sortedEntries } from "@/data/types";
import { useTrack, useTrackData } from "@/context/TrackContext";
import Section from "@/components/Section";
import EntryGrid from "@/components/EntryGrid";
import SectionHeader from "@/components/SectionHeader";
import SkillsPanel from "@/components/SkillsPanel";
import HomeHero from "@/components/HomeHero";
import Button from "@/components/Button";

function ViewAllLink({ to, children }: { to: string; children: string }) {
  return (
    <Link
      to={to}
      className="inline-flex items-center gap-1.5 text-sm font-medium text-accent transition-colors hover:text-accent-bright"
    >
      {children}
      <span aria-hidden="true">&rarr;</span>
    </Link>
  );
}

export default function HomePage() {
  const { track } = useTrack();
  const trackData = useTrackData();

  const featuredExperience = useMemo(
    () => sortedEntries("experience", track).filter((e) => e.featured),
    [track]
  );
  const featuredProjects = useMemo(
    () => sortedEntries("project", track).filter((e) => e.featured),
    [track]
  );

  return (
    <main id="main-content">
      {/* ============================ HERO ============================ */}
      <HomeHero />

      {/* ========================= EXPERIENCE ========================= */}
      <Section id="experience" labelledBy="experience-heading" tone="surface">
        <SectionHeader
          id="experience-heading"
          title={trackData.sections.experience.title}
          blurb={trackData.sections.experience.blurb}
          action={<ViewAllLink to="/experience">View all</ViewAllLink>}
        />
        <EntryGrid entries={featuredExperience} />
      </Section>

      {/* ========================== PROJECTS ========================== */}
      <Section id="projects" labelledBy="projects-heading">
        <SectionHeader
          id="projects-heading"
          title={trackData.sections.projects.title}
          blurb={trackData.sections.projects.blurb}
          action={<ViewAllLink to="/projects">View all</ViewAllLink>}
        />
        <EntryGrid entries={featuredProjects} />
      </Section>

      {/* =========================== ABOUT ============================ */}
      <Section id="about" labelledBy="about-heading" tone="surface">
        <SectionHeader id="about-heading" title={about.heading} />
        <div className="grid gap-12 lg:grid-cols-[minmax(0,1fr)_340px] lg:gap-16">
          <div className="flex flex-col gap-6">
            {about.bio.map((paragraph, i) => (
              <p
                key={i}
                className="max-w-[68ch] text-base leading-[1.8] text-fg-muted"
              >
                {paragraph}
              </p>
            ))}
          </div>
          <SkillsPanel skills={about.skills} />
        </div>
      </Section>

      {/* ========================== CONTACT =========================== */}
      <Section id="contact" labelledBy="contact-heading">
        <div className="mx-auto flex max-w-2xl flex-col items-center gap-6 rounded-2xl border border-line bg-surface px-6 py-14 text-center sm:px-12">
          <h2 id="contact-heading" className="text-fg">
            {contact.heading}
          </h2>
          <p className="max-w-[52ch] text-base leading-relaxed text-fg-muted">
            {contact.body}
          </p>
          <div className="mt-2 flex flex-wrap justify-center gap-3">
            {contact.links.map((link) => (
              <Button key={link.href} href={link.href} variant={link.variant}>
                {link.label}
              </Button>
            ))}
          </div>
        </div>
      </Section>
    </main>
  );
}
