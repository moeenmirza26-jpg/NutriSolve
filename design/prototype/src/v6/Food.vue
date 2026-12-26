<script setup>
import Dish from './Dish.vue';import {photos} from './photos'
const p=defineProps({n:String,img:String,round:Boolean});const T={fruit:'#E6F0D8',chaat:'#F9E7C8',oats:'#E3EDF3',poha:'#F9EBC2'}
const h=()=>{const k=p.img||'';return ['#F6E6CF','#DDEBE4','#F3DED6','#E2EAF0','#EFE8CF'][[...k].reduce((a,x)=>a+x.charCodeAt(0),0)%5]}
</script>
<template><img v-if="photos[img]" :src="photos[img]" :alt="''"><svg v-else :viewBox="round?'0 0 100 100':'0 0 180 120'" preserveAspectRatio="xMidYMid slice" aria-hidden="true" :style="{background:T[img]||h()}"><g :transform="round?'':'translate(34 4) scale(1.12)'"><Dish :name="n||''"/></g></svg></template>
