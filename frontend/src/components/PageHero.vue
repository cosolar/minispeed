<template>
  <section class="page-hero">
    <div class="glow"></div>
    <div class="container inner">
      <span class="eyebrow"><i class="dot"></i>{{ eyebrow }}</span>
      <h1>{{ title }}</h1>
      <p>{{ subtitle }}</p>
    </div>
  </section>
</template>

<script setup>
defineProps({
  eyebrow: { type: String, default: '极简快传' },
  title: { type: String, required: true },
  subtitle: { type: String, default: '' }
})
</script>

<style scoped>
.page-hero {
  position: relative;
  overflow: hidden;
  padding: 58px 0 44px;
  background:
    radial-gradient(900px 320px at 18% -10%, rgba(67, 176, 172, 0.22), transparent 65%),
    radial-gradient(700px 300px at 88% 0%, rgba(116, 201, 197, 0.16), transparent 70%),
    var(--bg);
  border-bottom: 1px solid var(--line);
}

.glow {
  position: absolute;
  right: -80px;
  top: -120px;
  width: 420px;
  height: 420px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(45, 212, 191, 0.16), transparent 65%);
  pointer-events: none;
}

.inner {
  position: relative;
}

h1 {
  margin-top: 18px;
  font-size: clamp(30px, 4vw, 42px);
  letter-spacing: -0.5px;
  color: var(--ink-900);
}

p {
  margin-top: 12px;
  max-width: 680px;
  font-size: 15px;
  line-height: 1.8;
  color: var(--ink-500);
}
</style>
