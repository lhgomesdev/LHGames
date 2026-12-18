<template>
  <span class="brand" aria-label="LHGames"><b aria-hidden="true">LH</b><i aria-hidden="true">Games</i></span>
</template>

<style scoped>
.brand {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 1.1875rem;
  line-height: 1;
}

b {
  padding: 5px 6px 4px;
  border-radius: 3px;
  background: var(--accent);
  color: var(--accent-ink);
  font-weight: 900;
  font-stretch: 125%;
  letter-spacing: -0.03em;
}

i {
  font-style: normal;
  font-weight: 800;
  font-stretch: 70%;
  letter-spacing: 0.01em;
  text-transform: uppercase;
}
</style>
