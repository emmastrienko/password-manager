import '@/styles/base.css'

import { VueQueryPlugin } from '@tanstack/vue-query'
import { createPinia } from 'pinia'
import { createApp } from 'vue'

import App from '@/app/App.vue'
import { i18n } from '@/app/i18n'
import { queryClient } from '@/app/query'
import { createAppRouter } from '@/app/router'
import { installAuth } from '@/features/auth/setup'

const app = createApp(App)
const router = createAppRouter()

app.use(createPinia())
installAuth(router)

app.use(router).use(i18n).use(VueQueryPlugin, { queryClient }).mount('#app')
