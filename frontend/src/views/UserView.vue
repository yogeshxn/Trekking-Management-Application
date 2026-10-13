<template>
    <div>
        User
        <div v-if="!isloggedIn">
            <div v-if="!isRegistered">
                <UserLogin @login-success="handleLoginSuccess" @register-success="isRegistered = true"/>
            </div>
            <div v-else>
                <UserRegister @registration_success="handleRegistration" @login-success='isloggedIn = true'/>
            </div>
        </div>
        <div v-else>
            <UserDash />
        </div>
    </div>
</template>

<script>
import UserLogin from '@/components/UserLogin.vue';
import UserRegister from '@/components/UserRegister.vue';
import UserDash from '@/components/UserDash.vue';

export default {
    name: 'UserView',
    components: {
        UserDash,
        UserLogin,
        UserRegister
    },
    data() {
        return {
            isloggedIn: false,
            isRegistered: false,
        }
    },
    methods: {
        handleLoginSuccess() {
            this.isloggedIn = true;
        },
        handleRegistration() {
            this.isRegistered = true;
        }
    }
}
</script>