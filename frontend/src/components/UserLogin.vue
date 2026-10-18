<template>
  <form class="auth-form" @submit.prevent="loggedIn">
    <div class="auth-field">
      <label for="trekker-username">Username</label>
      <input
        id="trekker-username"
        v-model.trim="form.username"
        type="text"
        name="username"
        autocomplete="username"
        placeholder="Enter your username"
        required
      />
    </div>
    <div class="auth-field">
      <label for="trekker-password">Password</label>
      <input
        id="trekker-password"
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
      {{ isSubmitting ? 'Signing in…' : 'Sign in to your account' }}
      <span aria-hidden="true">↗</span>
    </button>
  </form>
</template>

<script>
import axios from 'axios'

export default {
  name: 'UserLogin',
  emits: ['login-success'],
  data() {
    return {
      form: {
        username: '',
        password: '',
      },
      errorMessage: '',
      isSubmitting: false,
    }
  },
  methods: {
    async loggedIn() {
      this.errorMessage = ''
      this.isSubmitting = true

      try {
        const response = await axios.post('http://127.0.0.1:5000/admin-login', {
          username: this.form.username,
          password: this.form.password,
          role: 'trekker',
        })

        if (!response.data.access_token || response.data.role !== 'trekker') {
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
