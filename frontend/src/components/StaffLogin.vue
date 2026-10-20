<template>
  <form class="auth-form" @submit.prevent="loggedIn">
    <div class="auth-field">
      <label for="staff-username">Staff username</label>
      <input
        id="staff-username"
        v-model.trim="form.username"
        type="text"
        name="username"
        autocomplete="username"
        placeholder="Enter your staff username"
        required
      />
    </div>
    <div class="auth-field">
      <label for="staff-password">Password</label>
      <input
        id="staff-password"
        v-model="form.password"
        type="password"
        name="password"
        autocomplete="current-password"
        placeholder="Enter your password"
        required
      />
    </div>
    <p v-if="errorMessage" class="auth-error" role="alert">{{ errorMessage }}</p>
    <button class="auth-submit" type="submit" :disabled="isSubmitting">
      {{ isSubmitting ? 'Signing in…' : 'Sign in to staff portal' }}
      <span aria-hidden="true">↗</span>
    </button>
  </form>
</template>

<script>
import api from '@/services/api'

export default {
  name: 'StaffLogin',
  emits: ['login-success'],
  data() {
    return {
      form: { username: '', password: '' },
      errorMessage: '',
      isSubmitting: false,
    }
  },
  methods: {
    async loggedIn() {
      this.errorMessage = ''
      this.isSubmitting = true

      try {
        const response = await api.post('/admin-login', {
          username: this.form.username,
          password: this.form.password,
          role: 'staff',
        })

        if (!response.data.access_token || response.data.role !== 'staff') {
          this.errorMessage = 'The login service returned an invalid response. Please try again.'
          return
        }

        localStorage.setItem('token', response.data.access_token)
        localStorage.setItem('role', response.data.role)
        this.$emit('login-success')
      } catch (error) {
        this.errorMessage =
          error.response?.data?.error || 'Unable to sign in. Check your details and try again.'
      } finally {
        this.isSubmitting = false
      }
    },
  },
}
</script>
