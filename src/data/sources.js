// Labels match the README; values match the venues in events.json.
// Selection presets can include the same source in several categories.
export const cities = ['Delft', 'Rotterdam', 'Den Haag'];

export const categories = [
  { id: 'music', label: 'Music' },
  { id: 'arts', label: 'Arts & Culture' },
  { id: 'learning', label: 'Workshops & Learning' },
];

export const sources = [
  { label: 'Jazz Cafe Bebop', venue: 'Jazz Cafe Bebop', city: 'Delft', categories: ['music'] },
  { label: 'STECK', venue: 'STECK', city: 'Delft', categories: ['music'] },
  { label: 'OJV De Koornbeurs', venue: 'OJV De Koornbeurs', city: 'Delft', categories: ['music', 'arts'] },
  { label: 'HAL015', venue: 'HAL015', city: 'Delft', categories: ['music', 'arts'] },
  { label: 'Cultuurlab', venue: 'Cultuurlab', city: 'Delft', categories: ['arts', 'music'] },
  { label: 'Filmhuis Lumen', venue: 'Filmhuis Lumen', city: 'Delft', categories: ['arts'] },
  { label: 'Delfts Brouwhuis', venue: 'Delfts Brouwhuis', city: 'Delft', categories: ['arts'] },
  { label: 'TU Delft', venue: 'TU Delft / Studium Generale', city: 'Delft', categories: ['learning'] },
  { label: 'OPEN Delft', venue: 'OPEN Delft', city: 'Delft', categories: ['learning'] },
  { label: 'Wolbodo', venue: 'Wolbodo', city: 'Delft', categories: ['music', 'arts'] },
  { label: 'Gemeente Delft', venue: 'Gemeente Delft', city: 'Delft', categories: ['arts'] },
  { label: 'De Kurk', venue: 'De Kurk', city: 'Delft', categories: ['music', 'arts'] },
  { label: 'TU Delft Hortus Botanicus', venue: 'TU Delft Hortus Botanicus', city: 'Delft', categories: ['arts', 'learning'] },
  { label: 'Worm', venue: 'Worm', city: 'Rotterdam', categories: ['music', 'arts'] },
  { label: 'Maassilo', venue: 'Maassilo', city: 'Rotterdam', categories: ['music'] },
  { label: 'Now&Wow', venue: 'Now&Wow', city: 'Rotterdam', categories: ['music'] },
  { label: 'Jazz Cafe Dizzy', venue: 'Jazz Cafe Dizzy', city: 'Rotterdam', categories: ['music'] },
  { label: 'Mono', venue: 'Mono', city: 'Rotterdam', categories: ['music', 'arts'] },
  { label: 'Toffler', venue: 'Toffler', city: 'Rotterdam', categories: ['music'] },
  { label: 'PIP', venue: 'PIP', city: 'Den Haag', categories: ['music', 'arts'] },
  { label: 'PAARD', venue: 'PAARD', city: 'Den Haag', categories: ['music', 'arts'] },
  { label: 'Flora Filmtheater & Café Restaurant', venue: 'Flora Filmtheater & Café Restaurant', city: 'Den Haag', categories: ['arts'] },
  { label: 'Korzo', venue: 'Korzo', city: 'Den Haag', categories: ['arts', 'music', 'learning'] },
];
