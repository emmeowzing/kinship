/** A screen-space label rectangle, independent of Plotly or browser state. */
export type Label = { id: string; lines: string[]; x: number; y: number; width: number; height: number };
type Rectangle = Pick<Label, 'x' | 'y' | 'width' | 'height'>;
type Candidate = { id: string; name: string; x: number; y: number };

/** Wrap at word boundaries; long tokens stay whole for honest measurement and clipping. */
export function labelLines(name: string): string[] {
  const lines: string[] = [];
  for (const word of name.split(/\s+/)) {
    const last = lines.at(-1);
    if (!last || last.length + word.length > 21) lines.push(word);
    else lines[lines.length - 1] += ` ${word}`;
  }
  return lines;
}

/** Select nonoverlapping, contained labels with the selected person taking priority. */
export function readableLabels(candidates: Candidate[], selected: string, width: number, height: number,
  measure: (text: string) => number, reserved: Rectangle[] = []): Label[] {
  const placed: Label[] = [];
  const ordered = [...candidates].sort((a, b) => Number(b.id === selected) - Number(a.id === selected) || a.id.localeCompare(b.id));
  for (const candidate of ordered) {
    const lines = labelLines(candidate.name);
    const measured = Math.max(...lines.map(measure)) + 12;
    const label = { id: candidate.id, lines, x: candidate.x - measured / 2, y: candidate.y + 12,
      width: measured, height: lines.length * 17 + 6 };
    if (label.x < 0 || label.y < 0 || label.x + label.width > width || label.y + label.height > height) continue;
    if ([...placed, ...reserved].some(other => label.x < other.x + other.width && label.x + label.width > other.x
      && label.y < other.y + other.height && label.y + label.height > other.y)) continue;
    placed.push(label);
  }
  return placed;
}
