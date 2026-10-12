<template>
    <div>
        <form @submit.prevent = 'loggedIn'>
            <label for = 'username'>Username:</label>
            <input type = 'text' v-model = 'form.username' placeholder="Username" />

            <label for = 'passeord'>Password:</label>
            <input type = 'password' v-model = 'form.password' placeholder="Password" />

            <button type = 'submit'>Login</button>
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
            }
        }
    },

    methods: {
        async loggedIn() {
            try {
                const response = await axios.post('http://127.0.0.1:5000/login', {
                    username: this.form.username,
                    password: this.form.password,
                    role: 'admin'
                });

                console.log('Login successful:', response.data);
                localStorage.setItem('token', response.data.access_token);
                this.$router.push('/admin');
            } catch (error) {
                console.error('Login error:', error);
            }
        }
    }
}
</script>