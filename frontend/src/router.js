import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import PortalLayout from '@/components/PortalLayout.vue'

const routes = [
  { path: '/', redirect: '/login' },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/pages/Login.vue'),
    meta: { public: true },
  },
  {
    path: '/login/student',
    name: 'Student Login',
    component: () => import('@/pages/Login.vue'),
    meta: { public: true },
  },
  {
    path: '/login/teacher',
    name: 'Teacher Login',
    component: () => import('@/pages/Login.vue'),
    meta: { public: true },
  },
  {
    path: '/login/admin',
    name: 'Admin Login',
    component: () => import('@/pages/Login.vue'),
    meta: { public: true },
  },
  {
    path: '/apply',
    name: 'PublicApply',
    component: () => import('@/pages/PublicApply.vue'),
    meta: { public: true },
  },
  {
    path: '/verify/hall-ticket',
    name: 'HallTicketVerify',
    component: () => import('@/pages/HallTicketVerify.vue'),
    meta: { public: true },
  },

  // Student Portal
  {
    path: '/student',
    component: PortalLayout,
    meta: { role: 'student' },
    children: [
      {
        path: '',
        name: 'StudentOverview',
        component: () => import('@/pages/student/StudentOverview.vue'),
        meta: { title: 'Student Overview', role: 'student' },
      },
      {
        path: 'timetable',
        name: 'StudentTimetable',
        component: () => import('@/pages/student/StudentTimetable.vue'),
        meta: { title: 'Timetable', role: 'student' },
      },
      {
        path: 'courses',
        name: 'StudentCourses',
        component: () => import('@/pages/student/StudentCourses.vue'),
        meta: { title: 'My Courses', role: 'student' },
      },
      {
        path: 'attendance',
        name: 'StudentAttendance',
        component: () => import('@/pages/student/StudentAttendance.vue'),
        meta: { title: 'Attendance & Leaves', role: 'student' },
      },
      {
        path: 'grades',
        name: 'StudentGrades',
        component: () => import('@/pages/student/StudentGrades.vue'),
        meta: { title: 'Grades & Transcript', role: 'student' },
      },
      {
        path: 'fees',
        name: 'StudentFees',
        component: () => import('@/pages/student/StudentFees.vue'),
        meta: { title: 'Fees', role: 'student' },
      },
      {
        path: 'hall-ticket',
        name: 'StudentHallTicket',
        component: () => import('@/pages/student/StudentHallTicket.vue'),
        meta: { title: 'Hall Ticket', role: 'student' },
      },
    ],
  },

  // Teacher Portal
  {
    path: '/teacher',
    component: PortalLayout,
    meta: { role: 'teacher' },
    children: [
      {
        path: '',
        name: 'TeacherOverview',
        component: () => import('@/pages/teacher/TeacherOverview.vue'),
        meta: { title: 'Teacher Overview', role: 'teacher' },
      },
      {
        path: 'timetable',
        name: 'TeacherTimetable',
        component: () => import('@/pages/teacher/TeacherTimetable.vue'),
        meta: { title: 'My Timetable', role: 'teacher' },
      },
      {
        path: 'attendance',
        name: 'TeacherAttendance',
        component: () => import('@/pages/teacher/TeacherAttendance.vue'),
        meta: { title: 'Mark Attendance', role: 'teacher' },
      },
      {
        path: 'leaves',
        name: 'TeacherLeaves',
        component: () => import('@/pages/teacher/TeacherLeaves.vue'),
        meta: { title: 'Leave Requests', role: 'teacher' },
      },
      {
        path: 'gradebook',
        name: 'TeacherGradebook',
        component: () => import('@/pages/teacher/TeacherGradebook.vue'),
        meta: { title: 'Gradebook', role: 'teacher' },
      },
      {
        path: 'audit-logs',
        name: 'TeacherAuditLogs',
        component: () => import('@/pages/AuditLogs.vue'),
        meta: { title: 'Activity Logs', role: 'teacher' },
      },
    ],
  },

  // Admin Portal
  {
    path: '/admin',
    component: PortalLayout,
    meta: { role: 'admin' },
    children: [
      {
        path: '',
        name: 'AdminOverview',
        component: () => import('@/pages/admin/AdminOverview.vue'),
        meta: { title: 'Admin Overview', role: 'admin' },
      },
      {
        path: 'admissions',
        name: 'AdminAdmissions',
        component: () => import('@/pages/admin/AdminAdmissions.vue'),
        meta: { title: 'Admissions', role: 'admin' },
      },
      {
        path: 'academics',
        name: 'AdminAcademics',
        component: () => import('@/pages/admin/AdminAcademics.vue'),
        meta: { title: 'Academic Master', role: 'admin' },
      },
      {
        path: 'timetable',
        name: 'AdminTimetable',
        component: () => import('@/pages/admin/AdminTimetable.vue'),
        meta: { title: 'Timetable', role: 'admin' },
      },
      {
        path: 'attendance',
        name: 'AdminAttendance',
        component: () => import('@/pages/admin/AdminAttendance.vue'),
        meta: { title: 'Attendance & Defaulters', role: 'admin' },
      },
      {
        path: 'exams',
        name: 'AdminExams',
        component: () => import('@/pages/admin/AdminExams.vue'),
        meta: { title: 'Exams & Promotion', role: 'admin' },
      },
      {
        path: 'hall-tickets',
        name: 'AdminHallTickets',
        component: () => import('@/pages/admin/AdminHallTickets.vue'),
        meta: { title: 'Hall Tickets', role: 'admin' },
      },
      {
        path: 'fees',
        name: 'AdminFees',
        component: () => import('@/pages/admin/AdminFees.vue'),
        meta: { title: 'Fees & Finance', role: 'admin' },
      },
      {
        path: 'settings',
        name: 'AdminSettings',
        component: () => import('@/pages/admin/AdminSettings.vue'),
        meta: { title: 'Settings', role: 'admin' },
      },
      {
        path: 'audit-logs',
        name: 'AdminAuditLogs',
        component: () => import('@/pages/AuditLogs.vue'),
        meta: { title: 'Audit Logs', role: 'admin' },
      },
    ],
  },

  {
    path: '/:catchAll(.*)',
    redirect: '/login',
  },
]

const router = createRouter({
  history: createWebHistory('/edu-portal'),
  routes,
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!auth.initialized) {
    await auth.fetchMe()
  }

  if (to.meta?.public) {
    if (to.path.startsWith('/login') || to.path.startsWith('/verify/') || to.path === '/apply') {
      return true
    }
    if (auth.isAuthenticated) {
      return auth.homePathForRole(auth.role)
    }
    return true
  }

  if (!auth.isAuthenticated) {
    return '/login'
  }

  const requiredRole = to.matched.find((r) => r.meta?.role)?.meta?.role
  if (requiredRole && auth.role !== requiredRole) {
    return auth.homePathForRole(auth.role)
  }

  return true
})

export default router
