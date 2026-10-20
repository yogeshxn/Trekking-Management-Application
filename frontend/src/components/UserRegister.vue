<template>
  <form class="auth-form" @submit.prevent="registerUser">
    <div class="auth-field">
      <label for="register-username">Username</label>
      <input
        id="register-username"
        v-model.trim="form.username"
        type="text"
        name="username"
        autocomplete="username"
        placeholder="Choose a username"
        required
      />
    </div>
    <div class="auth-field">
      <label for="register-email">Email address</label>
      <input
        id="register-email"
        v-model.trim="form.email"
        type="email"
        name="email"
        autocomplete="email"
        placeholder="you@example.com"
        required
      />
    </div>
    <div class="auth-field">
      <label for="register-password">Password</label>
      <input
        id="register-password"
        v-model="form.password"
        type="password"
        name="password"
        autocomplete="new-password"
        placeholder="Create a password"
        minlength="8"
        required
      />
    </div>
    <p v-if="errorMessage" class="auth-error" role="alert">{{ errorMessage }}</p>
    <button class="auth-submit" type="submit" :disabled="isSubmitting">
      {{ isSubmitting ? 'Creating account…' : 'Create your account' }}
      <span aria-hidden="true">↗</span>
    </button>
  </form>
</template>

<script>
import api from '@/services/api'

export default {
  name: 'UserRegister',
  emits: ['registration-success'],
  data() {
    return {
      form: {
        username: '',
        email: '',
        password: '',
      },
      errorMessage: '',
      isSubmitting: false,
    }
  },
  methods: {
    async registerUser() {
      this.errorMessage = ''
      this.isSubmitting = true

      try {
        await api.post('/register', {
          username: this.form.username,
          email: this.form.email,
          password: this.form.password,
          role: 'trekker',
        })
        this.$emit('registration-success')
      } catch (error) {
        this.errorMessage =
          error.response?.data?.error || 'Unable to create your account. Please try again.'
      } finally {
        this.isSubmitting = false
      }
    },
  },
}
</script>
