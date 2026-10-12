<template>
    <div>
        Admin

        <AdminLogin />
    </div>
</template>

<script>
import AdminLogin from '@/components/AdminLogin.vue';

export default {
    name: 'AdminView',
    components: {
        AdminLogin
    }
}
</script>