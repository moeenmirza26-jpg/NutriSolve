<script setup>
import {ref,computed} from 'vue';import Button from '../ui/Button.vue';import Logo from './Logo.vue';import Food from './Food.vue';import ProfileForm from './ProfileForm.vue';import {go,ui,first,toast,pwErr,pwHint} from './data'
const p=defineProps({p:Object}),s=ref(p.p.allergies===null?0:2),a=ref(''),b=ref(''),tr=ref(false),wall=['pulao','apple','chaat','wrap','oats','guava','chawal','fruitbowl','stew']
const e1=computed(()=>tr.value&&pwErr(a.value)),e2=computed(()=>tr.value&&!e1.value&&a.value!==b.value&&'The passwords don’t match')
const set=()=>{tr.value=true;if(!e1.value&&!e2.value)s.value=1},done=()=>{ui.me=p.p.id;toast('Profile sent to Hina');go('me')}
</script>
<template><main class="au"><div class="wall" aria-hidden="true"><Food v-for="w in wall" :key="w" :img="w" n=""/></div><div class="bx"><span class="lg"><Logo/>NutriSolve</span>
<form v-if="s===0" class="fm" novalidate @submit.prevent="set"><h1>Welcome, {{first(p.p)}}</h1><p class="mu">Hina Saleem, your dietitian, invited you. Choose a password to start.</p><label>New password<input v-model="a" type="password" autocomplete="new-password" :aria-invalid="!!e1"><em v-if="e1">{{e1}}</em><small v-else>{{pwHint}}</small></label><label>Repeat password<input v-model="b" type="password" autocomplete="new-password" :aria-invalid="!!e2"><em v-if="e2">{{e2}}</em></label><Button type="submit" class="w-full h-11">Set password</Button></form>
<template v-else-if="s===1"><h1>About you</h1><p class="mu">Hina uses this to work out your energy needs and keep unsafe food out of your plan.</p><ProfileForm :p="p.p" save="Send to Hina" @done="done"/></template>
<template v-else><h1>This invite was already used</h1><p class="mu">Sign in with the password you chose.</p><Button class="w-full" @click="go('signin')">Sign in</Button></template></div></main></template>
