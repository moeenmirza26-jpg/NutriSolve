<script setup>
import {reactive,ref} from 'vue';import {X} from 'lucide-vue-next';import Button from '../ui/Button.vue';import {diets} from './data'
const p=defineProps({p:Object,save:{default:'Save preferences'}}),emit=defineEmits(['done']),f=reactive({diet:p.p.diet,likes:[...p.p.likes],avoid:[...p.p.avoid],budget:p.p.budget}),t=reactive({likes:'',avoid:''}),er=ref('')
const add=k=>{const v=t[k].trim();if(!v)return;const c=v[0].toUpperCase()+v.slice(1),o=k==='likes'?'avoid':'likes';f[o]=f[o].filter(x=>x!==c);if(!f[k].includes(c))f[k].push(c);t[k]=''}
const go=()=>{add('likes');add('avoid');if(!(f.budget>=200&&f.budget<=10000)){er.value='Enter an amount between Rs 200 and Rs 10,000';return}Object.assign(p.p,{...f,budget:+f.budget});emit('done')}
</script>
<template><form class="fm" novalidate @submit.prevent="go"><label>Diet<select v-model="f.diet"><option v-for="d in diets" :key="d">{{d}}</option></select></label>
<fieldset v-for="[k,l,ph] in [['likes','Foods they enjoy','Like daal'],['avoid','Foods to leave out','Like beef']]" :key="k"><legend>{{l}}</legend><div v-if="f[k].length" class="ch"><button v-for="x in f[k]" :key="x" type="button" aria-pressed="true" :aria-label="'Remove '+x" @click="f[k]=f[k].filter(y=>y!==x)">{{x}} <X :size="12"/></button></div><div class="ot" style="margin-top:7px"><input v-model="t[k]" :aria-label="l" :placeholder="ph" @keydown.enter.prevent="add(k)"><Button variant="outline" @click="add(k)">Add</Button></div></fieldset>
<label>Food budget a day (Rs)<input v-model="f.budget" type="number" inputmode="numeric" step="50" :aria-invalid="!!er"><em v-if="er">{{er}}</em></label><p class="mu">Allergies always come before preferences.</p><Button type="submit" class="w-full">{{save}}</Button></form></template>
