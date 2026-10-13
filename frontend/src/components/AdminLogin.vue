<template>
    <div>
        <form @submit.prevent = 'loggedIn'>
            <div>
                <label for = 'admin-username'>Username:</label>
                <input id = 'admin-username' type = 'text' v-model = 'form.username' placeholder="Username" />
            </div>
            <div>
                <label for = 'admin-password'>Password:</label>
                <input id = 'admin-password' type = 'password' v-model = 'form.password' placeholder="Password" />
            </div>
            <button type = 'submit'>Login</button>
            <p v-if="errorMessage" role="alert">{{ errorMessage }}</p>
        </form>
    </div>
</template>

<script>
import axios from 'axios'
export default {
    name: 'AdminLogin',
    data() {
        return {
            form: {
                username: '',
                password: ''
            },
            errorMessage: ''
        }
    },

    methods: {
        async loggedIn() {
            this.errorMessage = '';
            try {
                const response = await axios.post('http://127.0.0.1:5000/admin-login', {
                    username: this.form.username,
                    password: this.form.password,
                    role: 'admin'
                });

                console.log('Login successful:', response.data);
                localStorage.setItem('token', response.data.access_token);
                this.$emit('login-success');
            } catch (error) {
                console.error('Login error:', error);
                this.errorMessage = error.response?.data?.error || 'Unable to log in. Please check the server and try again.';
            }
        }
    }
}
</script>