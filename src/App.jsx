import { useState } from 'react';
import Calendar from './components/Calendar.jsx';
import EventList from './components/EventList.jsx';
import SourceFilter from './components/SourceFilter.jsx';
import { categories, cities, sources } from './data/sources.js';
import events from './data/events.json';
import { dateKey } from './dates.js';

const venueCity = new Map(sources.map((source) => [source.venue, source.city]));

function toggled(set, value) {
  const next = new Set(set);
  if (next.has(value)) next.delete(value);
  else next.add(value);
  return next;
}

export default function App() {
  const [today, setToday] = useState(() => new Date());
  const [month, setMonth] = useState(() => new Date(today.getFullYear(), today.getMonth(), 1));
  const [selectedDate, setSelectedDate] = useState(() => dateKey(today));
  const [selectedCities, setSelectedCities] = useState(() => new Set(cities));
  const [selectedSources, setSelectedSources] = useState(() => new Set(sources.map((source) => source.venue)));

  function toggleSource(venue) {
    setSelectedSources((previous) => toggled(previous, venue));
  }

  function toggleCity(city) {
    setSelectedCities((previous) => toggled(previous, city));
  }

  function setSources(venues, selectedVenues) {
    const selection = new Set(selectedVenues);
    setSelectedSources((previous) => {
      const next = new Set(previous);
      for (const venue of venues) {
        if (selection.has(venue)) next.add(venue);
        else next.delete(venue);
      }
      return next;
    });
  }

  function goToToday() {
    const now = new Date();
    setToday(now);
    setMonth(new Date(now.getFullYear(), now.getMonth(), 1));
    setSelectedDate(dateKey(now));
  }

  function changeMonth(offset) {
    const next = new Date(month.getFullYear(), month.getMonth() + offset, 1);
    setMonth(next);
    setSelectedDate(next.getFullYear() === today.getFullYear() && next.getMonth() === today.getMonth()
      ? dateKey(today) : null);
  }

  const visibleEvents = events.filter((event) =>
    selectedSources.has(event.venue) && selectedCities.has(venueCity.get(event.venue)));
  const eventDates = new Set(visibleEvents.map((event) => event.date));
  const selectedEvents = visibleEvents
    .filter((event) => event.date === selectedDate)
    .sort((a, b) => (a.startTime ?? '99:99').localeCompare(b.startTime ?? '99:99'));

  return (
    <main>
      <SourceFilter sources={sources} cities={cities} categories={categories}
        selectedCities={selectedCities} selectedSources={selectedSources}
        onToggleCity={toggleCity} onToggle={toggleSource} onSetMany={setSources} />
      <div className="calendar-content">
        <Calendar month={month} today={dateKey(today)} selectedDate={selectedDate}
          eventDates={eventDates} onSelectDate={setSelectedDate} onChangeMonth={changeMonth} />
        <div className="calendar-footer">
          <p className="example-note">Check the original listing for event details and availability.</p>
          <button type="button" className="today-button" onClick={goToToday}>Today</button>
        </div>
        {selectedDate ? <EventList date={selectedDate} events={selectedEvents} />
          : <p className="empty-state">Select a date to see events.</p>}
      </div>
    </main>
  );
}
