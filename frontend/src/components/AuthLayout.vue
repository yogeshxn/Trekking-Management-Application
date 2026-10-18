<template>
  <main class="auth-page" :class="{ 'auth-page--admin': role === 'admin' }">
    <header class="auth-header">
      <RouterLink class="auth-brand" to="/" aria-label="Summit Trails home">
        <span class="auth-brand-mark" aria-hidden="true">
          <svg viewBox="0 0 36 36" fill="none">
            <path d="M4 28.5 14.7 10l5.1 8.5 3.1-5.2L32 28.5H4Z" />
            <path d="m11.5 28.5 7-12 7.1 12" />
          </svg>
        </span>
        <span>summit<span class="auth-brand-light">trails</span></span>
      </RouterLink>
      <RouterLink class="auth-home-link" to="/">
        <span aria-hidden="true">←</span> Back to home
      </RouterLink>
    </header>

    <section class="auth-content">
      <aside class="auth-story">
        <div class="auth-story-image"></div>
        <div class="auth-story-shade"></div>
        <div class="auth-story-content">
          <p class="auth-eyebrow"><span></span>{{ role === 'admin' ? 'TRAIL TEAM ACCESS' : 'YOUR OUTDOOR STORY' }}</p>
          <h1 v-if="role === 'admin'">Every trail<br />starts with a<br /><em>good plan.</em></h1>
          <h1 v-else>Find a little<br />more <em>room</em><br />to roam.</h1>
          <p class="auth-story-copy">
            {{ role === 'admin'
              ? 'Sign in to keep every trek, detail, and adventure moving in the right direction.'
              : 'Your next favorite place is out there. Let’s make getting there the easy part.' }}
          </p>
          <div class="auth-story-note">
            <span class="auth-note-mark" aria-hidden="true">↗</span>
            <span>{{ role === 'admin' ? 'Good trails are made by good teams.' : 'The best stories take the scenic route.' }}</span>
          </div>
        </div>
        <span class="auth-image-caption">SUMMIT TRAILS <span aria-hidden="true">·</span> MADE FOR THE LONG WAY ROUND</span>
      </aside>

      <section class="auth-panel" :aria-labelledby="'auth-heading-' + role">
        <div class="auth-panel-inner">
          <p class="auth-panel-eyebrow">{{ role === 'admin' ? 'ADMIN PORTAL' : 'TREKKER ACCOUNT' }}</p>
          <h2 :id="'auth-heading-' + role">
            {{ mode === 'register' ? 'Create your account' : role === 'admin' ? 'Welcome back' : 'Good to have you back' }}
          </h2>
          <p class="auth-panel-copy">
            {{ mode === 'register'
              ? 'A few details and you’ll be ready for the trail.'
              : role === 'admin'
                ? 'Sign in to manage the Summit Trails experience.'
                : 'Sign in to pick up where your next adventure begins.' }}
          </p>

          <p v-if="message" class="auth-notice" role="status">{{ message }}</p>
          <slot></slot>

          <div v-if="role !== 'admin'" class="auth-switch">
            <span>{{ mode === 'register' ? 'Already have an account?' : 'New to Summit Trails?' }}</span>
            <button type="button" @click="$emit('switch-screen')">
              {{ mode === 'register' ? 'Sign in' : 'Create an account' }}
            </button>
          </div>

          <RouterLink v-else class="auth-role-switch" to="/user">
            Not an admin? <span>Sign in as a trekker <span aria-hidden="true">↗</span></span>
          </RouterLink>

          <p class="auth-privacy">By continuing, you agree to use Summit Trails responsibly and respectfully.</p>
        </div>
      </section>
    </section>
  </main>
</template>

<script>
import { RouterLink } from 'vue-router'

export default {
  name: 'AuthLayout',
  components: { RouterLink },
  props: {
    role: {
      type: String,
      required: true,
      validator: (value) => ['trekker', 'admin'].includes(value),
    },
    mode: {
      type: String,
      default: 'login',
      validator: (value) => ['login', 'register'].includes(value),
    },
    message: {
      type: String,
      default: '',
    },
  },
  emits: ['switch-screen'],
}
</script>

<style scoped>
.auth-page {
  min-height: 100vh;
  padding: 0 7.2% 48px;
  background: #f5f5f0;
  color: #25352b;
  font-family: 'DM Sans', sans-serif;
}

.auth-header {
  height: 82px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.auth-brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  color: #203b2c;
  font-size: 18px;
  font-weight: 700;
  letter-spacing: -0.8px;
  text-decoration: none;
}

.auth-brand-mark {
  width: 35px;
  height: 35px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  background: #dce7d8;
}

.auth-brand-mark svg {
  width: 25px;
  stroke: #31523d;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-width: 1.7;
}

.auth-brand-light {
  color: #7d8a7f;
  font-weight: 500;
}

.auth-home-link {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  color: #657269;
  font-size: 11px;
  text-decoration: none;
}

.auth-home-link span {
  font-size: 16px;
}

.auth-content {
  max-width: 1110px;
  min-height: min(690px, calc(100vh - 130px));
  display: grid;
  grid-template-columns: 1.02fr 0.98fr;
  margin: 0 auto;
  overflow: hidden;
  border: 1px solid #e3e7df;
  background: #fff;
  box-shadow: 0 18px 55px rgb(33 50 38 / 7%);
}

.auth-story {
  min-height: 610px;
  position: relative;
  display: flex;
  align-items: flex-end;
  overflow: hidden;
  background: #344b3c;
  color: white;
}

.auth-story-image,
.auth-story-shade {
  position: absolute;
  inset: 0;
}

.auth-story-image {
  background-image: url('https://images.unsplash.com/photo-1470770841072-f978cf4d019e?auto=format&fit=crop&w=1400&q=85');
  background-position: center;
  background-size: cover;
  transform: scale(1.01);
}

.auth-story-shade {
  background: linear-gradient(0deg, rgb(13 29 22 / 88%) 0%, rgb(18 32 25 / 48%) 49%, rgb(18 32 25 / 13%) 100%);
}

.auth-story-content {
  position: relative;
  z-index: 1;
  padding: 48px 11% 68px;
}

.auth-eyebrow,
.auth-panel-eyebrow {
  display: flex;
  align-items: center;
  gap: 9px;
  margin: 0;
  color: rgb(255 255 255 / 75%);
  font-size: 9px;
  font-weight: 600;
  letter-spacing: 1.55px;
}

.auth-eyebrow > span {
  width: 22px;
  height: 1px;
  background: #bed0b4;
}

.auth-story h1 {
  margin: 20px 0 14px;
  font-size: clamp(43px, 5.1vw, 64px);
  font-weight: 500;
  letter-spacing: -3px;
  line-height: 1.02;
}

.auth-story h1 em {
  color: #c4d4b6;
  font-family: 'Playfair Display', Georgia, serif;
  font-weight: 500;
}

.auth-story-copy {
  max-width: 330px;
  margin: 0;
  color: rgb(255 255 255 / 79%);
  font-size: 12px;
  line-height: 1.85;
}

.auth-story-note {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 30px;
  color: rgb(255 255 255 / 88%);
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 12px;
  font-style: italic;
}

.auth-note-mark {
  width: 29px;
  height: 29px;
  display: grid;
  place-items: center;
  border: 1px solid rgb(255 255 255 / 50%);
  border-radius: 50%;
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  font-style: normal;
}

.auth-image-caption {
  position: absolute;
  z-index: 1;
  right: 22px;
  bottom: 22px;
  color: rgb(255 255 255 / 68%);
  font-size: 7px;
  letter-spacing: 1.15px;
}

.auth-image-caption span {
  margin: 0 5px;
  color: #c4d4b6;
}

.auth-panel {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 55px 11%;
}

.auth-panel-inner {
  width: 100%;
  max-width: 390px;
}

.auth-panel-eyebrow {
  color: #748374;
  font-size: 8px;
}

.auth-panel h2 {
  margin: 14px 0 8px;
  color: #26372c;
  font-family: 'Playfair Display', Georgia, serif;
  font-size: clamp(28px, 3vw, 36px);
  font-weight: 500;
  letter-spacing: -0.8px;
}

.auth-panel-copy {
  margin: 0 0 27px;
  color: #778078;
  font-size: 11px;
  line-height: 1.7;
}

.auth-form {
  display: grid;
  gap: 17px;
}

.auth-field {
  display: grid;
  gap: 7px;
}

.auth-field label {
  color: #3c4c40;
  font-size: 10px;
  font-weight: 600;
}

.auth-field input {
  width: 100%;
  height: 44px;
  padding: 0 13px;
  border: 1px solid #dfe5dc;
  border-radius: 2px;
  outline: none;
  background: #fcfcfa;
  color: #26372c;
  font: inherit;
  font-size: 11px;
  transition: border-color 160ms ease, box-shadow 160ms ease;
}

.auth-field input::placeholder {
  color: #a1a9a1;
}

.auth-field input:focus {
  border-color: #789477;
  box-shadow: 0 0 0 3px rgb(120 148 119 / 13%);
}

.auth-error {
  margin: -3px 0 0;
  color: #a33c33;
  font-size: 10px;
  line-height: 1.55;
}

.auth-submit {
  min-height: 46px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-top: 3px;
  padding: 0 15px;
  border: 1px solid #31513c;
  border-radius: 2px;
  background: #31513c;
  color: #fff;
  cursor: pointer;
  font: inherit;
  font-size: 11px;
  font-weight: 600;
  transition: background 160ms ease, transform 160ms ease;
}

.auth-submit:hover:not(:disabled) {
  transform: translateY(-1px);
  background: #233e2d;
}

.auth-submit:focus-visible,
.auth-switch button:focus-visible,
.auth-home-link:focus-visible,
.auth-role-switch:focus-visible {
  outline: 2px solid #789477;
  outline-offset: 3px;
}

.auth-submit:disabled {
  cursor: wait;
  opacity: 0.75;
}

.auth-page--admin :deep(.auth-submit) {
  border-color: #344b41;
  background: #344b41;
}

.auth-page--admin :deep(.auth-submit:hover:not(:disabled)) {
  background: #253a32;
}

.auth-notice {
  margin: -10px 0 20px;
  padding: 11px 13px;
  border: 1px solid #d4e3d0;
  background: #f2f7ef;
  color: #38583c;
  font-size: 11px;
  line-height: 1.55;
}

.auth-switch {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 5px;
  margin-top: 22px;
  color: #737d74;
  font-size: 10px;
}

.auth-switch button {
  padding: 0;
  border: 0;
  background: none;
  color: #355b3e;
  cursor: pointer;
  font: inherit;
  font-weight: 700;
}

.auth-switch button:hover,
.auth-role-switch span {
  text-decoration: underline;
  text-underline-offset: 3px;
}

.auth-role-switch {
  display: inline-block;
  margin-top: 22px;
  color: #737d74;
  font-size: 10px;
  text-decoration: none;
}

.auth-role-switch > span {
  margin-left: 4px;
  color: #355b3e;
  font-weight: 700;
}

.auth-privacy {
  margin: 30px 0 0;
  padding-top: 15px;
  border-top: 1px solid #edf0ea;
  color: #929a92;
  font-size: 9px;
  line-height: 1.7;
}

.auth-page--admin .auth-story-image {
  background-position: 54% center;
}

.auth-page--admin .auth-story-shade {
  background: linear-gradient(0deg, rgb(21 32 29 / 91%) 0%, rgb(25 41 35 / 52%) 49%, rgb(18 32 25 / 13%) 100%);
}

.auth-page--admin .auth-panel-eyebrow,
.auth-page--admin .auth-eyebrow > span {
  color: #687b70;
}

.auth-page--admin .auth-brand-mark {
  background: #dce4df;
}

@media (max-width: 760px) {
  .auth-page {
    padding: 0 5% 35px;
  }

  .auth-header {
    height: 70px;
  }

  .auth-content {
    grid-template-columns: 0.8fr 1.2fr;
    min-height: calc(100vh - 105px);
  }

  .auth-story {
    min-height: 570px;
  }

  .auth-story-content {
    padding: 35px 9% 55px;
  }

  .auth-story h1 {
    font-size: clamp(36px, 6vw, 49px);
  }

  .auth-panel {
    padding: 42px 8%;
  }
}

@media (max-width: 560px) {
  .auth-page {
    padding: 0 5% 25px;
  }

  .auth-header {
    height: 65px;
  }

  .auth-brand {
    gap: 7px;
    font-size: 16px;
  }

  .auth-brand-mark {
    width: 31px;
    height: 31px;
  }

  .auth-brand-mark svg {
    width: 22px;
  }

  .auth-home-link {
    font-size: 10px;
  }

  .auth-content {
    display: flex;
    min-height: auto;
    flex-direction: column;
  }

  .auth-story {
    min-height: 220px;
    align-items: flex-end;
  }

  .auth-story-image {
    background-position: center 48%;
  }

  .auth-story-content {
    width: 100%;
    padding: 27px 8% 34px;
  }

  .auth-story h1 {
    margin: 11px 0 7px;
    font-size: 38px;
    letter-spacing: -2px;
  }

  .auth-story-copy {
    max-width: 380px;
    font-size: 10px;
  }

  .auth-story-note {
    display: none;
  }

  .auth-image-caption {
    right: 12px;
    bottom: 10px;
    font-size: 6px;
  }

  .auth-panel {
    padding: 34px 8% 30px;
  }

  .auth-panel h2 {
    font-size: 30px;
  }

  .auth-panel-copy {
    margin-bottom: 22px;
  }

  .auth-privacy {
    margin-top: 22px;
  }
}

@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    scroll-behavior: auto !important;
    transition-duration: 0.01ms !important;
  }
}
</style>
