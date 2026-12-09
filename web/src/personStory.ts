import { sourceParts } from './sourceReferences';

type StorySection = { text: string; citations: string[] };

const normalize = (text: string) => text.normalize('NFC').trim().replace(/\s+/g, ' ').toLowerCase();

/** Project one Overview narrative, keeping separate qualifications and every distinct citation. */
export function personStory(story: string, note: string, storySources: string[], dateSources: string[], knownIds: ReadonlySet<string>) {
  const section = (text: string, sources: string[]): StorySection => {
    const inline = new Set(sourceParts(text, knownIds).flatMap(part => part.id ? [part.id] : []));
    return { text, citations: [...new Set(sources)].filter(id => !inline.has(id)) };
  };
  const same = !!normalize(story) && normalize(story) === normalize(note);
  return {
    story: section(story, same ? [...storySources, ...dateSources] : storySources),
    dates: !same && note.trim() ? section(note, dateSources) : undefined,
  };
}
