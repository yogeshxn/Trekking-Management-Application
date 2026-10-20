<template>
  <main class="home-page">
    <header class="home-header">
      <RouterLink class="home-brand" to="/">Summit Trails</RouterLink>
      <nav aria-label="Main navigation">
        <RouterLink to="/user">Trekker sign in</RouterLink>
        <RouterLink to="/staff">Staff sign in</RouterLink>
        <RouterLink to="/admin">Admin sign in</RouterLink>
      </nav>
    </header>

    <section class="home-intro">
      <p class="home-kicker">TREKKING MANAGEMENT APPLICATION</p>
      <h1>Plan a trek.<br /><span>Enjoy the journey.</span></h1>
      <p>Find upcoming treks, reserve your place, and keep trip information in one spot.</p>
      <RouterLink class="home-button" to="/user">Browse treks</RouterLink>
    </section>

    <section class="home-roles" aria-label="Application portals">
      <article>
        <h2>Trekkers</h2>
        <p>Explore available treks, make a booking, and check your upcoming trips.</p>
        <RouterLink to="/user">Trekker login or register →</RouterLink>
      </article>
      <article>
        <h2>Trek staff</h2>
        <p>Check your assigned trek and view the list of registered participants.</p>
        <RouterLink to="/staff">Staff login →</RouterLink>
      </article>
      <article>
        <h2>Administrators</h2>
        <p>Add treks, create staff accounts, and assign staff to a trek.</p>
        <RouterLink to="/admin">Admin login →</RouterLink>
      </article>
    </section>

    <footer class="home-footer">Summit Trails · Trekking Management Application</footer>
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
:root {
  font-family: Arial, Helvetica, sans-serif;
  color: #26372c;
  background: #f4f5f0;
  font-synthesis: none;
  text-rendering: optimizeLegibility;
  -webkit-font-smoothing: antialiased;
}

* {
  box-sizing: border-box;
}

body {
  min-width: 320px;
  margin: 0;
}

.home-page {
  min-height: 100vh;
  background: #f4f5f0;
}

.home-header {
  min-height: 66px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 12px max(5%, calc((100% - 1060px) / 2));
  border-bottom: 1px solid #dfe4dc;
  background: #fff;
}

.home-brand {
  color: #294b34;
  font-size: 18px;
  font-weight: 700;
  text-decoration: none;
}

.home-header nav {
  display: flex;
  flex-wrap: wrap;
  gap: 18px;
}

.home-header nav a,
.home-roles a {
  color: #355b3e;
  font-size: 13px;
  text-decoration: none;
}

.home-header nav a:hover,
.home-roles a:hover {
  text-decoration: underline;
}

.home-intro {
  max-width: 1060px;
  min-height: 365px;
  margin: 0 auto;
  padding: 85px 30px 65px;
}

.home-kicker {
  margin: 0 0 14px;
  color: #66806a;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 1px;
}

.home-intro h1 {
  margin: 0;
  color: #294533;
  font-size: clamp(38px, 6vw, 58px);
  line-height: 1.08;
}

.home-intro h1 span {
  color: #64806a;
}

.home-intro > p:not(.home-kicker) {
  max-width: 490px;
  margin: 16px 0 23px;
  color: #647066;
  font-size: 15px;
  line-height: 1.6;
}

.home-button {
  display: inline-block;
  padding: 11px 17px;
  border: 1px solid #355b3e;
  border-radius: 4px;
  background: #355b3e;
  color: white;
  font-size: 13px;
  text-decoration: none;
}

.home-button:hover {
  background: #294533;
}

.home-roles {
  max-width: 1060px;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin: 0 auto;
  padding: 0 30px 55px;
}

.home-roles article {
  padding: 22px;
  border: 1px solid #dce3d9;
  border-radius: 5px;
  background: white;
}

.home-roles h2 {
  margin: 0 0 9px;
  color: #355b3e;
  font-size: 19px;
}

.home-roles p {
  min-height: 44px;
  margin: 0 0 14px;
  color: #687369;
  font-size: 13px;
  line-height: 1.6;
}

.home-footer {
  padding: 18px 5%;
  border-top: 1px solid #dfe4dc;
  color: #778078;
  font-size: 12px;
  text-align: center;
}

@media (max-width: 650px) {
  .home-header {
    align-items: flex-start;
    flex-direction: column;
    gap: 10px;
    padding: 14px 5%;
  }

  .home-header nav {
    gap: 13px;
  }

  .home-header nav a {
    font-size: 12px;
  }

  .home-intro {
    min-height: auto;
    padding: 62px 7% 48px;
  }

  .home-roles {
    grid-template-columns: 1fr;
    padding: 0 7% 38px;
  }

  .home-roles p {
    min-height: auto;
  }
}
</style>
