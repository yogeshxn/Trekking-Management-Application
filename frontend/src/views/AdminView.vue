<template>
  <AdminDash v-if="isDashboard" />
  <AuthLayout v-else role="admin">
    <AdminLogin @login-success="handleLoginSuccess" />
  </AuthLayout>
</template>

<script>
import AdminDash from '@/components/AdminDash.vue'
import AdminLogin from '@/components/AdminLogin.vue'
import AuthLayout from '@/components/AuthLayout.vue'

export default {
  name: 'AdminView',
  components: {
    AdminDash,
    AdminLogin,
    AuthLayout,
  },
  computed: {
    isDashboard() {
      return this.$route.path === '/admin/dashboard'
    },
  },
  methods: {
    handleLoginSuccess() {
      this.$router.push('/admin/dashboard')
    },
  },
}
</script>
