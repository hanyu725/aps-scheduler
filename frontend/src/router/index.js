import { createRouter, createWebHistory } from 'vue-router'
import Layout from '../components/Layout.vue'

const routes = [
  {
    path: '/',
    component: Layout,
    redirect: '/dashboard',
    children: [
      { path: '/dashboard', name: 'Dashboard', component: () => import('../views/Dashboard.vue') },
      { path: '/equipment', name: 'Equipment', component: () => import('../views/Equipment.vue') },
      { path: '/processes', name: 'Process', component: () => import('../views/Process.vue') },
      { path: '/materials', name: 'Material', component: () => import('../views/Material.vue') },
      { path: '/orders', name: 'OrderManagement', component: () => import('../views/OrderManagement.vue') },
      { path: '/schedule', name: 'SchedulePlan', component: () => import('../views/SchedulePlan.vue') },
      { path: '/rules', name: 'RuleConfig', component: () => import('../views/RuleConfig.vue') },
      { path: '/gantt', name: 'GanttChart', component: () => import('../views/GanttChart.vue') }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
