export default function SourceFilter({ sources, cities, categories, selectedCities, selectedSources,
  onToggleCity, onToggle, onSetMany }) {
  const visibleSources = sources.filter((source) => selectedCities.has(source.city));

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
        <p className="group-heading">SOURCES</p>
        {categories.map((category) => {
          const members = visibleSources.filter((source) => source.categories.includes(category.id));
          const selected = members.filter((source) => selectedSources.has(source.venue)).length;
          const allSelected = members.length > 0 && selected === members.length;
          return (
            <details key={category.id} className="source-group">
              <summary>
                <span>{category.label}</span>
                <span className="group-count">{selected}/{members.length}</span>
              </summary>
              {members.length === 0 ? <p className="empty-state">No sources in the selected cities.</p> : (
                <fieldset className="source-filter">
                  <legend className="sr-only">{category.label} sources</legend>
                  <button type="button" className="select-all"
                    onClick={() => onSetMany(members.map((source) => source.venue), !allSelected)}>
                    {allSelected ? 'Select none' : 'Select all'}
                  </button>
                  {members.map(({ label, venue }) => (
                    <label key={venue}>
                      <input type="checkbox" checked={selectedSources.has(venue)}
                        onChange={() => onToggle(venue)} />
                      <span>{label}</span>
                    </label>
                  ))}
                </fieldset>
              )}
            </details>
          );
        })}
      </div>
    </aside>
  );
}
