import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import AppLayout from '../components/layout/AppLayout.vue'
import AdminPage from '../pages/AdminPage.vue'
import BookingCreatePage from '../pages/BookingCreatePage.vue'
import BookingDetailPage from '../pages/BookingDetailPage.vue'
import BookingsListPage from '../pages/BookingsListPage.vue'
import CancelByTeacherPage from '../pages/CancelByTeacherPage.vue'
import ChangelogPage from '../pages/ChangelogPage.vue'
import ClassroomsNeedsReviewPage from '../pages/ClassroomsNeedsReviewPage.vue'
import ClassroomsPage from '../pages/ClassroomsPage.vue'
import GroupsPage from '../pages/GroupsPage.vue'
import IncidentCreatePage from '../pages/IncidentCreatePage.vue'
import IncidentDetailPage from '../pages/IncidentDetailPage.vue'
import IncidentsListPage from '../pages/IncidentsListPage.vue'
import LoginPage from '../pages/LoginPage.vue'
import PendingLessonsPage from '../pages/PendingLessonsPage.vue'
import SchedulePage from '../pages/SchedulePage.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'login', component: LoginPage },
    {
      path: '/',
      component: AppLayout,
      children: [
        { path: '', redirect: '/schedule' },
        { path: 'schedule', name: 'schedule', component: SchedulePage },
        { path: 'incidents', name: 'incidents.list', component: IncidentsListPage },
        { path: 'incidents/new', name: 'incidents.create', component: IncidentCreatePage },
        { path: 'incidents/:id', name: 'incidents.detail', component: IncidentDetailPage },
        { path: 'bookings', name: 'bookings.list', component: BookingsListPage },
        { path: 'bookings/new', name: 'bookings.create', component: BookingCreatePage },
        { path: 'bookings/:id', name: 'bookings.detail', component: BookingDetailPage },
        { path: 'lessons/pending', name: 'lessons.pending', component: PendingLessonsPage },
        {
          path: 'lessons/cancel-by-teacher',
          name: 'lessons.cancel-by-teacher',
          component: CancelByTeacherPage,
        },
        { path: 'changelog', name: 'changelog', component: ChangelogPage },
        { path: 'classrooms', name: 'classrooms.list', component: ClassroomsPage },
        {
          path: 'classrooms/needs-review',
          name: 'classrooms.needs-review',
          component: ClassroomsNeedsReviewPage,
        },
        { path: 'groups', name: 'groups.list', component: GroupsPage },
        { path: 'admin', name: 'admin', component: AdminPage },
      ],
    },
  ],
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (!auth.token && to.name !== 'login') {
    return { name: 'login' }
  }
  if (auth.token && to.name === 'login') {
    return { name: 'schedule' }
  }
  return true
})
