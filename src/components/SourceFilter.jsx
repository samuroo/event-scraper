import { useState } from 'react';

export default function SourceFilter({ sources, cities, categories, selectedCities, selectedSources,
  onToggleCity, onToggle, onSetMany }) {
  const [preset, setPreset] = useState('all');
  const [manuallyAdjusted, setManuallyAdjusted] = useState(false);
  const visibleSources = sources.filter((source) => selectedCities.has(source.city));
  const selected = visibleSources.filter((source) => selectedSources.has(source.venue)).length;

  function applyPreset(value) {
    setPreset(value);
    setManuallyAdjusted(false);
    onSetMany(visibleSources.map((source) => source.venue), visibleSources
      .filter((source) => value === 'all' || source.categories.includes(value))
      .map((source) => source.venue));
  }

  return (
    <aside className="source-sidebar">
      <fieldset className="source-filter city-filter">
        <legend>CITY</legend>
        {cities.map((city) => (
          <label key={city}>
            <input type="checkbox" checked={selectedCities.has(city)} onChange={() => onToggleCity(city)} />
            <span>{city}</span>
          </label>
        ))}
      </fieldset>

      <div className="source-groups">
        <div className="source-selection">
          <label htmlFor="source-preset">Select:</label>
          <select id="source-preset" value={preset} onChange={(event) => applyPreset(event.target.value)}
            disabled={visibleSources.length === 0} aria-describedby={manuallyAdjusted ? 'source-adjustment' : undefined}>
            <option value="none">None</option>
            <option value="all">All</option>
            {categories.map((category) => <option key={category.id} value={category.id}>{category.label}</option>)}
          </select>
        </div>
        {manuallyAdjusted && <p id="source-adjustment" className="source-adjustment" role="status">Manually adjusted</p>}
        <details className="source-group">
          <summary>
            <span>Sources</span>
            <span className="group-count">{selected}/{visibleSources.length}</span>
          </summary>
          {visibleSources.length === 0 ? <p className="empty-state">No sources in the selected cities.</p> : (
            <fieldset className="source-filter">
              <legend className="sr-only">Sources</legend>
              {visibleSources.map(({ label, venue }) => (
                <label key={venue}>
                  <input type="checkbox" checked={selectedSources.has(venue)} onChange={() => {
                    onToggle(venue);
                    setManuallyAdjusted(true);
                  }} />
                  <span>{label}</span>
                </label>
              ))}
            </fieldset>
          )}
        </details>
      </div>
    </aside>
  );
}
