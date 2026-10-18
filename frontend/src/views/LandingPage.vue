<template>
  <main class="landing">
    <header class="site-header">
      <RouterLink class="brand" to="/" aria-label="Summit Trails home">
        <span class="brand-mark" aria-hidden="true">
          <svg viewBox="0 0 36 36" fill="none">
            <path d="M4 28.5 14.7 10l5.1 8.5 3.1-5.2L32 28.5H4Z" />
            <path d="m11.5 28.5 7-12 7.1 12" />
          </svg>
        </span>
        <span>summit<span class="brand-light">trails</span></span>
      </RouterLink>

      <nav class="header-nav" aria-label="Main navigation">
        <a href="#discover">Discover</a>
        <a href="#how-it-works">How it works</a>
      </nav>

      <div class="header-actions">
        <RouterLink class="admin-link" to="/admin">
          <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
            <path d="M10 2.5 16 5v4.6c0 3.7-2.5 6.4-6 7.9-3.5-1.5-6-4.2-6-7.9V5l6-2.5Z" />
            <path d="m7.5 9.8 1.7 1.7 3.4-3.7" />
          </svg>
          Admin portal
        </RouterLink>
        <RouterLink class="button button-small" to="/user">Sign in <span aria-hidden="true">↗</span></RouterLink>
      </div>
    </header>

    <section id="discover" class="hero">
      <div class="hero-image" role="img" aria-label="Hikers making their way through a mountain valley"></div>
      <div class="hero-shade"></div>

      <div class="hero-content">
        <p class="eyebrow"><span></span> YOUR NEXT GREAT OUTDOORS MOMENT</p>
        <h1>Find your way<br />to <em>somewhere</em><br />wonderful.</h1>
        <p class="hero-copy">
          Thoughtfully planned treks, a community that gets it, and more room
          for the moments you came out here for.
        </p>
        <div class="hero-actions">
          <RouterLink class="button button-light" to="/user">
            Explore your next trek <span aria-hidden="true">↗</span>
          </RouterLink>
          <a class="text-link" href="#how-it-works">
            See how it works
            <span class="play-icon" aria-hidden="true">▶</span>
          </a>
        </div>
      </div>

      <div class="hero-note">
        <span class="note-icon" aria-hidden="true">↗</span>
        <span>Out here, the best plans<br />leave room for wonder.</span>
      </div>

      <div class="hero-caption">
        <span class="caption-line"></span>
        <span>THE QUIETER SIDE OF THE DOLOMITES</span>
      </div>
    </section>

    <section id="how-it-works" class="intro-section">
      <div class="intro-heading">
        <p class="eyebrow eyebrow-dark"><span></span> A BETTER WAY TO GET OUT THERE</p>
        <h2>Less planning.<br /><em>More trail.</em></h2>
      </div>
      <div class="intro-detail">
        <p>
          From your first sign-in to the summit view, your next adventure is
          easier to find and simpler to manage. Pick a trail, get the details,
          and let the outdoors take it from there.
        </p>
        <RouterLink to="/user" class="underlined-link">
          Get started <span aria-hidden="true">↗</span>
        </RouterLink>
      </div>
    </section>

    <section class="pathways" aria-label="Choose how to continue">
      <RouterLink class="pathway-card trekker-card" to="/user">
        <div class="pathway-icon" aria-hidden="true">
          <svg viewBox="0 0 32 32" fill="none">
            <path d="m4 25 9-15 5 8 3-5 7 12H4Z" />
            <path d="M9 25h14" />
          </svg>
        </div>
        <div>
          <p class="pathway-label">FOR TREKKERS</p>
          <h3>Your next chapter starts outside.</h3>
          <p class="pathway-copy">Sign in or create an account to discover treks and manage your adventures.</p>
        </div>
        <span class="pathway-arrow" aria-hidden="true">↗</span>
      </RouterLink>

      <RouterLink class="pathway-card team-card" to="/admin">
        <div class="pathway-icon" aria-hidden="true">
          <svg viewBox="0 0 32 32" fill="none">
            <path d="M16 4 26 8v7.7c0 6.1-4.2 10.6-10 13.1C10.2 26.3 6 21.8 6 15.7V8l10-4Z" />
            <path d="m12 16 2.7 2.7 5.5-5.8" />
          </svg>
        </div>
        <div>
          <p class="pathway-label">FOR THE TRAIL TEAM</p>
          <h3>Keep every detail on track.</h3>
          <p class="pathway-copy">Sign in to the admin portal to manage the trekking experience.</p>
        </div>
        <span class="pathway-arrow" aria-hidden="true">↗</span>
      </RouterLink>
    </section>

    <footer class="site-footer">
      <RouterLink class="brand footer-brand" to="/">
        <span class="brand-mark" aria-hidden="true">
          <svg viewBox="0 0 36 36" fill="none">
            <path d="M4 28.5 14.7 10l5.1 8.5 3.1-5.2L32 28.5H4Z" />
            <path d="m11.5 28.5 7-12 7.1 12" />
          </svg>
        </span>
        <span>summit<span class="brand-light">trails</span></span>
      </RouterLink>
      <p>Made for the long way round.</p>
      <span class="footer-note">TAKE THE SCENIC ROUTE <span aria-hidden="true">↗</span></span>
    </footer>
  </main>
</template>

<script>
import { RouterLink } from 'vue-router'

export default {
  name: 'LandingPage',
  components: { RouterLink },
}
</script>

<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:ital,wght@0,500;0,600;1,500;1,600&display=swap');

:root {
  font-family: 'DM Sans', sans-serif;
  color: #19251e;
  background: #f5f5f0;
  font-synthesis: none;
  text-rendering: optimizeLegibility;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  scroll-behavior: smooth;
}

* {
  box-sizing: border-box;
}

body {
  min-width: 320px;
  margin: 0;
}

a {
  color: inherit;
  text-decoration: none;
}

.landing {
  width: 100%;
  overflow: hidden;
  background: #f5f5f0;
}

.site-header {
  height: 82px;
  padding: 0 7.2%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #f5f5f0;
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  color: #203b2c;
  font-size: 18px;
  font-weight: 700;
  letter-spacing: -0.8px;
}

.brand-mark {
  display: grid;
  width: 35px;
  height: 35px;
  place-items: center;
  border-radius: 50%;
  background: #dce7d8;
}

.brand-mark svg {
  width: 25px;
  stroke: #31523d;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-width: 1.7;
}

.brand-light {
  color: #7d8a7f;
  font-weight: 500;
}

.header-nav,
.header-actions {
  display: flex;
  align-items: center;
}

.header-nav {
  gap: 38px;
  color: #67716a;
  font-size: 12px;
}

.header-nav a,
.admin-link {
  transition: color 160ms ease;
}

.header-nav a:hover,
.admin-link:hover {
  color: #274b34;
}

.header-actions {
  gap: 25px;
}

.admin-link {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  color: #4f5e53;
  font-size: 11px;
  font-weight: 600;
}

.admin-link svg {
  width: 17px;
  stroke: currentColor;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-width: 1.4;
}

.button {
  min-height: 48px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 22px;
  padding: 0 20px;
  border: 1px solid #31513c;
  border-radius: 3px;
  background: #31513c;
  color: white;
  font-size: 12px;
  font-weight: 600;
  transition: background 160ms ease, transform 160ms ease;
}

.button:hover {
  transform: translateY(-2px);
  background: #233e2d;
}

.button-small {
  min-height: 38px;
  gap: 14px;
  padding: 0 15px;
  font-size: 11px;
}

.hero {
  position: relative;
  min-height: 570px;
  display: flex;
  align-items: center;
  padding: 75px 11.2%;
  overflow: hidden;
  background: #304538;
  color: #fff;
}

.hero-image,
.hero-shade {
  position: absolute;
  inset: 0;
}

.hero-image {
  background-image: url('https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=2200&q=85');
  background-position: center 53%;
  background-size: cover;
  transform: scale(1.01);
}

.hero-shade {
  background: linear-gradient(90deg, rgb(13 29 22 / 83%) 0%, rgb(18 32 25 / 62%) 39%, rgb(18 32 25 / 10%) 100%),
    linear-gradient(0deg, rgb(12 26 19 / 28%), transparent 45%);
}

.hero-content,
.hero-note,
.hero-caption {
  position: relative;
  z-index: 1;
}

.hero-content {
  max-width: 575px;
}

.eyebrow {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0;
  color: rgb(255 255 255 / 77%);
  font-size: 9px;
  font-weight: 600;
  letter-spacing: 1.65px;
}

.eyebrow > span {
  width: 23px;
  height: 1px;
  background: #b5c9a9;
}

.hero h1 {
  margin: 26px 0 17px;
  font-size: clamp(49px, 6.3vw, 78px);
  font-weight: 500;
  letter-spacing: -4px;
  line-height: 0.99;
}

.hero h1 em,
.intro-heading h2 em {
  color: #c4d4b6;
  font-family: 'Playfair Display', Georgia, serif;
  font-weight: 500;
}

.hero-copy {
  max-width: 395px;
  margin: 0;
  color: rgb(255 255 255 / 79%);
  font-size: 13px;
  line-height: 1.85;
}

.hero-actions {
  display: flex;
  align-items: center;
  gap: 25px;
  margin-top: 30px;
}

.button-light {
  border-color: #e6ebdf;
  background: #e6ebdf;
  color: #263d2e;
}

.button-light:hover {
  background: #fff;
}

.text-link {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  color: #fff;
  font-size: 11px;
  font-weight: 500;
}

.play-icon {
  display: grid;
  width: 23px;
  height: 23px;
  place-items: center;
  padding-left: 2px;
  border: 1px solid rgb(255 255 255 / 65%);
  border-radius: 50%;
  font-size: 7px;
}

.hero-note {
  position: absolute;
  right: 10.6%;
  bottom: 90px;
  display: flex;
  align-items: center;
  gap: 12px;
  color: rgb(255 255 255 / 90%);
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 13px;
  font-style: italic;
  line-height: 1.5;
}

.note-icon {
  display: grid;
  width: 31px;
  height: 31px;
  place-items: center;
  border: 1px solid rgb(255 255 255 / 50%);
  border-radius: 50%;
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  font-style: normal;
}

.hero-caption {
  position: absolute;
  right: 7.2%;
  bottom: 29px;
  display: flex;
  align-items: center;
  gap: 10px;
  color: rgb(255 255 255 / 74%);
  font-size: 8px;
  letter-spacing: 1.25px;
}

.caption-line {
  width: 25px;
  height: 1px;
  background: #c4d4b6;
}

.intro-section {
  max-width: 1120px;
  display: grid;
  grid-template-columns: 1fr 0.8fr;
  gap: 10%;
  margin: 0 auto;
  padding: 85px 30px 68px;
}

.eyebrow-dark {
  color: #718074;
  font-size: 8px;
}

.eyebrow-dark > span {
  background: #718d70;
}

.intro-heading h2 {
  margin: 15px 0 0;
  color: #25352b;
  font-size: clamp(37px, 4vw, 48px);
  font-weight: 500;
  letter-spacing: -2px;
  line-height: 1.08;
}

.intro-heading h2 em {
  color: #718c6c;
}

.intro-detail {
  max-width: 390px;
  padding-top: 21px;
}

.intro-detail > p {
  margin: 0 0 20px;
  color: #707970;
  font-size: 12px;
  line-height: 1.9;
}

.underlined-link {
  display: inline-flex;
  align-items: center;
  gap: 14px;
  padding-bottom: 6px;
  border-bottom: 1px solid #9aab98;
  color: #35523a;
  font-size: 11px;
  font-weight: 600;
}

.pathways {
  max-width: 1120px;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin: 0 auto;
  padding: 0 30px 75px;
}

.pathway-card {
  min-height: 204px;
  position: relative;
  display: grid;
  grid-template-columns: 43px 1fr 28px;
  align-items: start;
  gap: 17px;
  padding: 29px 26px;
  border: 1px solid #e3e6dd;
  background: #fbfbf8;
  transition: border-color 160ms ease, transform 160ms ease;
}

.pathway-card:hover {
  transform: translateY(-3px);
  border-color: #9eaf9b;
}

.team-card {
  background: #e9ede5;
}

.pathway-icon {
  display: grid;
  width: 40px;
  height: 40px;
  place-items: center;
  border-radius: 50%;
  background: #e8eee4;
}

.team-card .pathway-icon {
  background: #d9e2d5;
}

.pathway-icon svg {
  width: 27px;
  stroke: #426448;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-width: 1.5;
}

.pathway-label {
  margin: 4px 0 10px;
  color: #788478;
  font-size: 8px;
  font-weight: 600;
  letter-spacing: 1.15px;
}

.pathway-card h3 {
  margin: 0 0 8px;
  color: #26372c;
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 20px;
  font-weight: 500;
  letter-spacing: -0.35px;
}

.pathway-copy {
  max-width: 295px;
  margin: 0;
  color: #727a72;
  font-size: 10px;
  line-height: 1.8;
}

.pathway-arrow {
  display: grid;
  width: 27px;
  height: 27px;
  place-items: center;
  border: 1px solid #d5ddd1;
  border-radius: 50%;
  color: #47664a;
  font-size: 12px;
}

.site-footer {
  min-height: 77px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 7.2%;
  border-top: 1px solid #e5e7e0;
}

.footer-brand {
  font-size: 15px;
}

.footer-brand .brand-mark {
  width: 30px;
  height: 30px;
}

.footer-brand .brand-mark svg {
  width: 22px;
}

.site-footer > p {
  color: #859087;
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 12px;
  font-style: italic;
}

.footer-note {
  color: #738074;
  font-size: 8px;
  letter-spacing: 1.1px;
}

.footer-note span {
  margin-left: 8px;
  color: #456449;
  font-size: 12px;
}

@media (min-width: 1500px) {
  .hero {
    min-height: 650px;
  }
}

@media (max-width: 760px) {
  .site-header {
    height: 70px;
    padding: 0 6%;
  }

  .header-nav {
    display: none;
  }

  .header-actions {
    gap: 15px;
  }

  .hero {
    min-height: 590px;
    padding: 70px 8%;
    align-items: flex-start;
  }

  .hero-image {
    background-position: 58% center;
  }

  .hero-shade {
    background: linear-gradient(90deg, rgb(13 29 22 / 82%) 0%, rgb(18 32 25 / 50%) 100%),
      linear-gradient(0deg, rgb(12 26 19 / 42%), transparent 60%);
  }

  .hero h1 {
    font-size: clamp(52px, 11vw, 72px);
  }

  .hero-note {
    right: 8%;
    bottom: 75px;
  }

  .hero-caption {
    right: 8%;
    bottom: 25px;
  }

  .intro-section {
    grid-template-columns: 1fr 1fr;
    gap: 25px;
    padding: 68px 7% 50px;
  }

  .intro-detail {
    padding-top: 18px;
  }

  .pathways {
    padding: 0 7% 55px;
  }

  .pathway-card {
    grid-template-columns: 1fr 27px;
    gap: 12px;
    padding: 22px 19px;
  }

  .pathway-icon {
    grid-column: 1 / -1;
  }

  .pathway-card > div:nth-child(2) {
    grid-column: 1;
  }

  .pathway-arrow {
    grid-column: 2;
    grid-row: 2;
  }

  .site-footer {
    padding: 0 6%;
  }
}

@media (max-width: 520px) {
  .brand {
    gap: 7px;
    font-size: 16px;
  }

  .brand-mark {
    width: 31px;
    height: 31px;
  }

  .admin-link {
    font-size: 0;
    gap: 0;
  }

  .admin-link svg {
    width: 19px;
  }

  .header-actions {
    gap: 13px;
  }

  .button-small {
    min-height: 35px;
    padding: 0 11px;
  }

  .hero {
    min-height: 610px;
    padding: 72px 7%;
  }

  .hero h1 {
    margin-top: 23px;
    letter-spacing: -3px;
  }

  .hero-copy {
    max-width: 340px;
    font-size: 12px;
  }

  .hero-actions {
    align-items: flex-start;
    flex-direction: column;
    gap: 17px;
    margin-top: 24px;
  }

  .hero-note {
    right: 7%;
    bottom: 72px;
    font-size: 12px;
  }

  .hero-caption {
    right: 7%;
    bottom: 23px;
    font-size: 7px;
  }

  .intro-section {
    grid-template-columns: 1fr;
    gap: 10px;
    padding: 58px 7% 40px;
  }

  .intro-detail {
    padding-top: 0;
  }

  .pathways {
    grid-template-columns: 1fr;
    gap: 12px;
    padding: 0 7% 45px;
  }

  .pathway-card {
    min-height: 165px;
    grid-template-columns: 42px 1fr 27px;
    align-items: center;
    padding: 20px;
  }

  .pathway-icon {
    grid-column: auto;
    grid-row: 1;
  }

  .pathway-card > div:nth-child(2) {
    grid-column: 2;
  }

  .pathway-arrow {
    grid-column: 3;
    grid-row: 1;
  }

  .pathway-card h3 {
    font-size: 18px;
  }

  .site-footer {
    min-height: 68px;
  }

  .site-footer > p {
    display: none;
  }

  .footer-note {
    font-size: 7px;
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
