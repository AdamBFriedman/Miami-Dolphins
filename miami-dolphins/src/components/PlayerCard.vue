<script setup>
import { computed, ref, watch } from 'vue';

const props = defineProps({
  player: { type: Object, required: true },
  photo: { type: [String, Object], default: undefined },
});
const initials = computed(() => props.player.name.split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase());
const imageFailed = ref(false);
const photoUrl = computed(() => typeof props.photo === 'string' ? props.photo : props.photo?.url);
watch(() => props.photo, () => { imageFailed.value = false; });
function showDetails() {
  window.alert('Coming soon!');
}
</script>

<template>
  <article class="player-card">
    <button class="card-button" type="button" @click="showDetails">
      <span class="portrait" aria-hidden="true">
        <img v-if="photoUrl && !imageFailed" :src="photoUrl" alt="" loading="lazy" @error="imageFailed = true">
        <span v-else class="initials">{{ initials }}</span>
      </span>
      <span class="player-info">
        <span class="player-name">{{ player.name }}</span>
        <span class="player-details">{{ player.position || 'Position unavailable' }} <span aria-hidden="true">·</span> {{ player.number ? `#${player.number}` : 'Number unavailable' }}</span>
      </span>
    </button>
    <p v-if="photoUrl && !imageFailed && typeof photo === 'object'" class="photo-credit">
      Photo: <a :href="photo.source" target="_blank" rel="noopener noreferrer">{{ photo.author }}</a>,
      <a v-if="photo.licenseUrl" :href="photo.licenseUrl" target="_blank" rel="noopener noreferrer">{{ photo.license }}</a><span v-else>{{ photo.license }}</span><span v-if="photo.resized">; resized</span>.
    </p>
  </article>
</template>

<style scoped>
.player-card { display: flex; flex-direction: column; min-width: 0; overflow: hidden; border: 1px solid #cbdedf; border-radius: 0.75rem; color: #12363e; background: #fff; box-shadow: 0 3px 12px rgb(0 78 87 / 7%); }
.card-button { display: flex; flex-direction: column; width: 100%; padding: 0; border: 0; color: inherit; background: transparent; text-align: left; cursor: pointer; }
.portrait { display: grid; place-items: center; width: 100%; aspect-ratio: 1.35; overflow: hidden; background: #dceeee; }
.portrait img { width: 100%; height: 100%; object-fit: contain; object-position: center bottom; }
.initials { display: grid; place-items: center; width: 4.5rem; height: 4.5rem; border-radius: 50%; color: #006f78; background: #fff; font-size: 1.5rem; font-weight: 800; }
.player-info { display: grid; gap: 0.3rem; padding: 0.85rem 1rem 1rem; }
.player-name { font-weight: 800; overflow-wrap: anywhere; }
.player-details { color: #426367; font-size: 0.875rem; }
.photo-credit { margin: auto 1rem 0.8rem; color: #426367; font-size: 0.72rem; line-height: 1.4; overflow-wrap: anywhere; }
.photo-credit a { color: #00636b; }
.player-card:hover { border-color: #008e97; box-shadow: 0 5px 16px rgb(0 78 87 / 15%); }
@media (max-width: 600px) { .player-info { padding: 0.7rem; } .player-name { font-size: 0.95rem; } }
</style>
