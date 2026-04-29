<script setup lang="ts">
import AppHeader from './AppHeader.vue'
import CommandPalette from './CommandPalette.vue'
</script>

<template>
  <div class="min-h-screen bg-white text-zinc-900">
    <AppHeader />
    <CommandPalette />
    <main class="mx-auto max-w-[1600px] p-4">
      <RouterView />
    </main>
  </div>
</template>
