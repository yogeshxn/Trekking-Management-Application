<template>
  <StaffDash v-if="isDashboard" />
  <AuthLayout v-else role="staff">
    <StaffLogin @login-success="handleLoginSuccess" />
  </AuthLayout>
</template>

<script>
import AuthLayout from '@/components/AuthLayout.vue'
import StaffDash from '@/components/StaffDash.vue'
import StaffLogin from '@/components/StaffLogin.vue'

export default {
  name: 'StaffView',
  components: {
    AuthLayout,
    StaffDash,
    StaffLogin,
  },
  computed: {
    isDashboard() {
      return this.$route.path === '/staff/dashboard'
    },
  },
  methods: {
    handleLoginSuccess() {
      this.$router.push('/staff/dashboard')
    },
  },
}
</script>
