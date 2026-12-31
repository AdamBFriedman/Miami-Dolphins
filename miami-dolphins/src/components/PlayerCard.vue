<script setup>
import { computed } from 'vue';

const props = defineProps({
  player: { type: Object, required: true },
  photo: { type: String, default: undefined },
});
const initials = computed(() => props.player.name.split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase());
function showDetails() {
  window.alert('Coming soon!');
}
</script>

<template>
  <button class="player-card" type="button" @click="showDetails">
    <span class="portrait" aria-hidden="true">
      <img v-if="photo" :src="photo" alt="" loading="lazy">
      <span v-else class="initials">{{ initials }}</span>
    </span>
    <span class="player-info">
      <span class="player-name">{{ player.name }}</span>
      <span class="player-details">{{ player.position || 'Position unavailable' }} <span aria-hidden="true">·</span> {{ player.number ? `#${player.number}` : 'Number unavailable' }}</span>
    </span>
  </button>
</template>

<style scoped>
.player-card { display: flex; flex-direction: column; width: 100%; padding: 0; overflow: hidden; border: 1px solid #cbdedf; border-radius: 0.75rem; color: #12363e; background: #fff; text-align: left; cursor: pointer; box-shadow: 0 3px 12px rgb(0 78 87 / 7%); }
.portrait { display: grid; place-items: center; width: 100%; aspect-ratio: 1.35; overflow: hidden; background: #dceeee; }
.portrait img { width: 100%; height: 100%; object-fit: contain; object-position: center bottom; }
.initials { display: grid; place-items: center; width: 4.5rem; height: 4.5rem; border-radius: 50%; color: #006f78; background: #fff; font-size: 1.5rem; font-weight: 800; }
.player-info { display: grid; gap: 0.3rem; padding: 0.85rem 1rem 1rem; }
.player-name { font-weight: 800; overflow-wrap: anywhere; }
.player-details { color: #426367; font-size: 0.875rem; }
.player-card:hover { border-color: #008e97; box-shadow: 0 5px 16px rgb(0 78 87 / 15%); }
@media (max-width: 600px) { .player-info { padding: 0.7rem; } .player-name { font-size: 0.95rem; } }
</style>
