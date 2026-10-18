<template>
  <UserDash v-if="isDashboard" />
  <AuthLayout
    v-else
    role="trekker"
    :mode="isRegistering ? 'register' : 'login'"
    :message="notice"
    @switch-screen="switchScreen"
  >
    <UserLogin v-if="!isRegistering" @login-success="handleLoginSuccess" />
    <UserRegister v-else @registration-success="handleRegistration" />
  </AuthLayout>
</template>

<script>
import AuthLayout from '@/components/AuthLayout.vue'
import UserDash from '@/components/UserDash.vue'
import UserLogin from '@/components/UserLogin.vue'
import UserRegister from '@/components/UserRegister.vue'

export default {
  name: 'UserView',
  components: {
    AuthLayout,
    UserDash,
    UserLogin,
    UserRegister,
  },
  data() {
    return {
      isRegistering: false,
      notice: '',
    }
  },
  computed: {
    isDashboard() {
      return this.$route.path === '/user/dashboard'
    },
  },
  methods: {
    switchScreen() {
      this.notice = ''
      this.isRegistering = !this.isRegistering
    },
    handleLoginSuccess() {
      this.notice = ''
      this.$router.push('/user/dashboard')
    },
    handleRegistration() {
      this.isRegistering = false
      this.notice = 'Your account is ready. Sign in to continue to your dashboard.'
    },
  },
}
</script>
