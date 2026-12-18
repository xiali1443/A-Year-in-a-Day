<script setup lang="ts">
import { computed } from 'vue'
import { durationParts } from './experience'
const props=defineProps<{seconds:number}>()
const parts=computed(()=>durationParts(props.seconds))
</script>
<template><span class="duration-text"><template v-for="(part,index) in parts" :key="index">{{ index ? ' ' : '' }}<span class="duration-part">{{ part }}</span></template></span></template>
