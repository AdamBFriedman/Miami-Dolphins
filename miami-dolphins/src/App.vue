<script setup>
import { computed, onMounted, ref, watch } from 'vue';
import PlayerCard from './components/PlayerCard.vue';
import initialRosters from './data/rosters.json';
import initialPhotos from './data/photos.json';
import logo from './assets/logo.png';
import offense from './miamiDolphinsOffense.js';
import defense from './miamiDolphinsDefense.js';

const LIVE_DATA_URL = 'https://raw.githubusercontent.com/AdamBFriedman/Miami-Dolphins/roster-data/miami-dolphins/src/data/rosters.json';
const LIVE_PHOTOS_URL = 'https://raw.githubusercontent.com/AdamBFriedman/Miami-Dolphins/roster-data/miami-dolphins/src/data/photos.json';
const images = import.meta.glob('./assets/*.png', { eager: true, query: '?url', import: 'default' });
const originalPhotos = Object.fromEntries([...offense, ...defense].map((player) => [
  `${player.firstName} ${player.lastName}`.toLowerCase(),
  images[`./${player.src}`],
]));

const rosters = ref(initialRosters);
const photos = ref(initialPhotos);
const years = computed(() => Object.keys(rosters.value.seasons).sort((a, b) => Number(b) - Number(a)));
const selectedYear = ref(years.value[0]);
const team = ref('all');
const updateMessage = ref('Checking for roster updates…');
const photoUpdateMessage = ref('Checking for photo updates…');
const season = computed(() => rosters.value.seasons[selectedYear.value]);
const players = computed(() => {
  if (team.value === 'all') return season.value.players;
  const rank = Number(team.value);
  return season.value.players.filter((player) => season.value.depth?.ranks[player.id] === rank);
});

watch(selectedYear, () => {
  if (!season.value.depth) team.value = 'all';
});

function isValidRosters(data) {
  return data && typeof data.generatedAt === 'string' && !Number.isNaN(Date.parse(data.generatedAt)) &&
    data.seasons && Object.entries(data.seasons).length > 0 &&
    Object.entries(data.seasons).every(([year, roster]) =>
      /^\d{4}$/.test(year) && Array.isArray(roster.players) && roster.players.length > 0 &&
      roster.players.every((player) => typeof player.id === 'string' && typeof player.name === 'string') &&
      (roster.depth === null || (typeof roster.depth?.snapshot === 'string' &&
        roster.depth.ranks && typeof roster.depth.ranks === 'object'))
    );
}

function validUrl(value, hosts) {
  try {
    const url = new URL(value);
    return url.protocol === 'https:' && hosts.includes(url.hostname);
  } catch {
    return false;
  }
}

function isValidPhotos(data) {
  return data && typeof data.generatedAt === 'string' && !Number.isNaN(Date.parse(data.generatedAt)) &&
    data.photos && typeof data.photos === 'object' && !Array.isArray(data.photos) &&
    Object.values(data.photos).every((photo) => photo &&
      validUrl(photo.url, ['upload.wikimedia.org', 'thumb.wikimedia.org']) &&
      validUrl(photo.source, ['commons.wikimedia.org']) &&
      typeof photo.author === 'string' && photo.author.length > 0 &&
      typeof photo.license === 'string' && photo.license.length > 0 &&
      (photo.licenseUrl === null || validUrl(photo.licenseUrl, ['creativecommons.org'])) &&
      typeof photo.resized === 'boolean');
}

onMounted(async () => {
  try {
    const response = await fetch(LIVE_DATA_URL, { cache: 'no-store' });
    if (!response.ok) throw new Error(`Roster update returned HTTP ${response.status}`);
    const data = await response.json();
    if (!isValidRosters(data)) throw new Error('Roster update has an invalid format');
    if (Date.parse(data.generatedAt) < Date.parse(initialRosters.generatedAt)) {
      updateMessage.value = 'Showing the newer included roster snapshot.';
      return;
    }
    const wasLatest = selectedYear.value === years.value[0];
    rosters.value = data;
    if (wasLatest || !data.seasons[selectedYear.value]) selectedYear.value = years.value[0];
    updateMessage.value = 'Roster updates are available automatically.';
  } catch (error) {
    console.warn('Unable to load the latest roster data:', error);
    updateMessage.value = 'Live updates are unavailable; showing the included roster snapshot.';
  }
});

onMounted(async () => {
  try {
    const response = await fetch(LIVE_PHOTOS_URL, { cache: 'no-store' });
    if (!response.ok) throw new Error(`Photo update returned HTTP ${response.status}`);
    const data = await response.json();
    if (!isValidPhotos(data)) throw new Error('Photo update has an invalid format');
    if (Date.parse(data.generatedAt) < Date.parse(initialPhotos.generatedAt)) {
      photoUpdateMessage.value = 'Showing the newer included photo index.';
      return;
    }
    photos.value = data;
    photoUpdateMessage.value = 'Photo updates are available automatically.';
  } catch (error) {
    console.warn('Unable to load the latest photo data:', error);
    photoUpdateMessage.value = 'Live photo updates are unavailable; showing the included photo index.';
  }
});
</script>

<template>
  <div class="site">
    <header class="site-header">
      <div class="header-inner">
        <img :src="logo" alt="Miami Dolphins logo" class="logo">
        <div>
          <p class="eyebrow">Miami Dolphins</p>
          <p class="header-title">Roster archive</p>
        </div>
      </div>
    </header>

    <main class="content">
      <section class="intro" aria-labelledby="page-title">
        <div>
          <p class="kicker">From 1966 to today</p>
          <h1 id="page-title">Explore the roster</h1>
          <p class="intro-copy">
            Browse players listed for a season. Players may have joined or left at different times during the year.
          </p>
          <p class="update-message" role="status">{{ updateMessage }}</p>
          <p class="update-message" role="status">{{ photoUpdateMessage }}</p>
        </div>
        <div class="filters">
          <div class="field">
            <label for="year">Season</label>
            <select id="year" v-model="selectedYear">
              <option v-for="year in years" :key="year" :value="year">{{ year }}</option>
            </select>
          </div>
          <div class="field">
            <label for="team">Team</label>
            <select id="team" v-model="team">
              <option value="all">Full Squad</option>
              <option v-if="season.depth" value="1">First Team</option>
              <option v-if="season.depth" value="2">Second Team</option>
            </select>
          </div>
        </div>
      </section>

      <section class="roster-section" aria-labelledby="roster-heading">
        <div class="roster-heading">
          <div>
            <p class="kicker">{{ selectedYear }} season</p>
            <h2 id="roster-heading">{{ team === 'all' ? 'Full Squad' : team === '1' ? 'First Team' : 'Second Team' }}</h2>
          </div>
          <p aria-live="polite">{{ players.length }} players</p>
        </div>
        <p v-if="season.depth" class="roster-note">
          First and second teams use a regular-season depth chart: {{ season.depth.snapshot }}.
          <span v-if="season.depth.incomplete">This chart may be incomplete.</span>
        </p>
        <p v-else class="roster-note">Depth charts are not available for this season.</p>
        <p v-if="players.length === 0" class="empty-state">No players are listed for this team.</p>
        <div v-else class="player-grid">
          <PlayerCard
            v-for="player in players"
            :key="player.id"
            :player="player"
            :photo="(selectedYear === '2021' && originalPhotos[player.name.toLowerCase()]) || photos.photos[player.id]"
          />
        </div>
      </section>
    </main>
    <footer class="footer">
      <p>
        Roster and depth chart data: <a href="https://github.com/nflverse/nflverse-data">nflverse</a>;
        schedule data: <a href="https://github.com/nflverse/nfldata">Lee Sharpe / nflverse</a>.
        Data adapted under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.
        Player photos include original 2021 photos and credited images from Wikimedia Commons.
        Players without an available image are shown with initials.
      </p>
    </footer>
  </div>
</template>

<style>
*, *::before, *::after { box-sizing: border-box; }
body { margin: 0; color: #12363e; background: #f3f8f8; font-family: system-ui, -apple-system, sans-serif; }
button, select { font: inherit; }
.site-header { background: #006f78; border-bottom: 5px solid #fc4c02; color: #fff; }
.header-inner { max-width: 1280px; margin: auto; padding: 0.65rem 1.5rem; display: flex; align-items: center; gap: 1rem; }
.logo { width: 90px; height: 62px; object-fit: contain; }
.eyebrow, .header-title { margin: 0; }
.eyebrow { font-size: 0.75rem; font-weight: 800; letter-spacing: 0.12em; text-transform: uppercase; }
.header-title { font-size: 1.3rem; font-weight: 700; }
.content { max-width: 1280px; margin: auto; padding: 2.5rem 1.5rem 4rem; }
.intro { display: flex; justify-content: space-between; align-items: end; gap: 2rem; padding-bottom: 2.5rem; border-bottom: 1px solid #cddfe0; }
.kicker { margin: 0 0 0.4rem; color: #a93608; font-size: 0.75rem; font-weight: 800; letter-spacing: 0.1em; text-transform: uppercase; }
h1, h2 { margin: 0; line-height: 1.15; }
h1 { color: #004e57; font-size: clamp(2.2rem, 5vw, 3.8rem); letter-spacing: -0.035em; }
h2 { color: #004e57; font-size: clamp(1.6rem, 3vw, 2rem); }
.intro-copy { max-width: 48ch; line-height: 1.6; margin-bottom: 0; }
.update-message { margin: 0.6rem 0 0; color: #3d5d60; font-size: 0.85rem; line-height: 1.4; }
.filters { display: flex; flex-wrap: wrap; gap: 0.8rem; }
.field { display: grid; gap: 0.4rem; min-width: 160px; }
.field label { font-size: 0.85rem; font-weight: 700; }
select { width: 100%; min-width: 0; min-height: 48px; padding: 0.6rem 2rem 0.6rem 0.75rem; border: 1px solid #7da5a8; border-radius: 0.5rem; color: #12363e; background: #fff; }
select:focus-visible, button:focus-visible, a:focus-visible { outline: 3px solid #fc4c02; outline-offset: 3px; }
.roster-section { padding-top: 2rem; }
.roster-heading { display: flex; flex-wrap: wrap; align-items: end; justify-content: space-between; gap: 0.5rem; }
.roster-heading > p { margin: 0; font-weight: 700; }
.roster-note { margin: 0.8rem 0 1.5rem; line-height: 1.5; color: #3d5d60; }
.player-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 220px), 1fr)); gap: 1rem; }
.empty-state { padding: 2rem; background: white; border-radius: 0.75rem; }
.footer { padding: 1.5rem; background: #004e57; color: #e8f4f4; font-size: 0.9rem; line-height: 1.5; }
.footer p { max-width: 1232px; margin: 0.4rem auto; }
.footer a { color: #fff; }
@media (max-width: 600px) {
  .header-inner { padding-inline: 1rem; }
  .logo { width: 70px; }
  .content { padding: 1.75rem 1rem 3rem; }
  .intro { align-items: stretch; flex-direction: column; gap: 1.5rem; }
  .field { flex: 1; min-width: 125px; }
  .player-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.7rem; }
}
@media (max-width: 340px) {
  .player-grid { grid-template-columns: 1fr; }
}
</style>
