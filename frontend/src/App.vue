<template>
  <router-view />
  <Toasts />
  <ToastContainer />
</template>

<script setup>
import { RouterView } from 'vue-router'
import { Toasts } from 'frappe-ui'
import ToastContainer from '@/components/odoo/ToastContainer.vue'
</script>
