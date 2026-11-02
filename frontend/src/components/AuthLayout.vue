<template>
  <main class="auth-page">
    <header class="auth-header">
      <RouterLink to="/" class="auth-brand">Summit Trails</RouterLink>
      <RouterLink to="/" class="auth-home">← Home</RouterLink>
    </header>

    <section class="auth-card" :aria-labelledby="'auth-heading-' + role">
      <div class="auth-heading">
        <p>{{ mode === 'register' ? 'CREATE ACCOUNT' : role === 'admin' ? 'ADMIN LOGIN' : role === 'staff' ? 'TREK STAFF LOGIN' : 'TREKKER LOGIN' }}</p>
        <h1 :id="'auth-heading-' + role">
          {{ mode === 'register' ? 'Create your account' : role === 'staff' ? 'Staff sign in' : role === 'admin' ? 'Admin sign in' : 'Welcome back' }}
        </h1>
        <span>
          {{ mode === 'register'
            ? 'Create an account to browse and book upcoming treks.'
            : role === 'staff'
              ? 'Sign in to see your assigned trek.'
              : role === 'admin'
                ? 'Sign in to manage treks and staff.'
                : 'Sign in to view and book upcoming treks.' }}
        </span>
      </div>

      <p v-if="message" class="auth-notice" role="status">{{ message }}</p>
      <slot></slot>

      <div v-if="role === 'trekker'" class="auth-switch">
        <span>{{ mode === 'register' ? 'Already registered?' : 'Need an account?' }}</span>
        <button type="button" @click="$emit('switch-screen')">
          {{ mode === 'register' ? 'Sign in' : 'Register' }}
        </button>
      </div>

      <RouterLink v-else-if="role === 'admin'" class="auth-other" to="/staff">
        Staff login
      </RouterLink>
      <RouterLink v-else class="auth-other" to="/admin">Admin login</RouterLink>

      <RouterLink v-if="role === 'staff'" class="auth-other" to="/user">Trekker login</RouterLink>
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
      validator: (value) => ['trekker', 'staff', 'admin'].includes(value),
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
  padding: 0 20px 50px;
  background: #f4f5f0;
  color: #27392d;
  font-family: Arial, Helvetica, sans-serif;
}

.auth-header {
  max-width: 900px;
  height: 65px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 0 auto;
}

.auth-brand {
  color: #294b34;
  font-size: 18px;
  font-weight: 700;
  text-decoration: none;
}

.auth-home {
  color: #536454;
  font-size: 13px;
  text-decoration: none;
}

.auth-card {
  width: min(100%, 430px);
  margin: 45px auto 0;
  padding: 30px;
  border: 1px solid #dce3d9;
  border-radius: 6px;
  background: white;
}

.auth-heading {
  margin-bottom: 22px;
}

.auth-heading p {
  margin: 0 0 8px;
  color: #66806a;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 1px;
}

.auth-heading h1 {
  margin: 0 0 8px;
  color: #294533;
  font-size: 26px;
}

.auth-heading > span {
  color: #718075;
  font-size: 13px;
  line-height: 1.5;
}

.auth-notice {
  margin: 0 0 15px;
  padding: 10px;
  border: 1px solid #cbdcc7;
  border-radius: 4px;
  background: #f2f7ef;
  color: #38583c;
  font-size: 12px;
  line-height: 1.5;
}

.auth-card :deep(.auth-form) {
  display: grid;
  gap: 14px;
}

.auth-card :deep(.auth-field) {
  display: grid;
  gap: 6px;
}

.auth-card :deep(.auth-field label) {
  color: #435347;
  font-size: 12px;
  font-weight: 600;
}

.auth-card :deep(.auth-field input) {
  width: 100%;
  height: 40px;
  padding: 0 10px;
  border: 1px solid #cfd8ce;
  border-radius: 4px;
  outline: 0;
  background: #fff;
  color: #27392d;
  font: inherit;
  font-size: 13px;
}

.auth-card :deep(.auth-field input:focus) {
  border-color: #628368;
  box-shadow: 0 0 0 2px rgb(98 131 104 / 15%);
}

.auth-card :deep(.auth-error) {
  margin: 0;
  color: #9a3f36;
  font-size: 12px;
  line-height: 1.5;
}

.auth-card :deep(.auth-submit) {
  min-height: 40px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 0 13px;
  border: 1px solid #355b3e;
  border-radius: 4px;
  background: #355b3e;
  color: white;
  cursor: pointer;
  font: inherit;
  font-size: 13px;
  font-weight: 600;
}

.auth-card :deep(.auth-submit:hover:not(:disabled)) {
  background: #294533;
}

.auth-card :deep(.auth-submit:disabled) {
  cursor: wait;
  opacity: 0.7;
}

.auth-switch,
.auth-other {
  margin-top: 18px;
  color: #6d796e;
  font-size: 12px;
}

.auth-switch {
  display: flex;
  gap: 5px;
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

.auth-other {
  display: inline-block;
  margin-right: 15px;
  color: #355b3e;
  text-decoration: none;
}

.auth-other:hover,
.auth-home:hover {
  text-decoration: underline;
}

@media (max-width: 520px) {
  .auth-page {
    padding: 0 14px 30px;
  }

  .auth-card {
    margin-top: 25px;
    padding: 23px 19px;
  }
}
</style>
