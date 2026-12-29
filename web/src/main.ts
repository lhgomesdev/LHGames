import '@fontsource-variable/jetbrains-mono/index.css'
import '@/styles/tokens.css'
import '@/styles/base.css'

import { createApp } from 'vue'
import App from '@/App.vue'
import { wakeServer } from '@/composables/useServer'
import { router } from '@/router'

void wakeServer()
createApp(App).use(router).mount('#app')
