<template>
    <div>
        <form @submit.prevent="registerUser">
            <div>
                <label for = "username">Username</label>
                <input type = "text" placeholder="username" v-model="form.username" />
            </div>
            <div>
                <label for = "email">Email</label>
                <input type = "email" placeholder="Email" v-model="form.email" />
            </div>
            <div>
                <label for="password">Password</label>
                <input type="password" placeholder="Password" v-model="form.password" />
            </div>
            <button type="submit">Register</button>
        </form>
    </div>
</template>

<script>
import axios from 'axios'
export default {
    name: 'UserRegsiter',
    emits: ['registration-success'],
    data() {
        return {
            form: {
                username: "",
                email: "",
                password: ""
            },
        };
    },
    methods: {
        async registerUser() {
            try {
                const response = await axios.post('http://localhost:5000/register', {
                    username: this.form.username,
                    email: this.form.email,
                    password: this.form.password,
                    role: 'trekker'
                })
                console.log(response.data)
                alert('Registration Successful');
                this.$emit('registration-success');
            } catch (error) {
                console.log(error);
                alert('Registration failed. Please try again.');
            }
        }
    }
}
</script>