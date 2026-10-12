<template>
    <div>
        Landing Page

        <div>
            <router-link to ="/admin"> Admin</router-link>
        </div>
        <div>
            <router-link to = "/user">User</router-link>
        </div>
    </div>
</template>

<script>
export default {
    name: 'LandingPage'
}
</script>