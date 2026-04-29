import { VueQueryPlugin } from '@tanstack/vue-query'
import { createPinia } from 'pinia'
import { createApp } from 'vue'
import { Toaster } from 'vue-sonner'
import App from './App.vue'
import { queryClient } from './api/queryClient'
import { router } from './router'
import './styles/globals.css'

const app = createApp(App)

app.use(createPinia())
app.use(router)
app.use(VueQueryPlugin, { queryClient })
app.component('AppToaster', Toaster)

app.mount('#app')
