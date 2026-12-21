<script setup>
defineProps({path:String,size:{type:Number,default:21}})
</script>
<template>
  <svg :width="size" :height="size" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path :d="path"/></svg>
</template>
