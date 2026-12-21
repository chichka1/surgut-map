import {mdiBank, mdiHomeVariant, mdiCart, mdiWater, mdiBus, mdiFactory} from '@mdi/js'
export const palette = {
  municipal:['#1854c9',mdiBank],housing:['#008778',mdiHomeVariant],
  commerce:['#de5347',mdiCart],utilities:['#8441c8',mdiWater],
  transport:['#b97700',mdiBus],industry:['#496987',mdiFactory]
}
export const short = s=>s.replace(/^Жилой район /,'').replace(/ район$/,'').replace(/^Микрорайон /,'мкр. ')
