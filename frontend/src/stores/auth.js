import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { clearToken, getToken, portalCall, setToken } from '@/lib/api'

export const useAuthStore = defineStore('edu-auth', () => {
  const user = ref(null)
  const loading = ref(false)
  const initialized = ref(false)
  const loginError = ref('')
  const schoolInfo = ref({
    name: 'Demo University',
    academic_year: '2026-27',
    academic_term: 'Fall 2026',
    academic_term_label: 'Fall 2026',
  })

  const isAuthenticated = computed(() => !!user.value?.role)
  const role = computed(() => user.value?.role || null)
  const isStudent = computed(() => role.value === 'student')
  const isTeacher = computed(() => role.value === 'teacher')
  const isAdmin = computed(() => role.value === 'admin')

  function homePathForRole(r) {
    if (r === 'teacher') return '/teacher'
    if (r === 'admin') return '/admin'
    return '/student'
  }

  async function fetchMe() {
    if (!getToken()) {
      user.value = null
      initialized.value = true
      return null
    }
    try {
      const data = await portalCall('me')
      user.value = data
      initialized.value = true
      return data
    } catch (err) {
      // A dropped connection or server restart is not a sign-out
      if (err.status === 401 || err.status === 403) {
        clearToken()
        user.value = null
      }
      initialized.value = true
      return null
    }
  }

  async function login(usr, pwd, portalRole) {
    loading.value = true
    loginError.value = ''
    try {
      const data = await portalCall('login', { usr, pwd, portal_role: portalRole })
      setToken(data.token)
      const { token: _t, ...profile } = data
      user.value = profile
      initialized.value = true
      return profile
    } catch (err) {
      loginError.value = err.message || 'Sign in failed'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function logout() {
    try {
      await portalCall('logout')
    } catch {
      // ignore network error on logout
    } finally {
      clearToken()
      user.value = null
    }
  }

  async function fetchSchoolInfo() {
    try {
      const info = await portalCall('get_school_info')
      if (info) schoolInfo.value = info
      return info
    } catch {
      return schoolInfo.value
    }
  }

  return {
    user,
    loading,
    initialized,
    loginError,
    schoolInfo,
    isAuthenticated,
    role,
    isStudent,
    isTeacher,
    isAdmin,
    homePathForRole,
    fetchMe,
    fetchSchoolInfo,
    login,
    logout,
  }
})
