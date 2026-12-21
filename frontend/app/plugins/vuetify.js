import { createVuetify } from 'vuetify'
import { VDialog, VProgressLinear, VBtn } from 'vuetify/components'
export default defineNuxtPlugin(({vueApp}) => {
  vueApp.use(createVuetify({
    components: { VDialog, VProgressLinear, VBtn },
    theme: { themes: { light: { colors: {primary: '#1854c9'} } } },
    defaults: { VBtn: {variant: 'text', rounded: 'lg'} }
  }))
})
