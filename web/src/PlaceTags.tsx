import { groupPlaceTags } from './placeTags';
import './place-tags.css';

export function PlaceTags({ places }: { places: readonly string[] }) {
  const groups = groupPlaceTags(places);
  if (!groups.length) return null;
  return <section className="profile-places" aria-label="Places in the records">
    <h3>Places in the records</h3>
    {groups.map(({ state, labels }) => <div key={state ?? ''} role="group" aria-label={state ?? 'Other recorded places'}>
      {state && <h4>{state}</h4>}
      <ul className="profile-place-tags">{labels.map(label => <li key={label}><code>{label}</code></li>)}</ul>
    </div>)}
  </section>;
}
