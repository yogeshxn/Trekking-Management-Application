import AdminView from '../views/AdminView.vue';
import LandingPage from '../views/LandingPage.vue';
import StaffView from '../views/StaffView.vue';
import UserView from '../views/UserView.vue';

import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', component: LandingPage },
  { path: '/admin', component: AdminView },
  {
    path: '/admin/dashboard',
    component: AdminView,
    meta: { requiresAuth: true, role: 'admin', loginPath: '/admin' },
  },
  { path: '/staff', component: StaffView },
  {
    path: '/staff/dashboard',
    component: StaffView,
    meta: { requiresAuth: true, role: 'staff', loginPath: '/staff' },
  },
  { path: '/user', component: UserView },
  {
    path: '/user/dashboard',
    component: UserView,
    meta: { requiresAuth: true, role: 'trekker', loginPath: '/user' },
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to) => {
  if (!to.meta.requiresAuth) {
    return true
  }

  const hasToken = Boolean(localStorage.getItem('token'))
  const hasMatchingRole = localStorage.getItem('role') === to.meta.role

  if (!hasToken || !hasMatchingRole) {
    return to.meta.loginPath
  }

  return true
})

export default router